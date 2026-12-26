# Steam Checker v12.0.0 (Build 22 • Master Pro)

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's Fixed in v12.0.0 (Build 22)
- **Android Export Fix (`[Errno 2] /document/5851`):** Exports (`Accountinfo.txt` & `hits.txt`) now save directly to `/storage/emulated/0/Download/SteamChecker/` (with automatic fallback to app storage + clipboard copy) instead of hitting Flet 0.28.3's broken Android SAF virtual path.
- **GitHub APK Updater Fix (`HTTP 404`):** `.github/workflows/build-apk.yml` now automatically publishes a GitHub Release (`v12.0.0`) with the signed `.apk` and `SHA256SUMS.txt` attached, and the in-app updater supports `/releases/latest`, `/releases`, `/tags`, configurable `owner/repo`, and an optional encrypted GitHub Token for private repos.
- **In-Place APK Update Stability:** Preserves package ID `com.grimdev.steam_checker`, bumps `versionCode` to `22` (`versionName = 12.0.0`), removes `--obfuscate` compatibility friction, and supports persistent `.jks` signing via GitHub Secrets.
- **All Previous Features Preserved:** Streaming 3,700+ Bulk Check queue, `Account Credentials: username:password` in `Accountinfo.txt`, 7-section Discord CV2 Webhook (private dev + public user), Paid/Free/Unknown Account Statistics, SQLite Saved Results (`All`/`Banned`/`Unbanned`), Proxy Rotation, Notable Games & Playtime, and custom dark-blue controller app icons.
