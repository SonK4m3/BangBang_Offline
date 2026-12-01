# Asset delivery / caching plan — Phase 3E increment

**Status:** IMPLEMENTED, verified with the local source server (2026-12-01);
Docker rebuild deferred because the host `C:` volume was full and Docker
Desktop's daemon could not start. Report: `docs/ASSET_CACHING_REPORT.md`.
**Scope:** make the browser and HTTP layer cache what is immutable, and
revalidate (304) what changes rarely, without changing game behavior.
**Out of scope:** asset batching, gzip/precompressed delivery, CDN, service
worker, gameplay/protocol changes. Those remain follow-ups.

## 1. Problem and measurement

`www/html5` ships ~22k files (browser asset packs), and the client fetches ~35
catalog/config JSON files that total **~108.8 MB** on every page load. Measured
with a headless browser on the local Docker deployment (fresh profile, one cold
load then one reload), 2026-12-01:

| Load | Requests | Transfer | Cached requests | Catalog requests | Catalog transfer | HTTP protocol |
| --- | --- | --- | --- | --- | --- | --- |
| cold | 309 | 147.6 MB | 0 | 35 | 108.8 MB | HTTP/1.0 (309) |
| reload | 310 | 109.1 MB | 63 (0 bytes) | 35 | 108.8 MB | HTTP/1.0 (308) |

Root causes:
1. Client fetches catalog/config JSON with `fetch(..., {cache: 'no-store'})`
   (31 sites), so every load re-downloads all catalogs regardless of HTTP cache.
2. Static server is `SimpleHTTPRequestHandler` default **HTTP/1.0**: no
   keep-alive, one TCP connection per asset.
3. Server sends no `Cache-Control` for static files; hashed asset packs are
   cached only because the client pins `force-cache` + `?v=<sha256>` URLs.

## 2. Approach (one change at a time, then re-measure)

1. **Server policy** — new `server/static_cache.py`:
   - `/html5/assets*` (content-addressed packs): `Cache-Control: public,
     max-age=31536000, immutable`.
   - catalogs / entry JS/CSS/HTML / `/rez`: `Cache-Control: no-cache` so the
     browser revalidates with `If-Modified-Since` and gets **304** (no body)
     when unchanged.
   - API/health/WebSocket/admin: untouched (they set their own headers).
2. **HTTP/1.1 keep-alive** on the static `Handler` (was HTTP/1.0), keeping the
   WebSocket upgrade's own protocol handling.
3. **Client** — replace `cache: 'no-store'` with `cache: 'no-cache'` for static
   fetches only (26 files, 30 sites). Network calls
   (`www/html5/net.js`, `www/html5/m8_connection.js`) keep `no-store`.

No gameplay, protocol, save or schema change.

## 3. Verification

- Unit: new `tests/python/test_static_cache.py` (policy + Handler HTTP/1.1);
  full suite must pass.
- `npm run build:web` static gate.
- Headless browser re-measure with the same method (cold then reload) against
  the rebuilt Docker image; expect catalog transfer ≈ 0 on reload and 304s
  instead of 200 bodies, immutable assets still 0-byte cached reloads.
- `curl -I` checks: `HTTP/1.1`, correct `Cache-Control`, and a conditional GET
  returning 304.
- Rollback: revert the three changes; cache headers are additive and the client
  mode change is a one-line revert per fetch. No data migration.

## 4. Risks

- Keep-alive ties a Python thread per open connection; local deployment has few
  clients and browsers close idle sockets. If it becomes a problem, set a
  socket timeout or revert protocol_version only.
- `no-cache` revalidation depends on correct `Last-Modified` from the static
  handler (verified in the browser measurement).
- The client change touches 26 modules; only the fetch cache mode changed, and
  the page-load measurement plus `build:web` exercise the import paths.
- Catalog first-load bytes (~108 MB) remain; gzip/precompressed delivery is the
  next follow-up, measured separately.
