# Vendored orjson (spike)

- **Version:** 3.13.0 (CPython 3.13, Windows x64 wheel)
- **Upstream:** `orjson-3.13.0-cp313-cp313-win_amd64.whl`
- **Wheel SHA256:** `4ee06e53b998c71ce3eb93b86222912fdd9dcced685ac64d4525d36fac338ea4`
- **Extension SHA256:** `855abf501427ccab9c93a2f30547d2465a1a4079da240d63511004446a3f5e4b` (`orjson/orjson.cp313-win_amd64.pyd`)
- **Licenses:** Apache-2.0 / MIT / MPL-2.0, copied under `orjson/licenses/`.

This package is optional. `server/json_codec.py` inserts this vendor directory
into `sys.path` and falls back to stdlib JSON when the extension cannot be
imported (wrong ABI, non-Windows environment, stripped package). The stdlib
fallback keeps the exact previous `ensure_ascii=False`, compact-separator output.

Do not vendor a wheel for another Python minor version into this directory
without a separate packaging decision and license review.
