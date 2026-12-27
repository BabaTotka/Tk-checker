# Steam Checker v12.0.0 (Cyber Glass Pro • Clean Hit Export & Real-Time Bulk Engine)

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's New in v12.0.0
- **Clean Bulk Export Hits (1 Token Per Line):** Exports ONLY working hits from the Bulk Check area, strictly 1 token/combo per line (`username:password` or raw token) with zero headers, numbering, or extra text. Also includes one-tap **Copy Hits** and a separate **Report** export (`hits_report.txt`) for detailed game breakdowns.
- **Fixed Real-Time Bulk Engine:** Resolved the bulk check progress freeze where counters stayed at `0 / N` until all entries were queued. Now streams live results, real-time **CPM (Checks/Min)**, and **ETA**, and removes the 150-result cap so large lists never drop hits on export.
- **Android Export & Auto-Save Fix:** Fixes Android SAF `/document/...` write errors by automatically saving to `Download/SteamChecker/` (plus clipboard copy) and auto-saving `autosave_hits.txt` at the end of every bulk run.
- **Pro Bulk Controls:** Added **Pause / Resume**, **Dedupe** (cleans blank lines & duplicates), **Retry Bad** (re-queues failed entries with one tap), **Filter Chips** (`All` / `Hits` / `Value` / `Failed`), live result search, and per-card **Copy** & **Inspect** buttons.
- **Consistent APK Release Metadata:** Synced `v12.0.0` (`build_number = 23`) across `src/main.py`, `pyproject.toml`, and `.github/workflows/build-apk.yml`.
- **All v7.7.0 Features Preserved:** Full Steam Auth (`username:password`, RSA PKCS#1 v1.5, `X-eresult` fix, Steam Guard detection), VAC/Game/Trade Ban & Country XML/HTML fallback, Proxy Rotation (Direct / Single / List `.txt`), Notable Games & Playtime, Premium Discord CV2 Panel, 8-Slot Emoji Config, AES-128 Vault, and Cyber Glass Pro Dark/Light UI.
