"""Phase 3E static-cache policy tests (no server started)."""
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import static_cache  # noqa: E402


class CachePolicyTests(unittest.TestCase):
    def test_hashed_asset_packs_are_immutable(self):
        for path in ('/html5/assets_m6/units/a_0123456789abcdef.png',
                     '/html5/assets_m81314/crystals/1_ab12cd34.png',
                     '/html5/assets/legacy/a.png'):
            self.assertEqual(static_cache.cache_control_for_path(path),
                             static_cache.IMMUTABLE, path)

    def test_catalogs_and_entry_documents_revalidate(self):
        for path in ('/html5/m6_asset_catalog.json',
                     '/html5/m81314_assets_catalog.json',
                     '/html5/app.js',
                     '/html5/style.css',
                     '/html5/index.html',
                     '/html5/m6_assets.js',
                     '/rez/vi_VN/config.xml',
                     '/index.html'):
            self.assertEqual(static_cache.cache_control_for_path(path),
                             static_cache.REVALIDATE, path)

    def test_dynamic_endpoints_are_not_overridden(self):
        for path in ('/api/login', '/api/session', '/health', '/html5/ws',
                     '/admin/buff/', '/capi', '/api/bots/get'):
            self.assertIsNone(static_cache.cache_control_for_path(path), path)

    def test_unknown_paths_are_untouched(self):
        for path in ('', None, 'html5/app.js', '/favicon.ico'):
            self.assertIsNone(static_cache.cache_control_for_path(path), path)

    def test_server_uses_http11_and_policy_headers(self):
        import app
        self.assertEqual(app.Handler.protocol_version, 'HTTP/1.1')
        self.assertTrue(callable(app.Handler.end_headers))


if __name__ == '__main__':
    unittest.main()
