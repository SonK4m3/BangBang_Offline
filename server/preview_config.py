"""Preview-deployment configuration (opt-in, environment driven).

Local development keeps the Phase 3B.1 loopback defaults: every helper here is
inert unless the corresponding ``BB_*`` environment variable is set by the
deployment wrapper (see ``deploy/entrypoint.sh``). The helpers are intentionally
small and pure so they can be unit tested without starting a server.
"""
from __future__ import annotations

import ipaddress
import os
import threading
import time
from urllib.parse import urlsplit

_TRUTHY = frozenset(('1', 'true', 'yes', 'on'))

_LOGIN_LOCK = threading.Lock()
_LOGIN_ATTEMPTS: dict[str, list[float]] = {}
_LOGIN_MAX_KEYS = 4096

# Full origins configured by the deployment, e.g.
# BB_ALLOWED_ORIGINS=https://bangbang-preview.up.railway.app
_ALLOWED_ORIGINS_ENV = 'BB_ALLOWED_ORIGINS'


def enabled() -> bool:
    """True only for an explicitly configured preview deployment."""
    return os.environ.get('BB_PREVIEW_MODE', '').strip().lower() in _TRUTHY


def _flag(name: str) -> bool:
    return os.environ.get(name, '').strip().lower() in _TRUTHY


def trusted_proxy() -> bool:
    """Trust X-Forwarded-* headers only when the deployment asks for it."""
    return _flag('BB_TRUST_PROXY')


def _normalized_origin(value: str) -> str | None:
    try:
        parsed = urlsplit(str(value or '').strip().rstrip('/'))
    except (TypeError, ValueError):
        return None
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        return None
    if parsed.path or parsed.query or parsed.fragment or parsed.username:
        return None
    return f'{parsed.scheme}://{parsed.netloc.lower()}'


def allowed_origins() -> tuple[str, ...]:
    """Configured browser origins, normalized; invalid entries are ignored."""
    result = []
    for item in os.environ.get(_ALLOWED_ORIGINS_ENV, '').split(','):
        normalized = _normalized_origin(item)
        if normalized and normalized not in result:
            result.append(normalized)
    return tuple(result)


def origin_allowed(origin: str | None) -> bool:
    """True when a browser origin is explicitly configured for this deployment."""
    normalized = _normalized_origin(origin or '')
    return normalized is not None and normalized in allowed_origins()


def request_scheme(handler) -> str:
    """Effective request scheme, honouring a trusted TLS-terminating proxy."""
    if trusted_proxy():
        forwarded = (handler.headers.get('X-Forwarded-Proto') or '').strip().lower()
        if forwarded in ('http', 'https'):
            return forwarded
    import ssl
    connection = getattr(handler, 'connection', None)
    return 'https' if isinstance(connection, ssl.SSLSocket) else 'http'


def cookie_secure(handler) -> bool:
    """Whether session cookies must carry the Secure attribute for this request."""
    return request_scheme(handler) == 'https'


def client_ip(handler) -> str:
    """Rate-limit key: client IP when a trusted proxy supplies it, else peer IP.

    This helper is for rate limiting only. Loopback authorization must always use
    the real socket peer address so a proxy header can never grant provisioning.
    """
    if trusted_proxy():
        forwarded = (handler.headers.get('X-Forwarded-For') or '').split(',')[0].strip()
        if forwarded:
            try:
                ipaddress.ip_address(forwarded)
            except ValueError:
                pass
            else:
                return forwarded
    address = getattr(handler, 'client_address', None)
    return address[0] if address else ''


def _env_int(name: str, default: int) -> int:
    try:
        value = int(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return default
    return max(0, value)


def login_attempt_allowed(key: str, now: float | None = None) -> bool:
    """Bounded fixed-window login attempt limiter (off unless configured)."""
    limit = _env_int('BB_LOGIN_RATE_MAX', 0)
    if limit <= 0:
        return True
    window = _env_int('BB_LOGIN_RATE_WINDOW', 60) or 60
    now = time.monotonic() if now is None else now
    key = str(key or '')
    with _LOGIN_LOCK:
        recent = [when for when in _LOGIN_ATTEMPTS.get(key, ())
                  if now - when < window]
        if len(recent) >= limit:
            _LOGIN_ATTEMPTS[key] = recent[-(limit * 2):]
            return False
        recent.append(now)
        if key in _LOGIN_ATTEMPTS or len(_LOGIN_ATTEMPTS) < _LOGIN_MAX_KEYS:
            _LOGIN_ATTEMPTS[key] = recent[-(limit * 2):]
    return True


def reset_login_rate_limits() -> None:
    """Test/operator hook: clear the limiter state."""
    with _LOGIN_LOCK:
        _LOGIN_ATTEMPTS.clear()
