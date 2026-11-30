# Troubleshooting

- **Doctor fails.** Check the portable interpreter and database exist under `runtime/python/` and `data/`. Restore missing package files from an intact copy. Preserve existing saves.
- **Port in use.** The portable launcher looks for another loopback port. Use the URL it prints. If its port range is exhausted, stop only instances you own.
- **Headless browser unavailable.** Set `BB_BROWSER` to an installed Chromium executable. Check `report.json` and the browser event summaries in the printed run directory.
- **Run artifacts contain local state.** Share only the relevant sanitized reports or screenshots. Browser profiles, copied databases and the generated operator key are private and ignored by Git.
- **LAN browser errors.** See the LAN limits in [README](../README.md). The supported package uses loopback and the client uses secure-context browser APIs.
