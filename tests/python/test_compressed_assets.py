"""Precompressed asset helper tests (no server started)."""
import sys
import tempfile
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVER))

import compressed_assets  # noqa: E402


class CompressedAssetTests(unittest.TestCase):
    def test_accepts_gzip(self):
        for value in ('gzip', 'gzip, deflate, br', 'br;q=1, gzip;q=0.8',
                      'GZIP', 'deflate, gzip;q=1'):
            self.assertTrue(compressed_assets.accepts_gzip(value), value)
        for value in (None, '', 'identity', 'br', 'gzip;q=0', 'gzip;q=0.0'):
            self.assertFalse(compressed_assets.accepts_gzip(value), value)

    def test_gzip_path_and_variant(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'catalog.json'
            source.write_text('{"a":1}', encoding='utf-8')
            self.assertFalse(compressed_assets.has_gzip_variant(source))
            target = compressed_assets.gzip_path_for(source)
            self.assertEqual(target.name, 'catalog.json.gz')
            target.write_bytes(b'\x1f\x8b')
            self.assertTrue(compressed_assets.has_gzip_variant(source))

    def test_precompressed_catalogs_are_not_stale(self):
        catalogs = sorted((ROOT / 'www' / 'html5').glob('*.json'))
        variants = [source for source in catalogs
                    if compressed_assets.has_gzip_variant(source)]
        if not variants:
            self.skipTest('no precompressed catalogs in this checkout')
        for source in variants:
            target = compressed_assets.gzip_path_for(source)
            self.assertGreaterEqual(target.stat().st_mtime, source.stat().st_mtime,
                                    target.name)


if __name__ == '__main__':
    unittest.main()
