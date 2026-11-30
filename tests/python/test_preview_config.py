"""Phase 3D preview runtime configuration tests (no server or database started).

Covers the opt-in helpers that let a container deployment (Railway) accept its
public HTTPS/WSS origin while local runs keep the Phase 3B.1 loopback behavior.
"""
import os
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import preview_config as preview  # noqa: E402


class FakeHandler:
    def __init__(self, headers=None, connection=None, peer="127.0.0.1"):
        self.headers = headers or {}
        self.connection = connection
        self.client_address = (peer, 54321)


def use_env(testcase, **values):
    """Set environment values for one test and restore them afterwards."""
    for name, value in values.items():
        previous = os.environ.get(name)

        def restore(name=name, previous=previous):
            if previous is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = previous
        os.environ[name] = value
        testcase.addCleanup(restore)


class PreviewFlagTests(unittest.TestCase):
    def test_preview_is_off_by_default(self):
        use_env(self, BB_PREVIEW_MODE='', BB_TRUST_PROXY='')
        self.assertFalse(preview.enabled())
        self.assertFalse(preview.trusted_proxy())

    def test_preview_is_opt_in(self):
        use_env(self, BB_PREVIEW_MODE='1')
        self.assertTrue(preview.enabled())


class OriginAllowlistTests(unittest.TestCase):
    def test_allowed_origins_are_normalized(self):
        use_env(self, BB_ALLOWED_ORIGINS=(
            'https://bangbang.up.railway.app/, https://Second.example:8443, '
            'not-an-origin, ftp://x'))
        self.assertEqual(preview.allowed_origins(),
                         ('https://bangbang.up.railway.app', 'https://second.example:8443'))

    def test_origin_allowed_requires_exact_match(self):
        use_env(self, BB_ALLOWED_ORIGINS='https://bangbang.up.railway.app')
        self.assertTrue(preview.origin_allowed('https://bangbang.up.railway.app'))
        self.assertTrue(preview.origin_allowed('https://bangbang.up.railway.app/'))
        for value in ('http://bangbang.up.railway.app', 'https://evil.example',
                      'https://bangbang.up.railway.app.evil.example', None, ''):
            self.assertFalse(preview.origin_allowed(value), value)


class ProxyHeaderTests(unittest.TestCase):
    def test_scheme_uses_forwarded_header_only_when_trusted(self):
        use_env(self, BB_TRUST_PROXY='0')
        handler = FakeHandler({'X-Forwarded-Proto': 'https'})
        self.assertEqual(preview.request_scheme(handler), 'http')
        os.environ['BB_TRUST_PROXY'] = '1'
        self.assertEqual(preview.request_scheme(handler), 'https')
        self.assertTrue(preview.cookie_secure(handler))
        self.assertFalse(preview.cookie_secure(FakeHandler({'X-Forwarded-Proto': 'http'})))

    def test_client_ip_requires_trusted_proxy(self):
        handler = FakeHandler({'X-Forwarded-For': '203.0.113.9, 10.0.0.1'}, peer='10.0.0.1')
        use_env(self, BB_TRUST_PROXY='0')
        self.assertEqual(preview.client_ip(handler), '10.0.0.1')
        os.environ['BB_TRUST_PROXY'] = '1'
        self.assertEqual(preview.client_ip(handler), '203.0.113.9')
        self.assertEqual(preview.client_ip(FakeHandler({'X-Forwarded-For': 'not-an-ip'},
                                                      peer='10.0.0.5')), '10.0.0.5')


class LoginRateLimitTests(unittest.TestCase):
    def setUp(self):
        preview.reset_login_rate_limits()

    def tearDown(self):
        preview.reset_login_rate_limits()

    def test_limiter_is_off_by_default(self):
        use_env(self, BB_LOGIN_RATE_MAX='0')
        for _ in range(50):
            self.assertTrue(preview.login_attempt_allowed('203.0.113.9'))

    def test_limiter_blocks_after_configured_attempts(self):
        use_env(self, BB_LOGIN_RATE_MAX='2', BB_LOGIN_RATE_WINDOW='60')
        self.assertTrue(preview.login_attempt_allowed('198.51.100.4'))
        self.assertTrue(preview.login_attempt_allowed('198.51.100.4'))
        self.assertFalse(preview.login_attempt_allowed('198.51.100.4'))
        self.assertTrue(preview.login_attempt_allowed('198.51.100.5'))

    def test_limiter_window_expires(self):
        use_env(self, BB_LOGIN_RATE_MAX='1', BB_LOGIN_RATE_WINDOW='10')
        self.assertTrue(preview.login_attempt_allowed('192.0.2.7', now=100.0))
        self.assertFalse(preview.login_attempt_allowed('192.0.2.7', now=105.0))
        self.assertTrue(preview.login_attempt_allowed('192.0.2.7', now=111.0))


if __name__ == "__main__":
    unittest.main()
