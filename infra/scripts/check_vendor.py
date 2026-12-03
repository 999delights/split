#!/usr/bin/env python3
"""Verify that a vendored app_kit (Python) or app_kit_ui (Flutter) matches its MANIFEST exactly (for each app's CI).

    python tools/check_vendor.py vendor/app_kit [--version 0.2.0]
    python tools/check_vendor.py vendor/app_kit_ui [--version 0.2.0]

Fails (exit 1) on a changed, missing or extra file, or on another version than the one pinned with --version.
Standalone on purpose: an app copies this file next to its CI and needs nothing else.
"""
import argparse
import hashlib
import sys
from pathlib import Path

SKIP_DIRS = {'__pycache__', '.dart_tool', 'build'}
SKIP_SUFFIXES = {'.pyc', '.pyo'}


def check(directory, pinned=None):
    """A list of problems; empty means the copy is exact."""
    root = Path(directory)
    manifest = root / 'MANIFEST'
    if not manifest.is_file():
        return ['MANIFEST missing']
    lines = manifest.read_text(encoding='utf-8').splitlines()
    if not lines or not lines[0].startswith(('app_kit ', 'app_kit_ui ')):
        return ['MANIFEST has no version line']
    version = lines[0].split(' ', 1)[1].strip()
    problems = []
    if pinned and version != pinned:
        problems.append(f'version {version} is not the pinned {pinned}')
    expected = {}
    for line in lines[1:]:
        digest, _, name = line.partition('  ')
        if len(digest) != 64 or not name or name.startswith('/') or '..' in Path(name).parts:
            problems.append('bad MANIFEST line: ' + line)
            continue
        expected[name] = digest
    present = {path.relative_to(root).as_posix() for path in root.rglob('*')
               if path.is_file() and path.name != 'MANIFEST' and not SKIP_DIRS & set(path.relative_to(root).parts)
               and path.suffix not in SKIP_SUFFIXES}
    for name in sorted(set(expected) - present):
        problems.append('missing: ' + name)
    for name in sorted(present - set(expected)):
        problems.append('not in MANIFEST: ' + name)
    for name in sorted(set(expected) & present):
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected[name]:
            problems.append('changed: ' + name)
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('directory', help='the vendored copy, e.g. vendor/app_kit')
    parser.add_argument('--version', help='the version the app pins')
    args = parser.parse_args(argv)
    problems = check(args.directory, args.version)
    for problem in problems:
        print('app_kit vendor check: ' + problem)
    if not problems:
        print('app_kit vendor check: ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
