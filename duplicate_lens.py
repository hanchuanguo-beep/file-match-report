"""File Match Report · 文件查重报告"""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import stat


def fail_walk(error):
    raise error


def file_digest(path):
    digest = sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def duplicate_groups(root):
    by_size = defaultdict(list)
    for directory, _, files in os.walk(root, onerror=fail_walk):
        for filename in files:
            path = Path(directory) / filename
            metadata = path.lstat()
            if stat.S_ISREG(metadata.st_mode):
                by_size[metadata.st_size].append(path)

    groups = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_digest = defaultdict(list)
        for path in paths:
            by_digest[file_digest(path)].append(path.relative_to(root).as_posix())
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
    try:
        groups = duplicate_groups(args.directory)
    except OSError as error:
        parser.exit(1, f'File scan failed: {error}\n')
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
