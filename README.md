# Grim Token × Cookie Checker v7.5.0

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's New in v7.5.0
- **Fixed MC Cookie Authentication Engine (SISU + Multi-Flow):**
  - Rebuilt Microsoft Netscape cookie authentication using the official Minecraft.net / Xbox Live **SISU (`sisu.xboxlive.com`)** web cookie flow first, followed by multi-client Microsoft Live OAuth fallbacks (`00000000402b5328`, `00000000441cc96b`, `000000004C12AE6F`).
  - Added `_SmartCookieStore` with manual hop-by-hop redirects & `Set-Cookie` absorption so `__Host-MSAAUTHP`, `WLSSC`, `SDIDC`, `MSPPre`, and `JSHP` are never dropped.
  - Added SISU `accessToken` base64 JSON decoding, automatic HTML auto-submit (`fmHF`/KMSI) handling, and exact diagnostic error messages.
- **Full APK Feature Parity Across Token & Cookie Modes:**
  - **Single Cookie Check:** Added 1-tap **Paste**, **Send CV2**, **Use in Token Mode**, **Copy MC Token**, **Save Vault**, **Export `capes.txt`**, and live **Hypixel / DonutSMP / Country** status tiles.
  - **Bulk Cookie Check:** Import multiple `.txt` files or `.zip` archives, concurrent workers, Fast Mode, Pause/Resume, Retry Bad, Filters, **Export Hits** (1 MC token/line), **Copy Hits**, **Export `.zip`**, and **Full Report**.
  - **Saved Cookies Vault:** Added per-card **Send CV2**, header **Export Filtered Cookies (`.zip`)** + **Export MC Tokens (1/line)**, Ban Check auto-sync, Panic Wipe, and Login Key re-encryption.
  - **Quick Header Theme Toggle:** Switch Dark/Light mode directly from the top bar in both Token & Cookie modes.
