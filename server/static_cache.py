"""Static-asset cache policy for the local HTTP server.

The client already addresses binary assets by content hash (``?v=<sha256>``) and
uses ``force-cache`` for them, while entry documents and catalog JSON keep stable
names. This module centralizes the HTTP cache policy so the server and the client
agree on what may be cached forever and what must be revalidated.
"""
from __future__ import annotations

import re

IMMUTABLE = 'public, max-age=31536000, immutable'
REVALIDATE = 'no-cache'

_ASSET_DIR = re.compile(r'^/html5/assets(?:_m\d+)?/')


def cache_control_for_path(path: str | None) -> str | None:
    """Return a Cache-Control value for a static request path, or None.

    ``None`` means "leave the response untouched" (API/health/WebSocket/admin
    responses manage their own headers).
    """
    value = str(path or '')
    if not value.startswith('/'):
        return None
    if value.startswith(('/api/', '/admin/', '/capi')):
        return None
    if value in ('/health', '/html5/ws'):
        return None
    if _ASSET_DIR.match(value):
        # URLs inside the asset packs are content-addressed and immutable.
        return IMMUTABLE
    if value.startswith(('/html5/', '/rez/', '/index.html')):
        # Catalogs and entry documents keep stable names; revalidate so updated
        # builds are picked up without re-downloading unchanged bodies (304).
        return REVALIDATE
    return None
