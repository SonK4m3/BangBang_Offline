"""Generate precompressed gzip catalogs for the local HTTP server.

The client already revalidates catalog/config JSON. Precompressing the files
removes most of the first-load bytes without changing client code: browsers send
``Accept-Encoding: gzip`` and decompress transparently.

Usage:
  runtime\\python\\python.exe dev\\compress_catalogs.py          # write stale/missing .gz
  runtime\\python\\python.exe dev\\compress_catalogs.py --check  # verify only
"""
from __future__ import annotations

import gzip
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML5 = ROOT / 'www' / 'html5'
SUFFIXES = ('.json',)


def targets():
    for path in sorted(HTML5.glob('*.json')):
        if path.suffix in SUFFIXES and path.name.endswith('.json'):
            yield path


def main(argv):
    check = '--check' in argv[1:]
    written = 0
    skipped = 0
    total_raw = 0
    total_gz = 0
    missing = []
    for source in targets():
        target = source.with_name(source.name + '.gz')
        raw = source.read_bytes()
        total_raw += len(raw)
        if check:
            if not target.is_file():
                missing.append(source.name)
            else:
                total_gz += target.stat().st_size
            continue
        if target.is_file() and target.stat().st_mtime >= source.stat().st_mtime:
            skipped += 1
            total_gz += target.stat().st_size
            continue
        with gzip.open(target, 'wb', compresslevel=9) as handle:
            handle.write(raw)
        written += 1
        total_gz += target.stat().st_size
        print(f'compressed {source.name}: {len(raw)} -> {target.stat().st_size} bytes')
    if check:
        if missing:
            print('missing .gz files: ' + ', '.join(missing))
            return 1
        print(f'check ok: {len(list(targets()))} catalogs, gzip {total_gz / (1024 * 1024):.1f} MB')
        return 0
    print(f'wrote {written}, skipped {skipped}: {total_raw / (1024 * 1024):.1f} MB -> {total_gz / (1024 * 1024):.1f} MB')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
