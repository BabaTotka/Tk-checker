# Grim Token Checker v6.3.0

Created by **Baba Totka** (`godx_totka` | `1585319699166789654`).

## What's New in v6.3.0
- **Renamed to Grim Token Checker** with a custom 512×512 glassmorphism launcher icon (`src/assets/icon.png` & `src/assets/icon_android.png`).
- **Fixed Mojang `session/minecraft/join` HTTP 403 Error:** Uses standard `Java/17.0.10` & `Minecraft/1.21.4` client headers to pass Mojang's WAF, and parses exact Mojang error reasons (e.g., Xbox multiplayer disabled vs. expired token).
- **Shorter, Cleaner Discord CV2 Webhook:** Tighter layout keeping all essential lines (Username, UUID, Face Thumbnail, Hypixel/DonutSMP status & reasons, Capes, Donut Money, `[username-token.txt]`, and `capes.txt`) with all 10 customizable emojis.
- **Built-In Rotating DonutSMP Multi-API Pool:** Removed the manual API box from Settings — all 10 rotating API endpoints live directly in `BUILTIN_DONUT_APIS` in `src/main.py` with automatic 60s cooldown failover.
