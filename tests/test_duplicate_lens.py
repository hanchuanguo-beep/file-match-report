import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from duplicate_lens import duplicate_groups  # noqa: E402


class DuplicateGroupsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        for path in self.root.rglob('*'):
            if path.is_file() and not path.is_symlink():
                path.chmod(0o644)
        self.tmp.cleanup()

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_groups_identical_content_across_folders(self):
        self.write('a.txt', b'same')
        self.write('sub/b.txt', b'same')
        self.write('c.txt', b'diff')
        groups = duplicate_groups(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]['files'], ['a.txt', 'sub/b.txt'])
        self.assertEqual(groups[0]['bytes_per_file'], 4)

    def test_same_size_different_content_is_not_duplicate(self):
        self.write('a.txt', b'abcd')
        self.write('b.txt', b'wxyz')
        self.assertEqual(duplicate_groups(self.root), [])

    def test_empty_directory(self):
        self.assertEqual(duplicate_groups(self.root), [])

    def test_symlinks_are_skipped(self):
        target = self.write('a.txt', b'same')
        os.symlink(target, self.root / 'link.txt')
        self.assertEqual(duplicate_groups(self.root), [])

    def test_hard_links_count_once(self):
        target = self.write('a.txt', b'same')
        os.link(target, self.root / 'hard.txt')
        self.assertEqual(duplicate_groups(self.root), [])

    @unittest.skipIf(os.name == 'nt' or (hasattr(os, 'geteuid') and os.geteuid() == 0), '需要普通用户权限')
    def test_unreadable_file_is_skipped_not_fatal(self):
        self.write('a.txt', b'same')
        self.write('b.txt', b'same')
        locked = self.write('c.txt', b'same')
        locked.chmod(0)
        skipped = []
        groups = duplicate_groups(self.root, skipped)
        self.assertEqual(groups[0]['files'], ['a.txt', 'b.txt'])
        self.assertEqual([path for path, _ in skipped], ['c.txt'])

    def test_larger_groups_first(self):
        self.write('s1', b'x')
        self.write('s2', b'x')
        self.write('l1', b'xxxx')
        self.write('l2', b'xxxx')
        sizes = [g['bytes_per_file'] for g in duplicate_groups(self.root)]
        self.assertEqual(sizes, [4, 1])


if __name__ == '__main__':
    unittest.main()
