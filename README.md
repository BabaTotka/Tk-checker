# Grim Token × Cookie Checker v7.6.0

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's New in v7.6.0
- **Ported Open-Source `mcchecker` Cookie Auth Engine (`cookieauth.go` → Python):**
  - Extracts `__Host-MSAAUTHP` directly from `login.live.com` lines in Netscape cookie files.
  - Hits `sisu.xboxlive.com/connect/XboxLive/` with dynamic `cobrandId` (UUIDv4), 9-digit `tid`, 10-digit `aid`, Firefox 122 User-Agent, and `Referer: https://www.minecraft.net/`.
  - **Strips the `nopa` query parameter** from the SISU `Location` URL before sending `__Host-MSAAUTHP` to `login.live.com` OAuth (fixes the false "Cookie dead / expired" rejection).
  - Follows up to 10 non-auto-redirect hops until the `#accessToken=` fragment is received, then decodes the exact `Item1` (`rp://api.minecraftservices.com/`) / `Item2` (`Token` + `DisplayClaims.xui[0].uhs`) base64 JSON structure.
  - Authenticates against `api.minecraftservices.com/authentication/login_with_xbox` with 5-retry exponential backoff + jitter on HTTP 429, then fetches profile, capes, ownership, and DonutSMP stats.
- **Full Token × Cookie APK Suite Preserved:**
  - 3-line menu switcher (`Switch to Cookie Checker` / `Switch to Token Checker`), Single & Bulk Cookie Check (`.txt` / `.zip` / pasted), strict 1-token-per-line **Export Hits**, **Copy Hits**, **Export `.zip`**, **Full Report**, live Hypixel/DonutSMP/Custom Ban Checks, Encrypted Token & Cookie Vaults, Discord CV2 Webhook + 10-slot Emoji Customizer, Panic Wipe, Login Key, and Quick Dark/Light Header Toggle.
