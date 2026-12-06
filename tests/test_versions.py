import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from check_version import check, has_notes, number  # noqa: E402
from release_notes import notes  # noqa: E402

LOG = '# Log\n\n## v1.1.0 (today)\n\n- added a book\n\n## v1.0.0\n\n- first\n'
OLD = {'format': 1, 'version': '1.0.0', 'nodes': [{'id': 'a-one'}], 'edges': []}


def now(version, **change):
    return dict(OLD, version=version, **change)


def read(name):
    with open(os.path.join(ROOT, name), encoding='utf-8') as f:
        return f.read()


class CheckVersionTest(unittest.TestCase):
    def test_changed_data_with_a_higher_version_passes(self):
        self.assertEqual(check(OLD, now('1.1.0', nodes=[{'id': 'a-one'}, {'id': 'a-two'}]), LOG), [])

    def test_changed_data_with_the_same_version_is_refused(self):
        found = check(OLD, now('1.0.0', nodes=[]), LOG)
        self.assertTrue(any('did not go up' in line for line in found), found)

    def test_changed_data_with_a_lower_version_is_refused(self):
        found = check(dict(OLD, version='1.1.0'), now('1.0.0', edges=[{'type': 'wrote'}]), LOG)
        self.assertTrue(any('did not go up' in line for line in found), found)

    def test_a_change_of_format_alone_also_needs_a_higher_version(self):
        found = check(OLD, now('1.0.0', format=2), LOG)
        self.assertTrue(any('did not go up' in line for line in found), found)

    def test_notes_for_a_longer_version_do_not_count(self):
        log = '## v1.2.0-beta\n\n- trial\n\n## v1.0.0\n\n- first\n'
        self.assertFalse(has_notes(log, '1.2.0'))
        self.assertIsNone(notes(log, '1.2.0'))
        self.assertTrue(has_notes(log, '1.2.0-beta'))

    def test_unchanged_data_may_keep_its_version(self):
        self.assertEqual(check(OLD, now('1.0.0'), LOG), [])

    def test_unchanged_data_may_not_go_back_a_version(self):
        self.assertTrue(check(dict(OLD, version='1.1.0'), now('1.0.0'), LOG))

    def test_first_version_after_none_passes(self):
        before = {'nodes': OLD['nodes'], 'edges': []}
        self.assertEqual(check(before, now('1.0.0'), LOG), [])

    def test_versions_compare_as_numbers(self):
        self.assertGreater(number('1.10.0'), number('1.9.0'))
        self.assertEqual(number('v1.0.0'), (0, 0, 0))
        self.assertEqual(number(None), (0, 0, 0))

    def test_a_version_needs_notes(self):
        found = check(OLD, now('1.2.0', nodes=[]), LOG)
        self.assertEqual(found, ['CHANGELOG.md has no notes under "## v1.2.0"'])
        self.assertFalse(has_notes('## v1.2.0\n\n## v1.1.0\n\n- x\n', '1.2.0'))

    def test_missing_or_malformed_version_is_refused(self):
        self.assertTrue(check(OLD, {'nodes': [], 'edges': []}, LOG))
        self.assertTrue(check(OLD, now('next'), LOG))

    def test_the_script_runs_on_files(self):
        folder = tempfile.mkdtemp()
        paths = []
        for name, value in (('before.json', OLD), ('now.json', now('1.0.0', nodes=[])), ('log.md', LOG)):
            paths.append(os.path.join(folder, name))
            with open(paths[-1], 'w', encoding='utf-8') as f:
                f.write(value if isinstance(value, str) else json.dumps(value))
        p = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'check_version.py'), *paths], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn('did not go up', p.stdout)


class ReleaseNotesTest(unittest.TestCase):
    def test_notes_stop_at_the_next_version(self):
        self.assertEqual(notes(LOG, '1.1.0'), '- added a book')
        self.assertEqual(notes(LOG, '1.0.0'), '- first')
        self.assertIsNone(notes(LOG, '1.0'))

    def test_the_published_version_has_notes_and_is_the_newest_section(self):
        version = json.loads(read('data.json'))['version']
        log = read('CHANGELOG.md')
        self.assertTrue(notes(log, version), 'CHANGELOG.md has no "## v%s" section' % version)
        self.assertEqual(log[log.index('\n## v') + 5:].split()[0], version)


class FormatCopyTest(unittest.TestCase):
    def test_the_data_states_the_format_of_the_copy(self):
        self.assertEqual(json.loads(read('data.json'))['format'], json.loads(read('format.json'))['format'])


if __name__ == '__main__':
    unittest.main()
