"""Phase 3B.1 authentication hardening tests (HB-03).

Temp SQLite databases only. Covers PBKDF2 storage, transparent legacy upgrade,
explicit provisioning policy, login throttling and the loopback test-account gate.
"""
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import auth_store  # noqa: E402
import storage  # noqa: E402


def make_temp_store():
    tmp = tempfile.TemporaryDirectory()
    path = Path(tmp.name) / "auth.sqlite3"
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE users (username TEXT PRIMARY KEY, salt TEXT NOT NULL, "
               "pw TEXT NOT NULL, created INTEGER NOT NULL)")
    db.execute("CREATE TABLE sessions (token TEXT PRIMARY KEY, username TEXT NOT NULL, "
               "cookie TEXT NOT NULL, exp REAL NOT NULL)")
    db.execute(f"PRAGMA user_version={storage.SCHEMA_VERSION}")
    db.commit()
    db.close()
    return tmp, path


class AuthHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.path = make_temp_store()
        self.addCleanup(self.tmp.cleanup)
        self.store = auth_store.Store(self.path)
        auth_store.reset_login_throttle()

    def _row(self, username):
        db = sqlite3.connect(self.path)
        try:
            return db.execute("SELECT salt,pw FROM users WHERE username=?", (username,)).fetchone()
        finally:
            db.close()

    def test_new_account_uses_kdf_not_plaintext(self):
        result = self.store.login("alice", "secret123", allow_create=True)
        self.assertTrue(result["success"])
        salt, stored = self._row("alice")
        self.assertTrue(stored.startswith(auth_store.KDF_NAME + "$"))
        self.assertNotIn("secret123", stored)
        self.assertTrue(auth_store.verify_password("secret123", salt, stored)[0])
        self.assertTrue(self.store.login("alice", "secret123")["success"])

    def test_legacy_sha256_is_upgraded_on_login(self):
        salt = "a1b2c3d4e5f60718"
        legacy = auth_store.hash_pw("legacy-pass", salt)
        db = sqlite3.connect(self.path)
        db.execute("INSERT INTO users VALUES (?,?,?,?)", ("legacy", salt, legacy, 0))
        db.commit()
        db.close()
        self.assertTrue(self.store.login("legacy", "legacy-pass")["success"])
        new_salt, upgraded = self._row("legacy")
        self.assertTrue(upgraded.startswith(auth_store.KDF_NAME + "$"))
        self.assertNotEqual(upgraded, legacy)
        self.assertTrue(auth_store.verify_password("legacy-pass", new_salt, upgraded)[0])

    def test_provisioning_requires_explicit_allow(self):
        # Safe default: a caller that forgets allow_create must not provision.
        result = self.store.login("stranger", "secret123")
        self.assertFalse(result["success"])
        self.assertIsNone(self._row("stranger"))
        self.assertFalse(self.store.login("stranger", "secret123", allow_create=False)["success"])
        self.assertIsNone(self._row("stranger"))
        self.assertTrue(self.store.login("stranger", "secret123", allow_create=True)["success"])

    def test_unknown_account_is_not_created_without_explicit_allow(self):
        result = self.store.login("ghost", "secret123", allow_create=False)
        self.assertFalse(result["success"])
        self.assertIsNone(self._row("ghost"))

    def test_unknown_account_still_spends_kdf_time(self):
        with mock.patch.object(auth_store, "verify_password",
                               wraps=auth_store.verify_password) as spy:
            result = self.store.login("nobody", "secret123", allow_create=False)
        self.assertFalse(result["success"])
        self.assertEqual(spy.call_count, 1)

    def test_local_test_account_requires_explicit_grant(self):
        blocked = self.store.login("1", "x")
        self.assertFalse(blocked["success"])
        # The HTTP edge grants both flags only for loopback peers.
        granted = self.store.login("1", "x", allow_create=True, allow_local_test=True)
        self.assertTrue(granted["success"])

    def test_repeated_failures_are_throttled_and_success_resets(self):
        self.assertTrue(self.store.login("bob", "correct-pass", allow_create=True)["success"])
        for _ in range(auth_store.LOGIN_MAX_FAILURES):
            self.assertFalse(self.store.login("bob", "wrong-pass")["success"])
        blocked = self.store.login("bob", "correct-pass")
        self.assertFalse(blocked["success"])
        self.assertEqual(blocked["message"], auth_store.THROTTLED_MESSAGE)
        auth_store.reset_login_throttle("bob")
        self.assertTrue(self.store.login("bob", "correct-pass")["success"])

    def test_throttle_check_is_serialized_under_concurrency(self):
        self.assertTrue(self.store.login("bob", "correct-pass", allow_create=True)["success"])
        auth_store.reset_login_throttle()
        original = auth_store.verify_password

        def slow_verify(*args):
            time.sleep(0.05)
            return original(*args)

        results = []
        barrier = threading.Barrier(8)

        def attempt():
            barrier.wait()
            results.append(self.store.login("bob", "wrong-pass"))

        with mock.patch.object(auth_store, "verify_password", slow_verify):
            threads = [threading.Thread(target=attempt) for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

        generic = sum(1 for item in results if item["message"] == auth_store.GENERIC_FAILURE)
        throttled = sum(1 for item in results if item["message"] == auth_store.THROTTLED_MESSAGE)
        self.assertEqual(generic, auth_store.LOGIN_MAX_FAILURES)
        self.assertEqual(throttled, 8 - auth_store.LOGIN_MAX_FAILURES)

    def test_throttle_table_stays_bounded(self):
        for index in range(auth_store.LOGIN_MAX_TRACKED_USERS + 64):
            auth_store._record_failure("user-%d" % index)
        self.assertLessEqual(len(auth_store._THROTTLE_FAILURES),
                             auth_store.LOGIN_MAX_TRACKED_USERS)

    def test_throttle_cap_does_not_evict_a_live_lockout(self):
        for _ in range(auth_store.LOGIN_MAX_FAILURES):
            auth_store._record_failure("victim")
        for index in range(auth_store.LOGIN_MAX_TRACKED_USERS + 64):
            auth_store._record_failure("flood-%d" % index)
        self.assertLessEqual(len(auth_store._THROTTLE_FAILURES),
                             auth_store.LOGIN_MAX_TRACKED_USERS)
        self.assertTrue(auth_store._throttle_blocked("victim"))

    def test_verify_password_rejects_tampered_and_malformed_records(self):
        salt, stored = auth_store.password_record("secret123")
        self.assertFalse(auth_store.verify_password("wrong", salt, stored)[0])
        self.assertFalse(auth_store.verify_password("secret123", salt, "pbkdf2_sha256$nan$x")[0])
        self.assertFalse(auth_store.verify_password("secret123", salt, "garbage")[0])
        legacy = auth_store.hash_pw("secret123", "saltsalt")
        self.assertEqual(auth_store.verify_password("secret123", "saltsalt", legacy),
                         (True, True))


if __name__ == "__main__":
    unittest.main()
