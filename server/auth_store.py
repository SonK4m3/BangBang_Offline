"""Local web login semantics, persisted transactionally in SQLite.

Phase 3B.1 hardening (HB-03):
- password storage uses PBKDF2-HMAC-SHA256 with a per-user salt; legacy salted
  SHA-256 records from earlier phases are accepted once and upgraded in place on
  a successful login (no forced reset, no data loss);
- account auto-provisioning is an explicit caller decision (the HTTP edge allows
  it only for loopback peers);
- repeated failed logins for one username are throttled in memory (no lockout
  persistence, no new dependency);
- the legacy one-character local test account is only reachable when the caller
  explicitly grants loopback test access.
"""
import hashlib
import hmac
import secrets
import threading
import time

from storage import connection
from account_lifecycle import account_lock, blocked, valid_user

KDF_NAME = 'pbkdf2_sha256'
KDF_ITERATIONS = 200_000
KDF_SALT_BYTES = 16
MIN_PASSWORD_LENGTH = 6
MAX_LOGIN_FIELD = 256
LOGIN_WINDOW_SECONDS = 300.0
LOGIN_MAX_FAILURES = 5
LOGIN_MAX_TRACKED_USERS = 4096
GENERIC_FAILURE = 'Sai tài khoản hoặc mật khẩu.'
THROTTLED_MESSAGE = 'Sai tài khoản hoặc mật khẩu. Thử lại sau ít phút nếu đăng nhập nhiều lần.'
DELETED_MESSAGE = 'Tài khoản đã bị xóa. Liên hệ quản trị local.'

_THROTTLE_LOCK = threading.Lock()
_THROTTLE_FAILURES = {}


def hash_pw(password, salt):
    """Legacy salted SHA-256, kept only to verify imported records."""
    return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()


def password_record(password):
    """Return (salt_hex, stored_hash) using the current KDF."""
    salt = secrets.token_hex(KDF_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'),
                                 bytes.fromhex(salt), KDF_ITERATIONS).hex()
    return salt, f'{KDF_NAME}${KDF_ITERATIONS}${digest}'


def verify_password(password, salt, stored):
    """Return (ok, needs_upgrade) for legacy or current password records."""
    if not isinstance(salt, str) or not isinstance(stored, str):
        return False, False
    if stored.startswith(KDF_NAME + '$'):
        try:
            _, iterations, expected = stored.split('$', 2)
            iterations = int(iterations)
            if not 10_000 <= iterations <= 1_000_000:
                return False, False
            digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'),
                                         bytes.fromhex(salt), iterations).hex()
            return hmac.compare_digest(digest, expected), False
        except (ValueError, TypeError):
            return False, False
    return hmac.compare_digest(hash_pw(password, salt), stored), True


_DUMMY_CREDENTIAL = None


def _verify_dummy(password):
    """Spend comparable KDF time for unknown accounts (timing-oracle mitigation)."""
    global _DUMMY_CREDENTIAL
    record = _DUMMY_CREDENTIAL
    if record is None:
        record = password_record('bangbang-dummy-password')
        _DUMMY_CREDENTIAL = record
    verify_password(password, record[0], record[1])


def _throttle_key(username):
    return str(username or '').strip()


def _throttle_blocked(username, now=None):
    now = time.monotonic() if now is None else now
    key = _throttle_key(username)
    with _THROTTLE_LOCK:
        recent = [when for when in _THROTTLE_FAILURES.get(key, ())
                  if now - when < LOGIN_WINDOW_SECONDS]
        if recent:
            _THROTTLE_FAILURES[key] = recent
        else:
            _THROTTLE_FAILURES.pop(key, None)
        return len(recent) >= LOGIN_MAX_FAILURES


def _prune_failures_locked(now):
    """Drop expired windows so arbitrary usernames cannot grow the table forever."""
    for key, times in list(_THROTTLE_FAILURES.items()):
        recent = [when for when in times if now - when < LOGIN_WINDOW_SECONDS]
        if recent:
            _THROTTLE_FAILURES[key] = recent
        else:
            del _THROTTLE_FAILURES[key]


def _record_failure(username):
    key = _throttle_key(username)
    now = time.monotonic()
    with _THROTTLE_LOCK:
        recent = [when for when in _THROTTLE_FAILURES.get(key, ())
                  if now - when < LOGIN_WINDOW_SECONDS]
        recent.append(now)
        # Keep only the window plus one batch; bounded memory for arbitrary names.
        recent = recent[-(LOGIN_MAX_FAILURES * 2):]
        if key in _THROTTLE_FAILURES or len(_THROTTLE_FAILURES) < LOGIN_MAX_TRACKED_USERS:
            _THROTTLE_FAILURES[key] = recent
            return
        # At the cap only expired windows are reclaimed; a live victim record is
        # never evicted (a spray may fail to track new names, but cannot reset an
        # active lockout).
        _prune_failures_locked(now)
        if len(_THROTTLE_FAILURES) < LOGIN_MAX_TRACKED_USERS:
            _THROTTLE_FAILURES[key] = recent


def _clear_failures(username):
    with _THROTTLE_LOCK:
        _THROTTLE_FAILURES.pop(_throttle_key(username), None)


def reset_login_throttle(username=None):
    """Test/operator hook: clear failure history for one user or all users."""
    with _THROTTLE_LOCK:
        if username is None:
            _THROTTLE_FAILURES.clear()
        else:
            _THROTTLE_FAILURES.pop(_throttle_key(username), None)


class Store:
    def __init__(self, path=None):
        self.path = path

    def _mint(self, db, username):
        if not valid_user(db, username):
            return None, None
        token, cookie = secrets.token_hex(16), secrets.token_hex(16)
        db.execute('INSERT INTO sessions VALUES (?,?,?,?)', (token, username, cookie, time.time() + 300))
        return token, cookie

    def login(self, username, password, *, allow_create=False, allow_local_test=False):
        """Authenticate or (when allowed) provision, with upgrade and throttling.

        `allow_create` and `allow_local_test` are explicit authorization choices
        made by the caller (the HTTP edge only enables them for loopback peers).
        Provisioning is off unless a caller explicitly enables it.
        """
        username = str(username or '').strip()
        password = str(password or '')
        if len(username) > MAX_LOGIN_FIELD or len(password) > MAX_LOGIN_FIELD:
            return {'success': False, 'message': GENERIC_FAILURE}
        if _throttle_blocked(username):
            return {'success': False, 'message': THROTTLED_MESSAGE}
        # Explicit local test account (owner-requested QA path). It keeps its
        # stored password and session checks; other accounts keep the normal
        # registration/login length policy.
        local_test = allow_local_test and username == '1' and len(password) >= 1
        if not local_test and (not 3 <= len(username) <= 32 or len(password) < MIN_PASSWORD_LENGTH):
            return {'success': False, 'message': 'Tài khoản 3–32 ký tự, mật khẩu ≥ 6.'}
        with account_lock(username, self.path), connection(self.path, write=True) as db:
            # Re-check under the per-user lock: parallel requests can all pass
            # the fast path above, so verification and failure recording must
            # stay serialized for the 5-per-window bound to hold.
            if _throttle_blocked(username):
                return {'success': False, 'message': THROTTLED_MESSAGE}
            if blocked(db, username):
                return {'success': False, 'message': DELETED_MESSAGE}
            user = db.execute('SELECT salt,pw FROM users WHERE username=?', (username,)).fetchone()
            if user is None:
                if not allow_create:
                    _verify_dummy(password)
                    _record_failure(username)
                    return {'success': False, 'message': GENERIC_FAILURE}
                salt, stored = password_record(password)
                db.execute('INSERT INTO users VALUES (?,?,?,?)',
                           (username, salt, stored, int(time.time())))
            else:
                ok, needs_upgrade = verify_password(password, user['salt'], user['pw'])
                if not ok:
                    _record_failure(username)
                    return {'success': False, 'message': GENERIC_FAILURE}
                if needs_upgrade:
                    salt, stored = password_record(password)
                    db.execute('UPDATE users SET salt=?,pw=? WHERE username=?', (salt, stored, username))
            token, cookie = self._mint(db, username)
        _clear_failures(username)
        return dict(success=True, username=username, loginToken=token, cookie=cookie)

    def _session(self, field, value, lifetime, expected_username=None):
        if not value:
            return None
        # Resolve the username first, then re-read under the same account lock
        # as resets/deletion.  Never revive a session revoked between the reads.
        with connection(self.path) as db:
            candidate = db.execute(f'SELECT username FROM sessions WHERE {field}=? LIMIT 1', (value,)).fetchone()
        if candidate is None or expected_username is not None and candidate['username'] != expected_username:
            return None
        with account_lock(candidate['username'], self.path), connection(self.path, write=True) as db:
            row = db.execute(f'SELECT * FROM sessions WHERE {field}=? AND exp>=? LIMIT 1',
                             (value, time.time())).fetchone()
            if row is None or not valid_user(db, row['username']):
                return None
            exp = time.time() + lifetime
            db.execute('UPDATE sessions SET exp=? WHERE token=?', (exp, row['token']))
            return dict(username=row['username'], cookie=row['cookie'], exp=exp)

    def session_from_token(self, token, expected_username=None):
        return self._session('token', token, 300, expected_username)

    def session_from_cookie(self, cookie):
        return self._session('cookie', cookie, 3600)

    def mint_flash_token(self, username):
        with account_lock(username, self.path), connection(self.path, write=True) as db:
            return self._mint(db, username)[0]

    def refresh_from_cookie(self, cookie):
        """Revalidate the source cookie and mint AUTH atomically with resets.

        A prior session_from_cookie result is not an authorization to mint:
        an administrator may have reset the password since that lookup.
        """
        if not cookie:
            return None
        with connection(self.path) as db:
            candidate = db.execute('SELECT username FROM sessions WHERE cookie=? LIMIT 1', (cookie,)).fetchone()
        if candidate is None:
            return None
        with account_lock(candidate['username'], self.path), connection(self.path, write=True) as db:
            row = db.execute('SELECT username,token FROM sessions WHERE cookie=? AND exp>=? LIMIT 1',
                             (cookie, time.time())).fetchone()
            if row is None or not valid_user(db, row['username']):
                return None
            db.execute('UPDATE sessions SET exp=? WHERE token=?', (time.time() + 3600, row['token']))
            token = self._mint(db, row['username'])[0]
            return dict(success=True, username=row['username'], loginToken=token) if token else None

    def logout_cookie(self, cookie):
        if cookie:
            with connection(self.path, write=True) as db:
                db.execute('DELETE FROM sessions WHERE cookie=?', (cookie,))
