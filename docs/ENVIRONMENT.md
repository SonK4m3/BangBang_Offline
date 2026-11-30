# Environment

The packaged development baseline is Windows x64 and bundled CPython 3.13.15. See [the execution plan](plans/PHASE_1_ENVIRONMENT_BOOTSTRAP.md) for observed host versions. The browser client uses JavaScript modules and WebGL with Canvas2D fallback. The package includes an optional C++ accelerator and vendored Ruffle assets.

Run `Choi_Ngay.bat --check` from the repository root. The launcher normally probes loopback ports starting at HTTP 19083 and native TCP 49119. It sets `BB_DATABASE` from `--database` and uses automatic accelerator selection. Override `--state-dir` and `--admin-key` alongside `--database` for isolated runs. See [development](DEVELOPMENT.md).

Phase 1 automation uses Node.js 24 and an installed Chromium browser. Edge is the default. Set `BB_BROWSER` to an executable path if needed. Set `BB_HTTP_START` and `BB_NATIVE_START` to override the starts of the 30-port search windows. `BB_CLIENTS` controls how many clients connect in multiplayer runs. The first two perform the room scenario. Verification always uses two clients.
