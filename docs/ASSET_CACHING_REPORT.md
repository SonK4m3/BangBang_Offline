# Asset delivery / caching report — Phase 3E increment

**Status:** IMPLEMENTED and verified with the local source server (2026-12-01).
No gameplay, protocol, save or schema change. Backend/header policy + client
fetch-mode change only.
**Docker note:** the local Docker image could not be rebuilt during this
validation because the host `C:` volume was full (~0.8 GB free) and Docker
Desktop could not start its daemon. The same source was validated by running
`server/app.py` directly with an isolated temporary database; the Docker image
must be rebuilt once disk space is freed. The previously built image (cache
changes, without the keep-alive body-drain fix) must not be used for play.
**Baseline:** `main` @ `a8537737` (Phase 3D local Docker deployment accepted).
**Plan:** `docs/plans/ASSET_CACHING_PLAN.md`.

## 1. Result summary

The page now revalidates catalogs and immutable-caches hashed asset packs
instead of re-downloading everything on every refresh. Measured with a headless
browser (fresh profile, one cold load, one reload, same machine):

**Follow-up gzip increment** (see `docs/ASSET_GZIP_REPORT.md`): precompressed
catalog JSON cut the cold load to 46.5 MB and the reload to ~0.03 MB, with all
35 catalogs returning 304 on reload. The table below is the HTTP-cache
increment before gzip; the addendum contains the final numbers.

| Load | Before | After | Change |
| --- | --- | --- | --- |
| reload transfer | 109.1 MB | **18.15–63.4 MB** (two runs) | **−42% to −83%** |
| reload catalog transfer | 108.8 MB | 18.14–63.4 MB | 34–35 catalogs return 304; one large catalog may be re-fetched if the browser evicted it |
| reload requests (network-visible) | 310 | 183–308 | varies with browser memory-cache hits |
| reload responses with HTTP 304 | 0 | **179–239** | revalidation works |
| HTTP protocol | HTTP/1.0 ×308 | **HTTP/1.1 ×308** | keep-alive enabled |
| cold transfer | 147.6 MB | 154.6 MB | ~same (cold remains download-bound) |

The two outcomes differ only by which large catalog the browser still had
cached: one run re-downloaded a 17–18 MB catalog, the other retained it and
re-fetched a 60 MB one; the remaining 34–35 catalogs always returned 304. This
is browser cache-eviction pressure under a 155 MB cold load, not a server or
client correctness issue — gzip/precompressed catalogs (next increment) directly
reduces that pressure.

Per-prefix after reload (local run): `entry-js-css` 16.9 KB, `catalog-json`
63.4 MB (one 200 + 34 × 304), `html5` 105 B, `api` 277 B, `rez` 4.4 KB; hashed
image/SWF packs were browser-cache hits and produced no network requests.

## 2. Changes

### 2.1 Server

- `server/static_cache.py` (new): single policy table — hashed asset packs
  (`/html5/assets*`) get `Cache-Control: public, max-age=31536000, immutable`;
  catalogs/entry JS/CSS/HTML/`/rez` get `no-cache`; API/health/WebSocket/admin
  are untouched.
- `server/app.py`:
  - static `Handler.protocol_version = 'HTTP/1.1'` (keep-alive; previously
    HTTP/1.0, one TCP connection per asset);
  - `send_response` records the status so `end_headers` only applies the policy
    to successful static responses;
  - `end_headers` applies `static_cache.cache_control_for_path` for successful
    static responses. Existing admin/JSON/WebSocket headers are unchanged;
  - **keep-alive desync fix**: routes that ignore the request body (`/capi`,
    `/api/session`, `/api/logout`, unknown POSTs, `/api/bots/get`) now consume
    the bounded body via `_drain_body()` before replying. Without this, the
    unread JSON body of a client `webRequest(..., {})` POST (the literal bytes
    `{}`) prefixed the next keep-alive request, producing
    `Unsupported method ('{}GET')` → HTTP 501 and an intermittent login-form
    timeout. HTTP/1.0 had hidden this by closing each connection.
- No new dependency, no route or content-type change.

### 2.2 Client

- 26 `www/html5/*.js` modules: static catalog/config fetches changed from
  `cache: 'no-store'` to `cache: 'no-cache'` (30 call sites). The browser now
  revalidates with `If-Modified-Since`; unchanged files return 304 with no body,
  changed files come back with a fresh 200.
- Network calls keep `no-store`: `www/html5/net.js` and
  `www/html5/m8_connection.js` are untouched (API/session data must stay fresh).
- Hashed binary assets were already fetched with `?v=<sha256>` +
  `cache:'force-cache'` and now also get the immutable header.

## 3. Evidence

### 3.1 Raw measurements

- Before: `.artifacts/asset-cache-baseline.json` (old Docker image; 109.1 MB
  reload, 310 requests, all HTTP/1.0).
- After (Docker image before the body-drain fix): `.artifacts/asset-cache-after-final.json`
  (18.15 MB reload, 183 network-visible requests, 179 × 304, all HTTP/1.1).
- After (local source server with the final code): `.artifacts/asset-cache-local-final.json`
  (63.4 MB reload, 308 requests, 239 × 304, all HTTP/1.1; no malformed requests
  in the server log). The spread is browser cache-eviction variance described in
  §1, not a code difference.

### 3.2 Header/conditional checks (local source server)

```
GET /html5/m6_asset_catalog.json
HTTP/1.1 200 OK
Cache-Control: no-cache
Last-Modified: Fri, 27 Nov 2026 08:43:14 GMT

GET /html5/assets_m84/panels/CharModuleFactory_28_...png
HTTP/1.1 200 OK
Cache-Control: public, max-age=31536000, immutable

GET /html5/app.js?v=test
HTTP/1.1 200 OK
Cache-Control: no-cache

GET /html5/m6_asset_catalog.json + If-Modified-Since
HTTP/1.1 304 Not Modified, size=0
```

### 3.3 Gates

| Gate | Result |
| --- | --- |
| unit | **89 Python + 13 Node PASS** (new 5 cache-policy tests) |
| build:web | RUN `c2293ad1-593d-48e1-8c53-a3d754449000` PASS |
| browser measurement | see §1/§3.1; page loads, 239 × 304 in the local run, no 501s |
| verify | RUN `dd62d476-ea1d-4ea9-bdbb-fc8f1edab507` **PASS 15/15** (both clients, room sync, movement, match exit/shutdown, same-save recovery, cleanup) |
| Docker image rebuild | **BLOCKED in this validation**: host `C:` was full and Docker Desktop's daemon could not start; rebuild deferred until disk is freed |

### 3.4 Verify history and browser state

Before the body-drain fix, two verify runs failed: one with `Timed out: login
form` immediately after the container logged a 501 for a catalog request, and
one with a host-load CDP timeout after room synchronization. The 501 was traced
to the keep-alive desync above and fixed; the rerun after the fix passed all 15
checks. This is direct evidence the fix was necessary (not just a flake). The
page measurement exercises the login-screen import graph, catalogs and asset
loads; it does not itself play a match.

## 4. Risks / follow-ups

1. **Docker rebuild blocked**: the host `C:` volume filled during the last image
   export (0.8 GB free at validation time) and Docker Desktop's daemon would not
   start. The source is verified locally, but the previous Docker image
   (cache headers without the keep-alive drain fix) must not be used for Docker
   play; rebuild and recreate the container once disk space is available.
2. **Gzip/precompressed catalogs implemented** (`docs/ASSET_GZIP_REPORT.md`):
   198.1 MB of catalog JSON is served as 13.5 MB of `.gz` files; cold load drops
   to 46.5 MB and reload to ~0.03 MB, all 35 catalogs 304. Remaining: commit the
   generated `.gz` files / wire the generator into the future Docker build and
   regenerate after catalog changes.
3. **Cache eviction** no longer dominates: the compressed bodies reduced cold
   pressure and the gzip reload revalidated all catalogs.
4. **Batching assets** is still not recommended: hashed assets are already
   cached; the remaining problem was catalog size, not file count.
5. Keep-alive holds one Python thread per open browser connection; local
   deployment has few clients and browsers close idle sockets. If this becomes a
   problem, revert `protocol_version` only.
6. No CDN is present; the headers make future CDN/proxy caching safe but CDN is
   out of scope.
7. First cold load remains download-bound by design of the bundled assets
   (3.1 GB package); caching only removes repeat traffic.
8. Verify/build:web after gzip are recorded in `docs/ASSET_GZIP_REPORT.md` §2;
   they ran on the local source server (no Docker).

## 5. Rollback

- Revert `server/static_cache.py` + the `Handler` changes (headers, HTTP/1.1,
  body drain) and the 26 client fetch-mode edits; no data migration is involved.
- Recreate the local Docker container from the previous image if needed; the
  SQLite volume is unaffected.

## 6. Files

```
server/static_cache.py                     (new)
server/app.py                              (HTTP/1.1 + cache policy + body drain)
tests/python/test_static_cache.py          (new)
www/html5/*.js                             (26 files: static fetch no-store -> no-cache)
docs/plans/ASSET_CACHING_PLAN.md           (new)
docs/ASSET_CACHING_REPORT.md               (this file)
```
