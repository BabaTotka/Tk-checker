# Grim Token × Cookie Checker v7.7.0

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's New in v7.7.0
- **Fixed `Redirect chain ended at step 1 (HTTP 200) without token`:**
  - Added `_HopCookieJar` to preserve initial cookies AND absorb `Set-Cookie` headers across every `sisu.xboxlive.com`, `login.live.com`, and `account.live.com` redirect hop.
  - Added automatic **HTTP 200 handler** (`_extract_http200_next_step`) that detects embedded `accessToken=`/`access_token=`, JS/meta redirects, and Microsoft auto-submit HTML forms (`fmHF`, `post.srf`, KMSI, Xbox consent) and submits them automatically.
  - Added **3-Pass SISU Fallback**: Pass 1 uses clean `__Host-MSAAUTHP` + hop cookies; Pass 2 uses all Netscape cookies from the file (`WLSSC`, `SDIDC`, `MSPPre`, `__Host-MSAAUTHP`, etc.) with `nopa` stripped; Pass 3 retries with `nopa` preserved, plus automatic RPS -> Xbox Live -> XSTS exchange if Microsoft returns an OAuth `access_token`.
  - Clear diagnostic error reporting showing exact host + reason (2FA, locked, expired, or no Xbox profile) if a cookie is genuinely dead.
- **Fixed Top-Right Header Clipping on Mobile:** Compacted header title, status pill, and icon buttons so Hamburger (`☰`), Title, Status Pill, Dark/Light toggle, and Info (`ⓘ`) all fit cleanly without cutoff.
- **All Token × Cookie Features Preserved (Build 18):** 3-line menu switcher, Single & Bulk Token/Cookie Check (`.txt` / `.zip` / pasted), strict 1-token-per-line **Export Hits**, **Copy Hits**, **Export `.zip`**, **Full Report**, live Hypixel/DonutSMP/Custom Ban Checks, Encrypted Token & Cookie Vaults, Discord CV2 Webhook + 10-slot Emoji Customizer, Panic Wipe, and Login Key.
