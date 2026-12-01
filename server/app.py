"""Bang Bang Private — HTTP + login + static + start policy/socket threads."""
from __future__ import annotations

import argparse
import os
import json
import ipaddress
import logging
import shutil
import signal
import sys
import threading
import time
from email.utils import parsedate_to_datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
WWW = ROOT / "www"
DATA = ROOT / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))


from auth_store import Store
from storage_import import initialize
from storage import connection, SCHEMA_VERSION
from server_logging import configure, get_logger, LEVELS
import preview_config as preview
import static_cache
import compressed_assets

log = get_logger('http')

DEFAULT_BIND = '127.0.0.1'
LOOPBACK_BINDS = frozenset(('127.0.0.1', 'localhost', '::1'))
ASSET_MIRROR = 'https://netzone.id.vn'
ASSET_MAX_BYTES = 32 * 1024 * 1024
MAX_JSON_BODY = 64 * 1024


def validate_bind(bind, allow_non_loopback=False):
    """Return a bind address; refuse broader binds without explicit opt-in."""
    value = str(bind or '').strip()
    if not value:
        raise ValueError('--bind requires an address')
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        address = None
    if address is None:
        # Only the localhost name is trusted; any other hostname may resolve
        # off-host, so it needs the same explicit opt-in as a public address.
        if value.lower() == 'localhost':
            return value
        if allow_non_loopback:
            return value
        raise ValueError('Use --allow-non-loopback to bind beyond loopback')
    if address.version == 6:
        # The HTTP/Sixcube/policy listeners are AF_INET-only; reject IPv6 early
        # instead of accepting a bind string the servers cannot use.
        raise ValueError('IPv6 binds are not supported by this server')
    if address.is_loopback:
        return value
    if allow_non_loopback:
        return value
    raise ValueError('Use --allow-non-loopback to bind beyond loopback')


def bounded_body_length(value):
    """Parse Content-Length; None means invalid or above the JSON body bound."""
    text = str(value or '').strip()
    if not text:
        return 0
    try:
        length = int(text)
    except ValueError:
        return None
    return length if 0 <= length <= MAX_JSON_BODY else None


def safe_asset_path(request_path):
    """Resolve a request path under WWW, or None when it escapes the tree."""
    raw = str(request_path or '')
    if not raw.startswith('/') or '\x00' in raw or '\\' in raw:
        return None
    try:
        decoded = unquote(raw)
        # Percent-encoded separators/NUL must be rejected after decoding too;
        # checking only the raw request path would let %00 and %5c through.
        if '\x00' in decoded or '\\' in decoded:
            return None
        candidate = (WWW / decoded.lstrip('/')).resolve()
        candidate.relative_to(WWW.resolve())
    except (OSError, ValueError):
        return None
    return candidate


def asset_ssl_context():
    """TLS context for the optional asset mirror; verification stays enabled."""
    import ssl
    return ssl.create_default_context()


def asset_mirror_url(request_path):
    path = str(request_path or '')
    if not path.startswith('/'):
        path = '/' + path
    return ASSET_MIRROR + quote(path, safe="/%:@!$&'()*+,;=-._~")


def allowed_mirror_response_url(url):
    """Only the configured HTTPS mirror host may supply asset bytes."""
    try:
        final = urlparse(str(url or ''))
        expected = urlparse(ASSET_MIRROR)
    except (TypeError, ValueError):
        return False
    return final.scheme == 'https' and final.hostname == expected.hostname


def read_mirror_asset(response):
    """Read a mirror response within ASSET_MAX_BYTES; None when over the cap."""
    declared = response.headers.get('Content-Length')
    try:
        declared_bytes = int(declared) if declared else None
    except (TypeError, ValueError):
        declared_bytes = None
    if declared_bytes is not None and declared_bytes > ASSET_MAX_BYTES:
        return None
    data = response.read(ASSET_MAX_BYTES + 1)
    return data if len(data) <= ASSET_MAX_BYTES else None


def is_loopback_peer(value):
    """True for loopback peers; used for explicit local provisioning policy."""
    text = str(value or '').strip()
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return text.lower() == 'localhost'
    if address.is_loopback:
        return True
    mapped = getattr(address, 'ipv4_mapped', None)
    return bool(mapped and mapped.is_loopback)


def loopback_origin_allowed(origin):
    """True for browser origins served from this machine (CSRF guard)."""
    try:
        parsed = urlparse(str(origin or ''))
    except (TypeError, ValueError):
        return False
    if parsed.scheme not in ('http', 'https'):
        return False
    return is_loopback_peer(parsed.hostname or '')


STORE = Store()


class Handler(SimpleHTTPRequestHandler):
    # Keep-alive removes one TCP connection per asset on first load and lets the
    # browser revalidate catalog/entry files cheaply instead of reconnecting.
    protocol_version = 'HTTP/1.1'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WWW), **kwargs)

    def send_response(self, code, message=None) -> None:
        self._status_code = code
        super().send_response(code, message)

    def end_headers(self) -> None:
        path = urlparse(getattr(self, 'path', '')).path
        import admin_buff
        if admin_buff.page_path(path):
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")
        else:
            policy = static_cache.cache_control_for_path(path)
            if policy and getattr(self, '_status_code', 200) == 200:
                self.send_header('Cache-Control', policy)
                candidate = safe_asset_path(path)
                if candidate is not None and compressed_assets.has_gzip_variant(candidate):
                    self.send_header('Vary', 'Accept-Encoding')
        super().end_headers()

    def do_HEAD(self) -> None:
        path = urlparse(self.path).path
        import admin_buff
        if path.startswith('/api/admin/'):
            return admin_buff.handle(self)
        if admin_buff.page_path(path):
            if not admin_buff.protect_page(self):
                return
        file_path = safe_asset_path(path)
        if (file_path is not None and file_path.exists()
                and compressed_assets.accepts_gzip(self.headers.get('Accept-Encoding'))
                and compressed_assets.has_gzip_variant(file_path)
                and self._serve_precompressed(file_path)):
            return
        super().do_HEAD()

    def log_message(self, fmt: str, *args) -> None:
        log.info('[http] ' + fmt, *args)

    def log_request(self, code='-', size='-') -> None:
        status = int(code) if str(code).isdigit() else 0
        level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
        if not log.isEnabledFor(level):
            return
        # Log status failures, including JSON responses that do not call send_error.
        # Avoid copying query tokens into persistent diagnostics.
        log.log(level, '[http] %s %s %s %s', self.command,
                urlparse(getattr(self, 'path', '')).path, code, size)

    def log_error(self, fmt: str, *args) -> None:
        # The status/path is recorded once by log_request().
        log.debug('[http] ' + fmt, *args)

    def _json(self, code: int, obj: dict, set_cookie: str | None = None, clear_cookie: bool = False) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        secure = '; Secure' if preview.cookie_secure(self) else ''
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=UTF-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        if clear_cookie:
            self.send_header(
                "Set-Cookie",
                "bb_web_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax" + secure,
            )
        elif set_cookie:
            self.send_header(
                "Set-Cookie",
                f"bb_web_session={set_cookie}; Path=/; Max-Age=86400; HttpOnly; SameSite=Lax" + secure,
            )
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        raw_length = self.headers.get("Content-Length")
        n = bounded_body_length(raw_length)
        if n is None:
            # Do not buffer unbounded or malformed JSON bodies.
            log.warning('[http] rejected JSON body length %r', raw_length)
            self.close_connection = True
            return {}
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return {}

    def _drain_body(self) -> None:
        """Consume a small request body so HTTP/1.1 keep-alive cannot desync.

        Routes that ignore the payload (``/capi``, session refresh, unknown
        POSTs) still need to read it before replying; otherwise the unread JSON
        bytes prefix the next request on the same keep-alive connection.
        """
        if self.headers.get('Transfer-Encoding'):
            self.close_connection = True
            return
        raw_length = self.headers.get("Content-Length")
        n = bounded_body_length(raw_length)
        if n is None:
            self.close_connection = True
            return
        if not n:
            return
        try:
            self.rfile.read(n)
        except OSError:
            self.close_connection = True

    def _serve_precompressed(self, original: Path) -> bool:
        """Serve the precompressed gzip sibling when the client accepts gzip."""
        compressed = compressed_assets.gzip_path_for(original)
        try:
            stat = compressed.stat()
            handle = compressed.open('rb')
        except OSError:
            return False
        last_modified = self.date_time_string(stat.st_mtime)
        ims = self.headers.get('If-Modified-Since')
        try:
            if ims:
                since = parsedate_to_datetime(ims).timestamp()
                if int(stat.st_mtime) <= int(since):
                    handle.close()
                    self.send_response(304)
                    self.send_header('Cache-Control', 'no-cache')
                    self.send_header('Vary', 'Accept-Encoding')
                    self.end_headers()
                    return True
        except (TypeError, ValueError, OverflowError):
            pass
        try:
            self.send_response(200)
            self.send_header('Content-Type', self.guess_type(str(original)))
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Content-Length', str(stat.st_size))
            self.send_header('Last-Modified', last_modified)
            # end_headers() adds Vary for successful static responses that have a
            # gzip sibling; a 304 is handled manually below.
            self.end_headers()
            if self.command != 'HEAD':
                shutil.copyfileobj(handle, self.wfile)
        except OSError:
            self.close_connection = True
        finally:
            handle.close()
        return True

    def _cookie(self) -> str | None:
        raw = self.headers.get("Cookie") or ""
        for part in raw.split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                if k == "bb_web_session":
                    return v
        return None

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        import admin_buff
        if path.startswith('/api/admin/'):
            return admin_buff.handle(self)
        if admin_buff.page_path(path):
            if not admin_buff.protect_page(self):
                return
        if path == "/html5/ws":
            from html5_bridge import handle_websocket
            session = STORE.session_from_cookie(self._cookie())
            return handle_websocket(self, session=session, store=STORE)
        if path == "/health":
            from cpp_backend import status as acceleration_status
            with connection() as db:
                db.execute('SELECT 1 FROM worlds LIMIT 1').fetchone()
            return self._json(200, {"ok": True, "service": "bangbang-private",
                                    "storage": "sqlite", "schema": SCHEMA_VERSION, "instance": os.environ.get("BB_LAUNCH_ID", ""),
                                    "combat_acceleration": acceleration_status()})
        from guild_protocol import HTTP_ROUTES
        from character_info import HTTP_ROUTES as CHARACTER_ROUTES
        if path.startswith("/capi") or path == "/goodsshopquery.php" or path.lstrip('/').lower() in HTTP_ROUTES | CHARACTER_ROUTES:
            from capi import handle

            hit = handle(self.path)
            if hit is None:
                self.send_error(404)
                return
            body, ctype = hit
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in ("/", "/index.html"):
            self.path = "/index.html"
            return super().do_GET()

        file_path = safe_asset_path(path)
        if file_path is None:
            # Refuse paths that resolve outside www/ instead of touching the disk.
            return self.send_error(404)
        if (file_path.exists()
                and compressed_assets.accepts_gzip(self.headers.get('Accept-Encoding'))
                and compressed_assets.has_gzip_variant(file_path)
                and self._serve_precompressed(file_path)):
            return
        if not file_path.exists():
            # Dynamically fetch & cache a missing asset from the netzone mirror.
            # This is disabled in development, confined to www/, uses a verified
            # TLS context and never caches more than ASSET_MAX_BYTES.
            if os.environ.get("BB_LOCAL_ASSETS_ONLY") != "1" and (
                path.startswith("/rez/") or path.endswith((".swf", ".png", ".jpg", ".dat", ".cub", ".xml"))
            ):
                try:
                    import urllib.request
                    request = urllib.request.Request(
                        asset_mirror_url(path),
                        headers={"User-Agent": "Mozilla/5.0 BB-private-mirror"})
                    with urllib.request.urlopen(request, context=asset_ssl_context(), timeout=5) as response:
                        if not allowed_mirror_response_url(response.geturl()):
                            log.warning(f"[http] Mirror redirect rejected for {path}")
                        elif response.status == 200:
                            data = read_mirror_asset(response)
                            if data is None:
                                log.warning(f"[http] Mirror asset exceeds cap for {path}; skipped")
                            else:
                                file_path.parent.mkdir(parents=True, exist_ok=True)
                                file_path.write_bytes(data)
                                log.info(f"[http] Proxy-cached {path} ({len(data)} bytes) from netzone")
                                self.send_response(200)
                                ctype = self.guess_type(str(file_path))
                                self.send_header("Content-Type", ctype)
                                self.send_header("Content-Length", str(len(data)))
                                self.end_headers()
                                self.wfile.write(data)
                                return
                except Exception as exc:
                    log.debug("[http] Mirror asset unavailable for %s: %s", path, exc)

            if path.endswith(".xml"):
                log.warning(f"[http] Missing XML fallback for {path}")
                empty_xml = b'<?xml version="1.0" encoding="utf-8"?><config><localDatas></localDatas></config>'
                self.send_response(200)
                self.send_header("Content-Type", "application/xml; charset=utf-8")
                self.send_header("Content-Length", str(len(empty_xml)))
                self.end_headers()
                self.wfile.write(empty_xml)
                return

        return super().do_GET()

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path.startswith('/api/admin/'):
            import admin_buff
            return admin_buff.handle(self)
        if path in ('/api/bots/get','/api/bots/save'):
            session = STORE.session_from_cookie(self._cookie())
            if not session:
                return self._json(401,dict(success=False,message='Đăng nhập lại để thiết lập trận.'))
            from bot_setup import load_setup, save_setup, AI_TANKS
            try:
                import characters
                from storage import for_profile
                with for_profile(characters.for_username(session['username'])):
                    if path.endswith('/save'):
                        setup = save_setup(self._read_json())
                    else:
                        self._drain_body()
                        setup = load_setup()
                return self._json(200,dict(success=True,setup=setup,tanks=list(AI_TANKS.values())))
            except ValueError as exc:
                return self._json(400,dict(success=False,message=str(exc)))
        if path == "/api/login":
            origin = self.headers.get("Origin")
            if origin is not None and not (
                    loopback_origin_allowed(origin) or preview.origin_allowed(origin)):
                # A page from another site can reach loopback; provisioning and
                # the local test account must stay same-origin only. Preview
                # deployments may explicitly allow their own public origin.
                return self._json(403, dict(success=False, message='Nguồn yêu cầu không hợp lệ.'))
            if preview.enabled() and not preview.login_attempt_allowed(preview.client_ip(self)):
                return self._json(429, dict(success=False,
                                            message='Quá nhiều lần đăng nhập. Thử lại sau.'))
            payload = self._read_json()
            peer = self.client_address[0] if getattr(self, 'client_address', None) else ''
            # Preview deployments never provision or enable the local test account,
            # even if a proxy makes the socket peer look local.
            local_peer = is_loopback_peer(peer) and not preview.enabled()
            result = STORE.login(
                str(payload.get("username") or ""), str(payload.get("password") or ""),
                allow_create=local_peer, allow_local_test=local_peer)
            if result.get("success"):
                cookie = result.pop("cookie")
                return self._json(200, result, set_cookie=cookie)
            return self._json(200, result, clear_cookie=True)
        if path == "/api/session":
            self._drain_body()
            result = STORE.refresh_from_cookie(self._cookie())
            if result is None:
                return self._json(200, {"success": False}, clear_cookie=True)
            return self._json(200, result)
        if path == "/api/logout":
            self._drain_body()
            STORE.logout_cookie(self._cookie())
            return self._json(200, {"success": True}, clear_cookie=True)
        if path == "/capi":
            self._drain_body()
            return self._json(200, {"ok": True})
        self._drain_body()
        self.send_error(404)


class Server(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        log.exception('[http] Request failed from %s', client_address)


def start_side_servers(html5_local=False, native_port=49119, stop=None, cleanup_errors=None,
                       bind=DEFAULT_BIND):
    from policy import start_policy_servers
    from sixcube_server import start_sixcube

    if html5_local:
        import sixcube_server, html5_bridge
        sixcube_server.LISTEN_PORT = native_port
        html5_bridge.TCP_DESTINATION = ("127.0.0.1", native_port)
        log.info("[native] effective bind 127.0.0.1:%s", native_port)
        return start_sixcube(bind="127.0.0.1", stop=stop, cleanup_errors=cleanup_errors)
    else:
        log.info("[policy] effective bind %s", bind)
        log.info("[native] effective bind %s", bind)
        start_policy_servers(bind)
        start_sixcube(bind=bind)


def start_https(bind: str, port: int) -> None:
    import ssl

    cert = DATA / "certs" / "cert.pem"
    key = DATA / "certs" / "key.pem"
    if not cert.exists() or not key.exists():
        log.warning("[https] missing certs, skip")
        return
    httpd = Server((bind, port), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(cert), str(key))
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    log.info(f"[https] https://{bind}:{port}/")
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def start_inspector(path: Path, stop: threading.Event):
    """Write bounded worker-owned snapshots for an explicitly local run."""
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    def publish():
        from multiplayer_battle import service
        while not stop.is_set():
            try:
                snapshot = service.inspector_snapshot()
                temporary = path.with_name(path.name + '.tmp')
                temporary.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
                temporary.replace(path)
            except Exception as exc:
                log.debug('[inspector] snapshot unavailable: %s', exc)
            stop.wait(.25)
    thread = threading.Thread(target=publish, name='runtime-inspector', daemon=True)
    thread.start()
    return thread


def start_protocol_trace(path: Path, stop: threading.Event):
    """Drain server-worker trace metadata outside the simulation thread."""
    from multiplayer_battle import configure_protocol_trace
    configure_protocol_trace(True)
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    def publish():
        from multiplayer_battle import drain_protocol_trace
        while True:
            events = drain_protocol_trace()
            if events:
                with path.open('a', encoding='utf-8') as handle:
                    for event in events:
                        handle.write(json.dumps(event, ensure_ascii=False, separators=(',', ':')) + '\n')
            if stop.is_set() and not events:
                break
            stop.wait(.25)
    thread = threading.Thread(target=publish, name='protocol-trace-writer', daemon=True)
    thread.start()
    return thread


def main(stop=None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html5-local", action="store_true", help="HTML5 loopback only; no Flash policy or HTTPS services")
    parser.add_argument("--native-port", type=int, default=49119)
    parser.add_argument("--port", type=int, default=18083)
    parser.add_argument("--https-port", type=int, default=18443)
    parser.add_argument("--bind", default=DEFAULT_BIND,
                        help="HTTP bind address; loopback by default")
    parser.add_argument("--allow-non-loopback", action="store_true",
                        help="Explicitly permit binding beyond loopback (unsupported deployment mode)")
    parser.add_argument('--enable-admin-buff', action='store_true',
                        help='Explicitly enable loopback-only gift-mail admin; never grants on startup')
    parser.add_argument('--admin-key-file', type=Path,
                        help='Private key file outside www; contents are never printed or logged')
    parser.add_argument("--log-level", choices=LEVELS, default="WARNING", type=str.upper,
                        help="WARNING by default; DEBUG also records raw TCP packets")
    parser.add_argument('--inspector-file', type=Path,
                        help='Development-only server snapshot path. Requires a stop event.')
    parser.add_argument('--protocol-trace-file', type=Path,
                        help='Development-only protocol trace path. Requires a stop event.')
    args = parser.parse_args()
    if stop is None and os.environ.get('BB_GRACEFUL_STOP', '').strip().lower() in (
            '1', 'true', 'yes', 'on'):
        # Container hosts stop the process with SIGTERM; convert it into the same
        # bounded drain path used by owned development runs.
        stop = threading.Event()

        def _request_stop(signum, _frame):
            log.warning('[http] stop signal received: %s', signum)
            stop.set()

        signal.signal(signal.SIGTERM, _request_stop)
        signal.signal(signal.SIGINT, _request_stop)
    try:
        args.bind = validate_bind(args.bind, args.allow_non_loopback)
    except ValueError as exc:
        parser.error(str(exc))
    if args.inspector_file or args.protocol_trace_file:
        if stop is None or args.bind != '127.0.0.1' or not args.html5_local:
            parser.error('Inspection requires an owned loopback development server.')

    if args.admin_key_file and not args.enable_admin_buff:
        parser.error('--admin-key-file requires --enable-admin-buff')
    configure(args.log_level)
    from cpp_backend import initialize as initialize_acceleration
    initialize_acceleration()
    DATA.mkdir(parents=True, exist_ok=True)
    WWW.mkdir(parents=True, exist_ok=True)
    initialize()
    import characters
    characters.initialize()
    import guilds
    guilds.initialize()
    import offline_mail
    offline_mail.initialize()
    import world_boss_store
    world_boss_store.initialize()
    if args.enable_admin_buff:
        import admin_buff
        key_path = admin_buff.enable(args.admin_key_file)
        print('[admin] Local gift-mail admin: http://127.0.0.1:' + str(args.port) + '/admin/buff/')
        print('[admin] Operator key file (open locally, never share): ' + str(key_path))
    cleanup_errors = [] if stop is not None else None
    native = start_side_servers(args.html5_local, args.native_port, stop, cleanup_errors,
                                bind=args.bind)
    inspector = None
    if args.inspector_file is not None:
        if stop is None:
            parser.error('--inspector-file requires a development stop event')
        inspector = start_inspector(args.inspector_file, stop)
    protocol_trace = None
    if args.protocol_trace_file is not None:
        if stop is None:
            parser.error('--protocol-trace-file requires a development stop event')
        protocol_trace = start_protocol_trace(args.protocol_trace_file, stop)
    if not args.html5_local:
        start_https(args.bind, args.https_port)

    class DevelopmentServer(Server):
        # Chromium loads many standalone ES modules at the same time.
        request_queue_size = 64

    server_type = DevelopmentServer if stop is not None else Server
    server_type.allow_reuse_address = True
    for attempt in range(5):
        try:
            httpd = server_type((args.bind, args.port), Handler)
            httpd.dev_protocol_trace = protocol_trace is not None
            break
        except OSError as e:
            log.warning(f"[http] bind attempt {attempt+1} failed: {e}, retrying...")
            time.sleep(1)
    else:
        log.error(f"[http] ERROR: Could not bind port {args.port}!")
        return

    if not args.allow_non_loopback and not is_loopback_peer(httpd.server_address[0]):
        httpd.server_close()
        parser.error('resolved bind address is not loopback: %s' % (httpd.server_address[0],))
    # Report the effective bind at the default log level; the requested string is
    # not the same as the address the socket actually bound.
    log.warning("[http] effective bind %s:%s  www=%s",
                httpd.server_address[0], httpd.server_address[1], WWW)
    if not is_loopback_peer(httpd.server_address[0]):
        log.warning("[http] non-loopback bind in effect (unsupported deployment mode)")
    try:
        if stop is None:
            httpd.serve_forever()
        else:
            httpd.timeout = .25
            while not stop.is_set():
                httpd.handle_request()
    except KeyboardInterrupt:
        log.info("[http] stop")
    finally:
        if inspector is not None:
            inspector.join(2)
        if protocol_trace is not None:
            protocol_trace.join(2)
        httpd.server_close()
        if stop is not None and native is not None:
            stop.set()
            native.join(25)
            if native.is_alive():
                raise RuntimeError("Native connections did not drain")
            from multiplayer_battle import service
            service.close(require_clean=True)
            if cleanup_errors:
                raise RuntimeError("Native cleanup failed: " + ", ".join(sorted(set(cleanup_errors))))


if __name__ == "__main__":
    main()
