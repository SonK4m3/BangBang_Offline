"""Characterization tests for SQLite guards and helpers (Phase 3B.0).

All databases are temporary copies. These tests must never open the bundled
`data/bangbang.sqlite3`; every storage call receives an explicit temp path.
"""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import storage  # noqa: E402


class StorageGuardTests(unittest.TestCase):
    def _temp_db(self, user_version):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "fixture.sqlite3"
        db = sqlite3.connect(path)
        db.execute("CREATE TABLE fixture (id INTEGER PRIMARY KEY, value TEXT)")
        db.execute(f"PRAGMA user_version={int(user_version)}")
        db.commit()
        db.close()
        return path

    def test_wrong_schema_version_is_rejected(self):
        path = self._temp_db(storage.SCHEMA_VERSION + 1)
        with self.assertRaises(RuntimeError):
            with storage.connection(path):
                pass

    def test_supported_version_opens_with_foreign_keys(self):
        path = self._temp_db(storage.SCHEMA_VERSION)
        with storage.connection(path) as db:
            enabled, = db.execute("PRAGMA foreign_keys").fetchone()
            self.assertEqual(enabled, 1)
            version, = db.execute("PRAGMA user_version").fetchone()
            self.assertEqual(version, storage.SCHEMA_VERSION)

    def test_write_connection_commits(self):
        path = self._temp_db(storage.SCHEMA_VERSION)
        with storage.connection(path, write=True) as db:
            db.execute("INSERT INTO fixture (value) VALUES (?)", ("kept",))
        reader = sqlite3.connect(path)
        try:
            row = reader.execute("SELECT value FROM fixture").fetchone()
        finally:
            reader.close()
        self.assertEqual(row, ("kept",))

    def test_quote_escapes_embedded_quotes(self):
        self.assertEqual(storage.quote('a"b'), '"a""b"')

    def test_setting_key_scopes_personal_settings(self):
        self.assertEqual(storage.setting_key("inventory", 12345), "profile:12345:inventory")
        self.assertEqual(storage.setting_key("inventory", storage.PROFILE_ID), "inventory")
        self.assertEqual(storage.setting_key("settings", 12345), "settings")


if __name__ == "__main__":
    unittest.main()
