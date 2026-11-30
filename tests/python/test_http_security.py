"""Phase 3B.1 HTTP-edge security tests (HB-01/HB-02).

Characterization + guard tests for the app.py hardening helpers: confined asset
paths, verified TLS context, bounded JSON bodies, explicit bind policy, and
loopback-only account provisioning decisions. No server is started.
"""
import ssl
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import app  # noqa: E402
import policy  # noqa: E402
import sixcube_server  # noqa: E402


class BindPolicyTests(unittest.TestCase):
    def test_default_bind_is_loopback(self):
        self.assertEqual(app.DEFAULT_BIND, "127.0.0.1")
        self.assertEqual(sixcube_server.start_sixcube.__defaults__[0], "127.0.0.1")
        self.assertEqual(sixcube_server._serve.__defaults__[0], "127.0.0.1")
        self.assertEqual(policy.start_policy_servers.__defaults__[0], "127.0.0.1")
        self.assertEqual(policy._serve.__defaults__[0], "127.0.0.1")

    def test_loopback_binds_are_accepted(self):
        for value in ("127.0.0.1", "localhost", "::1", "127.0.0.2"):
            self.assertEqual(app.validate_bind(value), value)

    def test_broad_bind_requires_explicit_opt_in(self):
        with self.assertRaises(ValueError):
            app.validate_bind("0.0.0.0")
        self.assertEqual(app.validate_bind("0.0.0.0", allow_non_loopback=True), "0.0.0.0")
        with self.assertRaises(ValueError):
            app.validate_bind("")

    def test_loopback_peer_detection(self):
        for value in ("127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost"):
            self.assertTrue(app.is_loopback_peer(value), value)
        for value in ("192.168.1.2", "8.8.8.8", ""):
            self.assertFalse(app.is_loopback_peer(value), value)


class AssetBoundaryTests(unittest.TestCase):
    def test_safe_asset_path_stays_under_www(self):
        path = app.safe_asset_path("/rez/icon/a.png")
        self.assertIsNotNone(path)
        path.relative_to(app.WWW.resolve())

    def test_asset_path_traversal_is_rejected(self):
        for value in ("/../server/app.py", "/rez/../../server/app.py",
                      "/%2e%2e/server/app.py", "\\..\\server\\app.py", "rez/a.png"):
            self.assertIsNone(app.safe_asset_path(value), value)

    def test_mirror_url_keeps_request_path(self):
        self.assertEqual(app.asset_mirror_url("/rez/a.swf"),
                         "https://netzone.id.vn/rez/a.swf")
        self.assertEqual(app.asset_mirror_url("rez/a.png"),
                         "https://netzone.id.vn/rez/a.png")

    def test_asset_tls_context_verifies_certificates(self):
        context = app.asset_ssl_context()
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)


class JsonBodyBoundTests(unittest.TestCase):
    def test_body_length_parser(self):
        self.assertEqual(app.bounded_body_length(""), 0)
        self.assertEqual(app.bounded_body_length("12"), 12)
        self.assertEqual(app.bounded_body_length(" 12 "), 12)
        self.assertIsNone(app.bounded_body_length("65537"))
        self.assertIsNone(app.bounded_body_length("-1"))
        self.assertIsNone(app.bounded_body_length("abc"))

    def test_json_body_bound_is_bounded(self):
        self.assertLessEqual(app.MAX_JSON_BODY, 256 * 1024)
        self.assertEqual(app.bounded_body_length(str(app.MAX_JSON_BODY)), app.MAX_JSON_BODY)


if __name__ == "__main__":
    unittest.main()
