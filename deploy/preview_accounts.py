"""Provision private preview accounts into the mounted SQLite database.

Runs inside the preview container before the game server starts (see
``deploy/entrypoint.sh``). It never adds accounts when the deployment has not
explicitly configured them, and it always revokes stale seeded sessions and
seeded account passwords so a bundled sample database cannot be used to log in.

Environment:
  BB_DATABASE           SQLite file to update (default: /data/bangbang.sqlite3)
  BB_PREVIEW_ACCOUNTS   comma separated ``user:password`` entries (required)
"""
from __future__ import annotations

import os
import secrets
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'server'))

from auth_store import MIN_PASSWORD_LENGTH, password_record  # noqa: E402


def _accounts():
    raw = os.environ.get('BB_PREVIEW_ACCOUNTS', '')
    result = []
    for item in raw.split(','):
        item = item.strip()
        if not item:
            continue
        username, separator, password = item.partition(':')
        username, password = username.strip(), password
        if not separator or not 3 <= len(username) <= 32:
            raise SystemExit('BB_PREVIEW_ACCOUNTS entry has an invalid username: %r' % username)
        if len(password) < MIN_PASSWORD_LENGTH:
            raise SystemExit('BB_PREVIEW_ACCOUNTS password is too short for %r' % username)
        if any(existing[0] == username for existing in result):
            raise SystemExit('BB_PREVIEW_ACCOUNTS has a duplicate username: %r' % username)
        result.append((username, password))
    return result


def main() -> int:
    accounts = _accounts()
    if not accounts:
        raise SystemExit('BB_PREVIEW_ACCOUNTS is required for a preview deployment')
    database = Path(os.environ.get('BB_DATABASE', '/data/bangbang.sqlite3'))
    if not database.exists():
        raise SystemExit('Preview database is missing; entrypoint must seed %s' % database)

    connection = sqlite3.connect(database)
    try:
        connection.execute('PRAGMA foreign_keys=ON')
        with connection:
            # Seeded sessions are repository data and must never authenticate.
            connection.execute('DELETE FROM sessions')
            # Keep referenced seeded users (characters.username has a foreign
            # key) but replace every seeded password with an unknown secret.
            for (username,) in connection.execute('SELECT username FROM users').fetchall():
                salt, stored = password_record(secrets.token_hex(24))
                connection.execute('UPDATE users SET salt=?,pw=? WHERE username=?',
                                   (salt, stored, username))
            for username, password in accounts:
                salt, stored = password_record(password)
                connection.execute(
                    'INSERT INTO users(username,salt,pw,created) VALUES (?,?,?,?) '
                    'ON CONFLICT(username) DO UPDATE SET salt=excluded.salt,pw=excluded.pw',
                    (username, salt, stored, int(time.time())))
    finally:
        connection.close()
    print('[preview] provisioned %d account(s); seeded sessions revoked' % len(accounts))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
