# Grim Token Checker v7.4.0 (Pro Bulk Engine & Clean Hit Export)

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's New in v7.4.0
- **Clean Bulk Export Hits (1 Token Per Line):** Exports ONLY valid hits from the Multi Token Check area, strictly 1 raw token per line with zero headers, numbering, usernames, or extra text (`hits.txt`). Includes one-tap **Copy Hits**, separate **Full Report** (`hits_report.txt`), and Saved Vault 1-line token export.
- **Concurrent Multi-Threaded Bulk Engine:** Upgraded Multi Token Check to `ThreadPoolExecutor` with configurable **Bulk Check Workers (1–12)** and **Bulk Fast Mode** (skips DonutSMP stats for blazing-fast token validation) in Settings.
- **Pause/Resume, Live CPM & ETA, Dedupe & Retry Failed:** Full bulk control with Pause/Resume mid-batch, live Checks/Min (CPM) and ETA telemetry, one-tap queue **Dedupe**, **Retry Failed**, result filters (**All / Hits / Capes / Failed**), live search, and per-card **Copy** & **Load in Single Check** buttons.
- **Critical Bug Fixes:**
  - Removed the 40-result truncation cap (`all_results` stores every hit with its exact token so large lists never lose hits on export).
  - Fixed Android SAF `/document/...` export errors with automatic fallback to `Download/GrimTokenChecker/` + clipboard copy + `autosave_hits.txt` backup after every bulk run.
  - Crash-proofed bulk workers and added thread-safe locking around vault writes.
  - Synced `v7.4.0` (`build_number = 15`) across `src/main.py`, `pyproject.toml`, and `.github/workflows/build-apk.yml`.
- **All v6.3.1 Features Preserved:** Mojang HTTP 403 WAF fix, Hypixel/DonutSMP/Custom live Java ban checks, rotating 10-slot DonutSMP API pool, Discord CV2 webhook + 10-slot Emoji Customizer, AES-128 encrypted Vault & Login Key gate, and Dark/Light Glassmorphism UI.
