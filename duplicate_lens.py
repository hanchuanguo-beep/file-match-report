"""File Match Report · 文件查重报告"""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys


def fail_walk(error):
    raise error


def file_digest(path):
    digest = sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def duplicate_groups(root, skipped=None):
    """按内容查重。读不了的文件记入 skipped 后跳过；同一文件的多个硬链接只算一次。"""
    if skipped is None:
        skipped = []
    by_size = defaultdict(list)
    seen_inodes = set()
    for directory, _, files in os.walk(root, onerror=fail_walk):
        for filename in files:
            path = Path(directory) / filename
            try:
                metadata = path.lstat()
            except OSError as error:
                skipped.append((path.relative_to(root).as_posix(), error.strerror or str(error)))
                continue
            if not stat.S_ISREG(metadata.st_mode):
                continue
            inode = (metadata.st_dev, metadata.st_ino)
            if inode in seen_inodes:
                continue
            seen_inodes.add(inode)
            by_size[metadata.st_size].append(path)

    groups = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_digest = defaultdict(list)
        for path in paths:
            try:
                digest = file_digest(path)
            except OSError as error:
                skipped.append((path.relative_to(root).as_posix(), error.strerror or str(error)))
                continue
            by_digest[digest].append(path.relative_to(root).as_posix())
        for digest, matches in by_digest.items():
            if len(matches) > 1:
                groups.append({'bytes_per_file': size, 'sha256': digest, 'files': sorted(matches)})
    return sorted(groups, key=lambda group: (-group['bytes_per_file'], group['files']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--json', action='store_true', help='输出 JSON 清单')
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error('directory must be an existing directory')
    skipped = []
    try:
        groups = duplicate_groups(args.directory, skipped)
    except OSError as error:
        parser.exit(1, f'File scan failed: {error}\n')
    for path, reason in skipped:
        print(f'跳过 {path!r}：{reason}', file=sys.stderr)
    if args.json:
        print(json.dumps(groups, indent=2, ensure_ascii=True))
        return
    print(f'文件查重报告 · {len(groups)} 组')
    for group in groups:
        print(f'\n  {len(group["files"])} 个文件 · 每个 {group["bytes_per_file"]:,} 字节')
        for path in group['files']:
            print(f'    {path!r}')


if __name__ == '__main__':
    main()
