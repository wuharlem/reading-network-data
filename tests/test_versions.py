import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from check_version import check, has_notes, number  # noqa: E402
from release_notes import notes, release_commit  # noqa: E402

LOG = '# Log\n\n## v1.1.0 (today)\n\n- added a book\n\n## v1.0.0\n\n- first\n'
OLD = {'format': 1, 'version': '1.0.0', 'nodes': [{'id': 'a-one'}], 'edges': []}


def now(version, **change):
    return dict(OLD, version=version, **change)


def read(name):
    with open(os.path.join(ROOT, name), encoding='utf-8') as f:
        return f.read()


class History:
    """A throwaway git repository to try release_commit() on."""

    def __init__(self, folder):
        self.root = folder
        self.git('init', '-q', '-b', 'main')

    def git(self, *args):
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.org', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@example.org')
        got = subprocess.run(('git', '-C', self.root, '-c', 'commit.gpgsign=false') + args, capture_output=True, text=True, env=env)
        assert got.returncode == 0, got.stderr
        return got.stdout.strip()

    def commit(self, version=None, noted=(), spaced=False):
        """One commit; with a version, data.json is rewritten, and CHANGELOG.md gets a section per noted version."""
        if version:
            with open(os.path.join(self.root, 'data.json'), 'w', encoding='utf-8') as f:
                data = dict(OLD, version=version)
                f.write(json.dumps(data, indent=2) if spaced else json.dumps(data, separators=(',', ':')))
        with open(os.path.join(self.root, 'CHANGELOG.md'), 'a', encoding='utf-8') as f:
            f.write(''.join('## v%s\n\n- notes\n\n' % v for v in noted) or '\n')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'c')
        return self.git('rev-parse', 'HEAD')


class ReleaseCommitTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.h = History(folder.name)

    def test_the_tag_belongs_on_the_commit_that_brought_the_version(self):
        self.h.commit('1.0.0', noted=['1.0.0'])
        bump = self.h.commit('1.1.0', noted=['1.1.0'])
        self.h.commit()
        self.h.commit()
        self.assertEqual(release_commit(self.h.root), bump)

    def test_however_data_json_is_spaced(self):
        self.h.commit('1.0.0', noted=['1.0.0'])
        bump = self.h.commit('1.1.0', noted=['1.1.0'], spaced=True)
        self.h.commit()
        self.assertEqual(release_commit(self.h.root), bump)

    def test_a_version_whose_notes_came_later_is_tagged_where_the_notes_arrived(self):
        self.h.commit('1.0.0', noted=['1.0.0'])
        self.h.commit('1.1.0')
        fixed = self.h.commit(noted=['1.1.0'])
        self.assertEqual(release_commit(self.h.root), fixed)

    def test_a_version_brought_back_after_a_revert_is_tagged_on_its_second_arrival(self):
        self.h.commit('1.0.0', noted=['1.0.0', '1.1.0'])
        self.h.commit('1.1.0')
        self.h.commit('1.0.0')
        again = self.h.commit('1.1.0')
        self.assertEqual(release_commit(self.h.root), again)

    def test_a_merged_branch_is_tagged_on_the_merge_not_on_the_branch(self):
        self.h.commit('1.0.0', noted=['1.0.0'])
        self.h.git('checkout', '-q', '-b', 'bump')
        self.h.commit('1.1.0', noted=['1.1.0'])
        self.h.git('checkout', '-q', 'main')
        with open(os.path.join(self.h.root, 'other.txt'), 'w') as f:
            f.write('work merged meanwhile')
        self.h.git('add', '-A')
        self.h.git('commit', '-q', '-m', 'other')
        self.h.git('merge', '-q', '--no-ff', '-m', 'merge', 'bump')
        merge = self.h.git('rev-parse', 'HEAD')
        self.h.commit()
        self.assertEqual(release_commit(self.h.root), merge)

    def test_data_repaired_without_a_new_version_is_tagged_where_the_repair_landed(self):
        self.h.commit('1.0.0', noted=['1.0.0'])
        self.h.commit('1.1.0', noted=['1.1.0'])
        with open(os.path.join(self.h.root, 'data.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(OLD, version='1.1.0', nodes=[{'id': 'a-one'}, {'id': 'a-two'}]), f)
        repaired = self.h.commit()
        self.h.commit()
        self.assertEqual(release_commit(self.h.root), repaired)

    def test_a_clone_without_its_history_is_refused(self):
        self.h.commit('1.0.0', noted=['1.0.0'])
        self.h.commit('1.1.0', noted=['1.1.0'])
        self.h.commit()
        with tempfile.TemporaryDirectory() as shallow:
            got = subprocess.run(['git', 'clone', '-q', '--depth', '1', 'file://' + self.h.root, shallow], capture_output=True, text=True)
            self.assertEqual(got.returncode, 0, got.stderr)
            with self.assertRaises(SystemExit) as stopped:
                release_commit(shallow)
            self.assertIn('whole history', str(stopped.exception))

    def test_nothing_to_tag_when_the_version_has_no_notes(self):
        self.h.commit('1.0.0')
        self.assertIsNone(release_commit(self.h.root))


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
