"""Phase 3B.1 HTTP-edge security tests (HB-01/HB-02).

Characterization + guard tests for the app.py hardening helpers: confined asset
paths, verified TLS context, bounded JSON bodies, explicit bind policy, and
loopback-only account provisioning decisions. No server is started.
"""
import ssl
import sys
import unittest
from pathlib import Path
from unittest import mock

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
        for value in ("127.0.0.1", "localhost", "127.0.0.2"):
            self.assertEqual(app.validate_bind(value), value)

    def test_broad_bind_requires_explicit_opt_in(self):
        for value in ("0.0.0.0", "192.168.1.5", "127.0.0.1.nip.io", "127.evil.example"):
            with self.assertRaises(ValueError):
                app.validate_bind(value)
        self.assertEqual(app.validate_bind("0.0.0.0", allow_non_loopback=True), "0.0.0.0")
        self.assertEqual(app.validate_bind("game.example", allow_non_loopback=True), "game.example")
        with self.assertRaises(ValueError):
            app.validate_bind("")

    def test_ipv6_bind_is_rejected_early(self):
        # Listeners are AF_INET-only; accept then fail would be misleading.
        for value in ("::1", "::"):
            with self.assertRaises(ValueError):
                app.validate_bind(value)
        with self.assertRaises(ValueError):
            app.validate_bind("::1", allow_non_loopback=True)

    def test_loopback_peer_detection(self):
        for value in ("127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost"):
            self.assertTrue(app.is_loopback_peer(value), value)
        for value in ("192.168.1.2", "8.8.8.8", ""):
            self.assertFalse(app.is_loopback_peer(value), value)

    def test_loopback_origin_guard(self):
        for value in ("http://127.0.0.1:19083", "https://127.0.0.1:18443",
                      "http://localhost:19083", "http://[::1]:19083"):
            self.assertTrue(app.loopback_origin_allowed(value), value)
        for value in ("https://evil.example", "http://127.0.0.1.evil.example",
                      "null", "", "ftp://127.0.0.1"):
            self.assertFalse(app.loopback_origin_allowed(value), value)


class AssetBoundaryTests(unittest.TestCase):
    def test_safe_asset_path_stays_under_www(self):
        path = app.safe_asset_path("/rez/icon/a.png")
        self.assertIsNotNone(path)
        path.relative_to(app.WWW.resolve())

    def test_asset_path_traversal_is_rejected(self):
        for value in ("/../server/app.py", "/rez/../../server/app.py",
                      "/%2e%2e/server/app.py", "\\..\\server\\app.py",
                      "/rez/%00.png", "/rez/%5c..%5c..%5cserver/app.py",
                      "rez/a.png"):
            self.assertIsNone(app.safe_asset_path(value), value)

    def test_percent_encoded_separators_are_rejected(self):
        # Encoded NUL/backslash used to pass the raw-string check.
        self.assertIsNone(app.safe_asset_path("/rez/%00.png"))
        self.assertIsNone(app.safe_asset_path("/rez/%5c..%5c..%5cserver/app.py"))
        self.assertIsNotNone(app.safe_asset_path("/rez/a%20b.png"))

    def test_mirror_url_keeps_request_path(self):
        self.assertEqual(app.asset_mirror_url("/rez/a.swf"),
                         "https://netzone.id.vn/rez/a.swf")
        self.assertEqual(app.asset_mirror_url("rez/a.png"),
                         "https://netzone.id.vn/rez/a.png")

    def test_asset_tls_context_verifies_certificates(self):
        context = app.asset_ssl_context()
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_only_the_https_mirror_host_may_supply_bytes(self):
        self.assertTrue(app.allowed_mirror_response_url("https://netzone.id.vn/rez/a.png"))
        self.assertTrue(app.allowed_mirror_response_url("https://netzone.id.vn:443/rez/a.png"))
        for value in ("http://netzone.id.vn/rez/a.png",
                      "https://netzone.id.vn.evil.example/rez/a.png",
                      "https://evil.example/rez/a.png",
                      "file:///etc/passwd", "", "not a url"):
            self.assertFalse(app.allowed_mirror_response_url(value), value)

    def test_mirror_response_is_capped(self):
        class Response:
            def __init__(self, data, declared=None):
                self.headers = {} if declared is None else {"Content-Length": str(declared)}
                self._data = data

            def read(self, amount):
                return self._data[:amount]

        with mock.patch.object(app, "ASSET_MAX_BYTES", 4):
            self.assertEqual(app.read_mirror_asset(Response(b"abcd")), b"abcd")
            self.assertEqual(app.read_mirror_asset(Response(b"ab", declared="nope")), b"ab")
            self.assertIsNone(app.read_mirror_asset(Response(b"", declared=5)))
            self.assertIsNone(app.read_mirror_asset(Response(b"abcde")))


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
