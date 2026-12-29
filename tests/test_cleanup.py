import unittest
from unittest.mock import patch

from Scripts import cleanup
from Scripts.cleanup import IMAGES, N60, X86, old_releases, old_runs


def release(name, day, **changes):
    return {
        'tag_name': f'{name}-{day}-1', 'id': day, 'published_at': f'2026-12-{day:02}T00:00:00Z',
        'draft': False, 'prerelease': False,
        'assets': [{'name': n, 'state': 'uploaded', 'size': 100} for n in IMAGES.get(name, ())],
        **changes,
    }


def run(name, number, status='completed', conclusion='success'):
    return {'id': number, 'path': f'.github/workflows/{name}.yml', 'status': status, 'conclusion': conclusion}


def artifact(name, number, kind='firmware', **changes):
    return {
        'id': number, 'workflow_run': {'id': number}, 'name': f'{name}-{kind}-{number}',
        'created_at': f'2026-12-{number:02}T00:00:00Z', 'expired': False, 'size_in_bytes': 100, **changes,
    }


class RetentionTests(unittest.TestCase):
    def test_releases_keep_one_complete_build_per_device(self):
        partial = release(X86, 9)
        partial['assets'].pop()
        releases = [release(X86, 6), partial, release(N60, 3), release(N60, 2),
                    release('N60-PRO-237-DAE-DOONA', 1), release(X86, 5),
                    release(N60, 7, draft=True), release(X86, 4, prerelease=True), release('other', 1)]
        self.assertCountEqual(old_releases(releases), [f'{N60}-2-1', 'N60-PRO-237-DAE-DOONA-1-1', f'{X86}-5-1'])

    def test_no_complete_release_keeps_history(self):
        self.assertEqual(list(old_releases([release(N60, 3, assets=[]), release('N60-PRO-237-DAED', 1)])), [])

    def test_runs_ignore_tests_failures_and_in_progress_builds(self):
        runs = [run(N60, 1), run(X86, 2), run(N60, 3), run(X86, 4), run(N60, 5),
                run(X86, 6, conclusion='failure'), run(X86, 7, 'in_progress', None),
                run('other', 8), run(N60, 9)]
        artifacts = [artifact(N60, 3), artifact(X86, 4), artifact(N60, 1), artifact(X86, 2),
                     artifact(N60, 5, 'config'), artifact(X86, 6, 'diagnostics'),
                     artifact(X86, 7), artifact(N60, 8), artifact(N60, 9, expired=True)]
        self.assertCountEqual(old_runs(runs, artifacts), [1, 2, 5, 6, 9])

    def test_missing_firmware_does_not_delete_unidentified_runs(self):
        runs = [run(N60, 1), run(N60, 2)]
        self.assertEqual(list(old_runs(runs, [artifact(N60, 2, 'config')])), [2])

    @patch('Scripts.cleanup.subprocess.run')
    def test_preview_and_apply(self, command):
        with patch.object(cleanup, 'list_all', return_value=[release(X86, 1), release(X86, 2)]):
            with patch('sys.argv', ['cleanup.py', 'releases']):
                cleanup.main()
                command.assert_not_called()
            with patch('sys.argv', ['cleanup.py', 'releases', '--apply']):
                cleanup.main()
                command.assert_called_once_with(['gh', 'release', 'delete', f'{X86}-1-1', '--cleanup-tag', '--yes'], check=True)


if __name__ == '__main__':
    unittest.main()
