# Asset delivery / caching — gzip increment report (addendum)

**Status:** IMPLEMENTED and verified with the local source server (2026-12-01).
No Docker work was performed; the Docker image remains from the previous build
and must be rebuilt later.
Parent report: `docs/ASSET_CACHING_REPORT.md`.

## 1. What changed

- `dev/compress_catalogs.py`: writes precompressed `www/html5/*.json.gz`
  (compresslevel 9) for the 54 catalog/config JSON files; supports `--check`.
  Output: **198.1 MB → 13.5 MB** (93% smaller) on disk.
- `server/compressed_assets.py` (new): pure helpers for the `.gz` sibling path,
  `Accept-Encoding` parsing (q=0 handling) and variant detection.
- `server/app.py`:
  - `GET`/`HEAD` for a static file with a `.gz` sibling and an accepting client
    serve the compressed bytes with `Content-Encoding: gzip`, compressed
    `Content-Length`, the `.gz` `Last-Modified` and `Vary: Accept-Encoding`;
  - conditional requests return 304 (compressed file timestamp);
  - identity clients keep the original response and also get `Vary`.
- Client: **no change** — browsers send `Accept-Encoding: gzip` automatically
  and decompress transparently; existing `cache:'no-cache'` revalidation now
  hits the compressed variant.

## 2. Verification (local source server, no Docker)

Headers (`curl`, catalog `m6_asset_catalog.json`):

```
GET  Accept-Encoding: gzip        -> HTTP/1.1 200, Content-Encoding: gzip,
                                     Content-Length: 3,263,787 (raw: 45,643,073),
                                     Last-Modified: <gz mtime>, Vary: Accept-Encoding
HEAD Accept-Encoding: gzip        -> same metadata (no body)
GET  If-Modified-Since + gzip     -> HTTP/1.1 304, size 0
```

Headless browser measurement (fresh profile, cold then reload; same method as
the parent report):

| Load | Before (no gzip) | After (gzip) | Change |
| --- | --- | --- | --- |
| cold total | 154.6 MB | **46.5 MB** | −70% |
| cold catalog | 108.8 MB | **7.75 MB** | −93% |
| reload total | 109.1 MB | **0.03 MB** | −99.97% |
| reload catalog | 108.8 MB | 0.01 MB | all 35 catalogs 304 |
| reload 304 responses | 0 | **240** | revalidation |
| HTTP protocol | HTTP/1.0 | HTTP/1.1 | keep-alive |

No malformed request/501 lines appeared in the server log during the run.
Raw measurement: `.artifacts/asset-cache-gzip-final.json`.

Gates after the gzip change (local source server, no Docker):

| Gate | Result |
| --- | --- |
| unit | **91 Python + 13 Node PASS** (2 new compressed-asset tests) |
| build:web | RUN `82fa7c0b-5480-46a3-9ca2-1e8ad05d650c` PASS |
| verify | RUN `b8b46c9f-93f0-462a-af3d-911454d89bf1` **PASS 15/15** |
| duplicate Vary | fixed; re-checked single `Vary: Accept-Encoding` |
| 501/keep-alive regressions | none in the measurement server log |

## 3. Notes / risks

- Duplicate `Vary` header was observed once and removed from the manual 200
  branch (it is added centrally by `end_headers`); re-checked.
- The 54 `.gz` files (13.5 MB) are generated artifacts next to the sources;
  they must be regenerated with `dev/compress_catalogs.py` after a catalog
  change (or by the future Docker build step). Consider committing them so
  every environment serves compressed bytes without a build step.
- HEAD and GET now return the same compressed metadata for clients that accept
  gzip; identity clients still get the raw representation plus `Vary`.
- No gameplay/protocol/schema change. Docker rebuild still deferred because the
  host `C:` volume is full and the Docker daemon cannot start.
