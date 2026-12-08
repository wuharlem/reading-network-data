#!/usr/bin/env python3
"""Checks data.json before it is merged: the documented format, and nothing personal.

usage: python3 tools/validate.py [data.json]

The format is the one in https://github.com/wuharlem/reading-network/blob/main/docs/DATA.md; this script reads it
from format.json, a copy of data/format.json in that repository. Only the fields listed there may appear, which is what keeps reading status, ratings, ISBNs,
notes and other personal fields out of the public data. Set the environment variable FORBIDDEN
to a regular expression (case is ignored) to also refuse any text that matches it.
"""
import json, os, re, sys

# format.json is a copy of data/format.json in the code repository; the check in CI fails when the two differ
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'format.json'), encoding='utf-8') as _f:
    FORMAT = json.load(_f)
NODE_FIELDS = {kind: set(spec['fields']) for kind, spec in FORMAT['nodes'].items()}
EDGE_FIELDS = {kind: set(spec['fields']) for kind, spec in FORMAT['edges'].items()}
# edge type -> (allowed source types, allowed target types)
ENDS = {kind: (set(spec['from']), set(spec['to'])) for kind, spec in FORMAT['edges'].items() if 'from' in spec}
PREFIX = {kind: spec['prefix'] for kind, spec in FORMAT['nodes'].items()}
LINEAGE = set(FORMAT['lineage'])
HOW = set(FORMAT['how'])
ASPECT = set(FORMAT['aspect'])
LEVEL = set(FORMAT['level'])
# lang and country are codes (ISO 639, ISO 3166 or an x- code of our own), never words
CODES = {field: re.compile(pattern) for field, pattern in FORMAT['codes'].items()}
VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+')
# links that point into somebody's own account rather than at a public page
PERSONAL_URL = re.compile(
    r'goodreads\.com/(user|review/list|review/show|notes)\b|kobo\.com/[^"\s]*/library\b|claude\.ai/|notion\.(so|site)/|'
    r'docs\.google\.com/|drive\.google\.com/|mail\.google\.com/', re.I)
# a page of search results is not a source (docs/METHOD.md): it shows something else tomorrow
# the page shows `wiki` under the words "Wikipedia article", so nothing else may sit there
WIKI_URL = re.compile(r'https://[a-z-]+\.wikipedia\.org/wiki/[^\s?#]\S*')
SEARCH_URL = re.compile(r'^https?://(search\.books\.com\.tw/|(www\.)?google\.[a-z.]+/search|(www\.)?bing\.com/search|duckduckgo\.com/\?)', re.I)
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)


def validate(data, forbidden=None):
    """Returns a list of problems; an empty list means the data may be published."""
    bad = []
    if not isinstance(data, dict) or set(data) != {'format', 'version', 'nodes', 'edges'}:
        return ['top level must be an object with exactly "format", "version", "nodes" and "edges"']
    if type(data['format']) is not int or data['format'] != FORMAT['format']:
        bad.append('format must be %d, the format this repository checks against' % FORMAT['format'])
    if not isinstance(data['version'], str) or not VERSION.fullmatch(data['version']):
        bad.append('version must be three numbers, such as 1.2.0')
    for key in ('nodes', 'edges'):
        if not isinstance(data[key], list) or any(not isinstance(x, dict) for x in data[key]):
            return bad + ['"%s" must be a list of objects' % key]
    nodes = {}
    for n in data['nodes']:
        nid = n.get('id')
        where = 'node %s' % nid
        if not isinstance(nid, str) or not re.fullmatch(r'[A-Za-z0-9-]+', nid):
            bad.append('%s: id must be letters, digits and "-"' % where)
            continue
        if nid in nodes:
            bad.append('%s: duplicate id' % where)
        nodes[nid] = n
        kind = n.get('type')
        if not isinstance(kind, str) or kind not in NODE_FIELDS:
            bad.append('%s: type %r is not public' % (where, kind))
            continue
        if not nid.startswith(PREFIX[kind]):
            bad.append('%s: a %s id must start with %s' % (where, kind, PREFIX[kind]))
        if not isinstance(n.get('label'), str) or not n['label'].strip():
            bad.append('%s: no label' % where)
        extra = set(n) - {'id', 'type'} - NODE_FIELDS[kind]
        if extra:
            bad.append('%s: fields not allowed in public data: %s' % (where, ', '.join(sorted(extra))))
        for field, pattern in CODES.items():
            if field in n and (not isinstance(n[field], str) or not pattern.fullmatch(n[field])):
                bad.append('%s: %s must be a code matching %s, not a word' % (where, field, pattern.pattern))
        if 'level' in n and not (isinstance(n['level'], str) and n['level'] in LEVEL):
            bad.append('%s: level must be one of %s' % (where, ', '.join(sorted(LEVEL))))
        notes = [n[k] for k in ('countryNote', 'countryNoteEn') if k in n]
        if notes and (len(notes) != 2 or any(not isinstance(x, str) or not x.strip() for x in notes)):
            bad.append('%s: countryNote and countryNoteEn go together, both as text' % where)
        if 'year' in n and (not isinstance(n['year'], int) or isinstance(n['year'], bool)):
            bad.append('%s: year must be a whole number' % where)
        for k in ('intro', 'introEn', 'bio', 'bioEn'):
            if k in n and (not isinstance(n[k], str) or not n[k].strip()):
                bad.append('%s: %s must be text, leave the field out when there is none' % (where, k))
        if 'wiki' in n and not (isinstance(n['wiki'], str) and WIKI_URL.fullmatch(n['wiki'])):
            bad.append('%s: wiki must be a Wikipedia article, https://<language>.wikipedia.org/wiki/<title>' % where)
        src = n.get('source', [])
        if not isinstance(src, list) or any(not isinstance(u, str) or not re.match(r'https?://', u) for u in src):
            bad.append('%s: source must be a list of http(s) links' % where)
        elif any(SEARCH_URL.match(u) for u in src):
            bad.append('%s: source is a page of search results, link the page itself' % where)
    seen = set()
    for e in data['edges']:
        where = 'edge %s %s > %s' % (e.get('type'), e.get('source'), e.get('target'))
        kind = e.get('type')
        if not isinstance(kind, str) or kind not in EDGE_FIELDS:
            bad.append('%s: type is not public' % where)
            continue
        if not isinstance(e.get('source'), str) or not isinstance(e.get('target'), str):
            bad.append('%s: source and target must be node ids' % where)
            continue
        key = (kind, e['source'], e['target'])
        if key in seen:
            bad.append('%s: duplicate edge' % where)
        seen.add(key)
        missing = [k for k in ('source', 'target') if e.get(k) not in nodes]
        if missing:
            bad.append('%s: %s is not a node' % (where, ' and '.join(missing)))
            continue
        extra = set(e) - {'type', 'source', 'target'} - EDGE_FIELDS[kind]
        if extra:
            bad.append('%s: fields not allowed in public data: %s' % (where, ', '.join(sorted(extra))))
        if kind in ENDS:
            src, dst = ENDS[kind]
            ends = [nodes[e[k]].get('type') for k in ('source', 'target')]
            if any(not isinstance(x, str) for x in ends) or ends[0] not in src or ends[1] not in dst:
                bad.append('%s: must run from %s to %s' % (where, '/'.join(sorted(src)), '/'.join(sorted(dst))))
        if kind in LINEAGE:
            if not isinstance(e.get('note'), str) or not e['note'].strip():
                bad.append('%s: a lineage line needs a note' % where)
            for field, allowed in (('how', HOW), ('aspect', ASPECT)):
                v = e.get(field, [])
                if not isinstance(v, list) or any(not isinstance(x, str) or x not in allowed for x in v):
                    bad.append('%s: %s must be a list drawn from %s' % (where, field, ', '.join(sorted(allowed))))
        ref = e.get('ref', [])
        if isinstance(ref, str):  # an award line may carry a single link
            ref = [ref]
        if not isinstance(ref, list) or any(not isinstance(u, str) or not re.match(r'https?://', u) for u in ref):
            bad.append('%s: ref must be an http(s) link or a list of them' % where)
    # a node nothing connects to has no page worth opening (a translator left behind when the private lines were cut, for one)
    used = {x for e in data['edges'] for x in (e.get('source'), e.get('target')) if isinstance(x, str)}
    for nid in nodes:
        if nid not in used:
            bad.append('node %s: no line connects to it' % nid)
    word = re.compile(forbidden, re.I) if forbidden else None
    for item, where in [(n, 'node %s' % n.get('id')) for n in data['nodes']] + \
                       [(e, 'edge %s %s > %s' % (e.get('type'), e.get('source'), e.get('target'))) for e in data['edges']]:
        for s in strings(item):
            if PERSONAL_URL.search(s):
                bad.append('%s: link into a personal account: %s' % (where, PERSONAL_URL.search(s).group(0)))
            if EMAIL.search(s):
                bad.append('%s: contains an e-mail address' % where)
            if word and word.search(s):
                bad.append('%s: contains forbidden text %r' % (where, word.search(s).group(0)))
    return bad


def main(argv):
    path = argv[1] if len(argv) > 1 else 'data.json'
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError) as err:
        print('cannot read %s: %s' % (path, err))
        return 1
    bad = validate(data, os.environ.get('FORBIDDEN') or None)
    for line in bad[:200]:
        print(line)
    if bad:
        print('\n%d problem(s) in %s' % (len(bad), path))
        return 1
    print('ok: %d nodes, %d edges' % (len(data['nodes']), len(data['edges'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
