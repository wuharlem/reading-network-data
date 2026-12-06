#!/usr/bin/env python3
"""Checks that a change to the data comes with a new version and a line in the changelog.

usage: python3 scripts/check_version.py <data.json before> <data.json now> [CHANGELOG.md]

The site shows the version of the data in its footer, so a version that stands still while the data moves would
tell readers something untrue. When anything but the version differs between the two files, the version in the new file must be
higher than the one in the old file. In every case the version must have its own section in the changelog.
"""
import json
import re
import sys

VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+')


def number(version):
    """'1.2.10' -> (1, 2, 10); a missing or malformed version counts as (0, 0, 0), below every real one."""
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        return (0, 0, 0)
    return tuple(int(x) for x in version.split('.'))


def has_notes(changelog, version):
    """True when the changelog has a "## v<version>" heading with some text under it, before the next heading."""
    m = re.search(r'^## v%s(?!\S)[^\n]*\n(.*?)(?=^## |\Z)' % re.escape(version), changelog, re.M | re.S)
    return bool(m and m.group(1).strip())


def check(before, now, changelog):
    """Returns a list of problems; empty means the version is in order."""
    bad = []
    version = now.get('version')
    if number(version) == (0, 0, 0):
        return ['data.json has no version of the form 1.2.0']
    # everything but the version itself counts: nodes, edges, and the format number
    rest = lambda data: {k: v for k, v in data.items() if k != 'version'}
    changed = rest(before) != rest(now)
    if changed and number(version) <= number(before.get('version')):
        bad.append('the data changed but the version did not go up (was %s, is %s): raise "version" in data.json'
                   % (before.get('version'), version))
    if not changed and number(version) < number(before.get('version')):
        bad.append('the version went down (was %s, is %s)' % (before.get('version'), version))
    if not has_notes(changelog, version):
        bad.append('CHANGELOG.md has no notes under "## v%s"' % version)
    return bad


def main(argv):
    if len(argv) not in (2, 3):
        sys.exit(__doc__)
    with open(argv[0], encoding='utf-8') as f:
        before = json.load(f)
    with open(argv[1], encoding='utf-8') as f:
        now = json.load(f)
    with open(argv[2] if len(argv) > 2 else 'CHANGELOG.md', encoding='utf-8') as f:
        changelog = f.read()
    bad = check(before, now, changelog)
    for line in bad:
        print(line)
    if bad:
        sys.exit(1)
    print('ok: version %s' % now['version'])


if __name__ == '__main__':
    main(sys.argv[1:])
