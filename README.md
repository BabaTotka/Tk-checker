# Grim Token Login (Native Flet APK)

Standalone Python + Flet mobile app that verifies Minecraft access tokens against Mojang and runs live Hypixel, DonutSMP, and custom-server Java Edition handshakes natively on-device (no bridge server or Termux required).

## Run Locally
```bash
pip install -r requirements.txt
flet run src/main.py
```

## Build APK on GitHub (Easiest - Free)
1. Upload all files from this ZIP to a new GitHub repository.
2. Open the **Actions** tab → **Build Android APK** → **Run workflow**.
3. Wait ~5 minutes and download `grim-token-login-apk` from the build artifacts.

## Build APK Locally
```bash
pip install "flet[all]"
flet build apk
```
