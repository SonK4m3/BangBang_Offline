"""Precompressed static-asset helpers (gzip variants next to the source files).

Only files that already exist under ``www`` are considered; the caller passes the
already confinement-checked path. The helpers are pure and unit-testable.
"""
from __future__ import annotations

from pathlib import Path

GZIP_SUFFIX = '.gz'


def gzip_path_for(path: Path) -> Path:
    """Return the ``<name>.gz`` sibling for a compressible static file."""
    return path.with_name(path.name + GZIP_SUFFIX)


def accepts_gzip(accept_encoding: str | None) -> bool:
    """True when the client accepts gzip (``gzip`` with a non-zero q)."""
    if not accept_encoding:
        return False
    for part in str(accept_encoding).split(','):
        token, _, params = part.strip().partition(';')
        if token.strip().lower() != 'gzip':
            continue
        q = 1.0
        for param in params.split(';'):
            key, _, value = param.partition('=')
            if key.strip().lower() == 'q':
                try:
                    q = float(value)
                except ValueError:
                    q = 0.0
        return q > 0
    return False


def has_gzip_variant(path: Path) -> bool:
    """True when a precompressed sibling exists for ``path``."""
    try:
        return gzip_path_for(path).is_file()
    except OSError:
        return False
