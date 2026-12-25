# Grim Token Login v6.1.0 (15-Slot Multi-API Auto-Failover)

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's New in v6.1.0
- **15-Slot DonutSMP Multi-API Auto-Failover Pool:**
  - **Slots 1–5:** Official DonutSMP API (`api.donutsmp.net/v1/stats/{user}`) — up to 5 rotating keys.
  - **Slots 6–10:** DonutStats.org REST API (`donutstats.org/api/v1/player/{user}`) — up to 5 rotating free `dsk_live_...` keys.
  - **Slots 11–12:** Keyless public web fallbacks (`donutstats.org/player/{user}` & `donutstats.ink/player/{user}`) — enabled by default with zero API key needed.
  - **Slots 13–15:** Custom user JSON API endpoints (`https://.../stats/{user}` or `url|key`).
- **Smart 60-Second Cooldown Rotation:** Rate-limited (`429`) or failing slots are temporarily skipped so checks stay fast.
- **In-Place APK Update Ready:** Preserves `com.grimdev`, increments to `versionName = 6.1.0`, `versionCode = 7`.
