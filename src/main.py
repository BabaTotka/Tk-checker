#!/usr/bin/env python3
"""Grim Token Login v5 - Standalone Native Flet App (Android APK / PC).

Features:
  - 100% On-Device Mojang profile check & live Java Edition ban handshakes
  - Accurate BLOCKED / BANNED / UNBANNED / KICKED classification + clean reason parser
  - One-Tap Full Check (Login -> Hypixel & DonutSMP Ban Check -> Auto-Save -> CV2 Webhook)
  - Dedicated Bulk Checker with .txt File Picker (one token per line), live counters, stop control & webhook filter
  - Clean, Minimal Discord Components V2 (CV2) Panel with attached [username-token.txt] & face thumbnail
  - Main-Only CV2 Emoji Customizer in Settings (Unicode & Discord custom/animated emojis)
  - AES-128 + HMAC-SHA256 Encrypted Local Vault + Optional PBKDF2-SHA256 Master PIN + 30s Clipboard Auto-Wipe
  - SafeArea top spacing so header never overlaps Android status bar / clock / network icons
  - Detailed Info & Credits section (Owner: Baba Totka)
"""

import base64
import hashlib
import hmac
import json
import os
import re
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

import flet as ft

# ===================== CONFIGURATION =====================
APP_TITLE = "Grim Token"
APP_SUBTITLE = "Live Checker v5"
APP_VERSION = "5.0.0"

OWNER_NAME = "Baba Totka"
OWNER_DISCORD_USER = "godx_totka"
OWNER_DISCORD_ID = "1585319699166789654"

PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"
SESSION_JOIN_URL = "https://sessionserver.mojang.com/session/minecraft/join"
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

# Storage Keys
STORAGE_KEY_VAULT_ENC = "grim_vault_enc_v4"
STORAGE_KEY_WEBHOOK_ENC = "grim_webhook_enc_v4"
STORAGE_KEY_SETTINGS = "grim_settings_v5"
STORAGE_KEY_EMOJIS = "grim_cv2_emojis_v5"
STORAGE_KEY_PIN_HASH = "grim_pin_hash_v4"
STORAGE_KEY_PIN_SALT = "grim_pin_salt_v4"
STORAGE_KEY_DEVICE_SALT = "grim_device_salt_v4"
LEGACY_STORAGE_KEY_TOKENS = "grim_saved_tokens_v3"

# Minimal, main-item-only CV2 emojis (no spam on UUID/Username/Footer)
DEFAULT_CV2_EMOJIS = {
    "title": "💀",
    "hypixel": "⚔️",
    "donut": "🍩",
    "unbanned": "🟢",
    "blocked": "🟠",
    "banned": "🔴",
    "warning": "🟡",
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
    ("file", "Token File Emoji"),
]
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


# ===================== LOCAL VAULT SECURITY (PBKDF2 + AES-128 + HMAC) =====================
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


# ===================== CLEAN REASON FORMATTER =====================
def format_ban_reason(raw_reason, tag=""):
    """Format raw Minecraft kick/ban/block messages into a short, clean, aesthetic summary."""
    text = " ".join((raw_reason or "").split()).strip()
    if not text:
        return "No reason provided."

    if tag == "UNBANNED":
        return text

    # Extract useful structured tags before stripping boilerplate
    block_id = re.search(r"Block\s*ID\s*:\s*(#[A-Za-z0-9_-]+|[A-Za-z0-9_-]+)", text, re.I)
    ban_id = re.search(r"Ban\s*ID\s*:\s*(#[A-Za-z0-9_-]+|[A-Za-z0-9_-]+)", text, re.I)
    date_m = re.search(r"Date\s*:\s*([0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})", text, re.I)
    duration_m = re.search(r"(?:for|remaining|expires in)\s+([0-9]+\s*(?:d|day|days|h|hr|hour|hours|m|min|minute|minutes)(?:\s+[0-9]+\s*(?:h|hr|m|min|s|sec))*)", text, re.I)

    # Remove URLs and noisy appeal/sharing boilerplate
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

    # Trim cleanly on word boundary if still long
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

    if extras:
        return f"{cleaned} • {' • '.join(extras)}"
    return cleaned


# ===================== SSL & HTTP HELPERS =====================
def _build_ssl_context():
    ctx = ssl.create_default_context()
    ctx.options |= getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0x80)
    return ctx


SSL_CONTEXT = _build_ssl_context()


def _http_request(url, headers=None, data=None, method="GET"):
    req_headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 14) GrimTokenApp/5.0",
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


def _build_multipart_payload(payload_dict, file_name, file_bytes):
    boundary = f"----GrimBoundary{os.urandom(8).hex()}"
    parts = []
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="payload_json"\r\n'
        f"Content-Type: application/json; charset=utf-8\r\n\r\n"
        f"{json.dumps(payload_dict, ensure_ascii=False)}\r\n".encode("utf-8")
    )
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="files[0]"; filename="{file_name}"\r\n'
        f"Content-Type: text/plain; charset=utf-8\r\n\r\n".encode("utf-8")
        + file_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    content_type = f"multipart/form-data; boundary={boundary}"
    return body, content_type


def _with_query_param(url, key, val):
    parsed = urllib.parse.urlsplit(url)
    qs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    if not any(k == key for k, _ in qs):
        qs.append((key, val))
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(qs), parsed.fragment))


def _sanitize_filename(name):
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", (name or "account").strip())
    return f"{safe or 'account'}-token.txt"


def send_discord_cv2_webhook(webhook_url, name, uuid_str, token, hyp_res, don_res, emojis=None, trigger="Full Check"):
    """Send a clean, short, aesthetic Discord Components V2 (CV2) panel + [username-token.txt] file."""
    url = (webhook_url or "").strip()
    if not url.startswith("http"):
        return False, "Invalid webhook URL."

    em = dict(DEFAULT_CV2_EMOJIS)
    if isinstance(emojis, dict):
        for k, v in emojis.items():
            if k in em and isinstance(v, str) and v.strip():
                em[k] = v.strip()

    raw_uuid = (uuid_str or "").replace("-", "")
    avatar_url = f"https://mc-heads.net/avatar/{raw_uuid}/256" if raw_uuid else "https://mc-heads.net/avatar/Steve/256"

    hyp_tag = hyp_res[0] if hyp_res else "IDLE"
    hyp_raw = hyp_res[1] if hyp_res else "Not checked"
    don_tag = don_res[0] if don_res else "IDLE"
    don_raw = don_res[1] if don_res else "Not checked"

    hyp_clean = format_ban_reason(hyp_raw, hyp_tag)
    don_clean = format_ban_reason(don_raw, don_tag)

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

    # Dynamic accent color
    accent_color = 0x10B981  # emerald
    if hyp_tag == "BANNED" and don_tag == "BANNED":
        accent_color = 0xEF4444
    elif hyp_tag in ("BLOCKED", "BANNED") or don_tag in ("BLOCKED", "BANNED"):
        accent_color = 0xF97316
    elif hyp_tag == "IDLE" and don_tag == "IDLE":
        accent_color = 0x4F46E5

    file_name = _sanitize_filename(name)
    file_content = (
        f"Username: {name}\n"
        f"UUID: {uuid_str}\n"
        f"Hypixel: [{hyp_tag}] {hyp_raw}\n"
        f"DonutSMP: [{don_tag}] {don_raw}\n"
        f"Checked At: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}\n"
        f"----------------------------------------\n"
        f"{token}\n"
    ).encode("utf-8")

    # Clean, short, aesthetic CV2 layout (emojis only on key items)
    header_section = {
        "type": 9,
        "components": [
            {
                "type": 10,
                "content": f"### {em['title']} ɢʀɪᴍ ᴛᴏᴋᴇɴ • `{name}`\n-# {trigger}",
            },
            {
                "type": 10,
                "content": f"**UUID:** `{uuid_str}`",
            },
        ],
        "accessory": {
            "type": 11,
            "media": {"url": avatar_url},
            "description": f"{name} avatar",
        },
    }

    ban_block = {
        "type": 10,
        "content": (
            f"{em['hypixel']} **Hypixel** — {_status_badge(hyp_tag)}\n"
            f"> `{hyp_clean}`\n\n"
            f"{em['donut']} **DonutSMP** — {_status_badge(don_tag)}\n"
            f"> `{don_clean}`"
        ),
    }

    file_label = {
        "type": 10,
        "content": f"{em['file']} `{file_name}`",
    }

    token_file_component = {
        "type": 13,
        "file": {"url": f"attachment://{file_name}"},
    }

    footer_block = {
        "type": 10,
        "content": f"-# Grim Token v{APP_VERSION} • {OWNER_NAME} ({OWNER_DISCORD_USER})",
    }

    cv2_payload = {
        "username": "Grim Token",
        "avatar_url": avatar_url,
        "flags": 32768,  # IS_COMPONENTS_V2
        "attachments": [{"id": 0, "filename": file_name}],
        "components": [
            {
                "type": 17,
                "accent_color": accent_color,
                "components": [
                    header_section,
                    {"type": 14, "divider": True, "spacing": 1},
                    ban_block,
                    {"type": 14, "divider": True, "spacing": 1},
                    file_label,
                    token_file_component,
                    {"type": 14, "divider": True, "spacing": 1},
                    footer_block,
                ],
            }
        ],
    }

    cv2_url = _with_query_param(url, "with_components", "true")
    body, content_type = _build_multipart_payload(cv2_payload, file_name, file_content)

    try:
        status, resp_body = _http_request(
            cv2_url,
            headers={"Content-Type": content_type},
            data=body,
            method="POST",
        )
        if status in (200, 204):
            return True, f"Sent CV2 + {file_name}!"

        # Fallback for webhooks that reject CV2 flag
        fallback_payload = {
            "username": "Grim Token",
            "avatar_url": avatar_url,
            "content": (
                f"### {em['title']} ɢʀɪᴍ ᴛᴏᴋᴇɴ • `{name}`\n"
                f"**UUID:** `{uuid_str}`\n\n"
                f"{em['hypixel']} **Hypixel** — {_status_badge(hyp_tag)}\n"
                f"> `{hyp_clean}`\n"
                f"{em['donut']} **DonutSMP** — {_status_badge(don_tag)}\n"
                f"> `{don_clean}`\n\n"
                f"{em['file']} `{file_name}`\n"
                f"-# Grim Token v{APP_VERSION} • {OWNER_NAME}"
            ),
            "attachments": [{"id": 0, "filename": file_name}],
        }
        fb_body, fb_ct = _build_multipart_payload(fallback_payload, file_name, file_content)
        fb_status, _ = _http_request(
            url,
            headers={"Content-Type": fb_ct},
            data=fb_body,
            method="POST",
        )
        if fb_status in (200, 204):
            return True, f"Sent {file_name} (fallback)!"
        return False, f"Webhook HTTP {status}: {resp_body[:120]}"
    except LoginError as err:
        return False, str(err)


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


# ===================== MINECRAFT PROTOCOL ENGINE =====================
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
    status, body = _http_request(
        PROFILE_URL,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    if status in (401, 403):
        raise LoginError("Token rejected (invalid or expired).")
    if status != 200:
        raise LoginError(f"Mojang API HTTP {status}.")
    try:
        data = json.loads(body)
        return data["name"], format_uuid(data["id"])
    except (ValueError, KeyError, TypeError):
        raise LoginError("Unexpected response from Mojang API.") from None


def mojang_join_server(token, raw_uuid, server_hash):
    payload = json.dumps({
        "accessToken": token,
        "selectedProfile": raw_uuid,
        "serverId": server_hash,
    }).encode("utf-8")
    status, _ = _http_request(
        SESSION_JOIN_URL,
        headers={"Content-Type": "application/json"},
        data=payload,
        method="POST",
    )
    if status not in (200, 204):
        raise LoginError(f"Mojang session join rejected (HTTP {status}).")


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
    """Returns (protocol_int_or_None, latency_ms_or_None)."""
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
    """Extract unique tokens from multi-line text (one token per line, ignores comments/blank lines)."""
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


# ===================== BRIGHT ANIMATED FLET UI =====================
def main(page: ft.Page):
    page.title = f"{APP_TITLE} - {APP_SUBTITLE}"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F7FE"
    page.padding = 0
    page.window.width = 420
    page.window.height = 840

    # ---------- Storage & Encryption State ----------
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

    settings = storage_get(STORAGE_KEY_SETTINGS, {})
    if not isinstance(settings, dict):
        settings = {}
    app_settings = {
        "webhook_enabled": bool(settings.get("webhook_enabled", False)),
        "auto_save_full": bool(settings.get("auto_save_full", True)),
        "auto_clear_clip": bool(settings.get("auto_clear_clip", True)),
        "bulk_only_unbanned_wh": bool(settings.get("bulk_only_unbanned_wh", False)),
    }

    stored_emojis = storage_get(STORAGE_KEY_EMOJIS, {})
    cv2_emojis = dict(DEFAULT_CV2_EMOJIS)
    if isinstance(stored_emojis, dict):
        for k, v in stored_emojis.items():
            if k in cv2_emojis and isinstance(v, str) and v.strip():
                cv2_emojis[k] = v.strip()

    saved_tokens = []
    webhook_cfg = {"url": ""}

    def load_encrypted_data():
        nonlocal saved_tokens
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

        enc_wh = storage_get(STORAGE_KEY_WEBHOOK_ENC)
        if enc_wh:
            dec_wh = decrypt_secret_json(enc_wh, sec_state["vault_key"], default={})
            webhook_cfg["url"] = dec_wh.get("url", "") if isinstance(dec_wh, dict) else ""
        else:
            webhook_cfg["url"] = ""

    def persist_saved_tokens():
        blob = encrypt_secret_json(saved_tokens, sec_state["vault_key"])
        storage_set(STORAGE_KEY_VAULT_ENC, blob)

    def persist_webhook_url():
        blob = encrypt_secret_json({"url": webhook_cfg["url"]}, sec_state["vault_key"])
        storage_set(STORAGE_KEY_WEBHOOK_ENC, blob)

    def persist_settings():
        storage_set(STORAGE_KEY_SETTINGS, app_settings)

    def persist_emojis():
        storage_set(STORAGE_KEY_EMOJIS, cv2_emojis)

    if sec_state["unlocked"]:
        load_encrypted_data()

    session = {
        "token": None,
        "name": None,
        "uuid": None,
        "verified_at": "—",
        "results": {
            "Hypixel": ("IDLE", 'Tap "Full Check" or "Run Live Ban Check" to test Hypixel.', "—", "—"),
            "DonutSMP": ("IDLE", 'Tap "Full Check" or "Run Live Ban Check" to test DonutSMP.', "—", "—"),
        },
    }

    vault_filter = {"query": "", "status": "ALL"}

    def toast(msg, color="#0F172A"):
        sb = ft.SnackBar(
            content=ft.Text(msg, color="#FFFFFF", weight=ft.FontWeight.W_600),
            bgcolor=color,
            duration=2400,
        )
        page.overlay.append(sb)
        sb.open = True
        page.update()

    def copy_text(val, label, sensitive=False):
        page.set_clipboard(val)
        if sensitive and app_settings["auto_clear_clip"]:
            toast(f"{label} copied! Auto-clearing in 30s.", "#047857")

            def _wipe():
                time.sleep(30)
                try:
                    page.set_clipboard("")
                except Exception:
                    pass

            threading.Thread(target=_wipe, daemon=True).start()
        else:
            toast(f"{label} copied!", "#047857")

    def bounce_click(ctrl, callback):
        def _handler(e):
            ctrl.scale = 0.95
            page.update()

            def _restore():
                time.sleep(0.11)
                ctrl.scale = 1.0
                try:
                    page.update()
                except Exception:
                    pass

            threading.Thread(target=_restore, daemon=True).start()
            callback(e)

        return _handler

    # ---------- Status Pill with Animated Dot ----------
    pulse_dot = ft.Container(
        width=8,
        height=8,
        border_radius=99,
        bgcolor="#B45309",
        animate_opacity=ft.Animation(600, "easeInOut"),
        opacity=1.0,
    )
    status_pill_text = ft.Text("Logged Out", size=11, weight=ft.FontWeight.BOLD, color="#B45309")
    status_pill = ft.Container(
        content=ft.Row([pulse_dot, status_pill_text], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        bgcolor="#FEF3C7",
        padding=ft.padding.symmetric(horizontal=12, vertical=6),
        border_radius=999,
        animate=ft.Animation(320, "easeOut"),
    )

    def _pulse_loop():
        on = True
        while True:
            time.sleep(0.9)
            on = not on
            pulse_dot.opacity = 1.0 if on else 0.35
            try:
                page.update()
            except Exception:
                break

    # ---------- Hero Card Controls ----------
    avatar_img = ft.Image(
        src="",
        width=58,
        height=58,
        border_radius=16,
        fit=ft.ImageFit.COVER,
        visible=False,
    )
    avatar_fallback = ft.Text("?", size=24, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    avatar_box = ft.Container(
        width=60,
        height=60,
        border_radius=18,
        bgcolor="#33FFFFFF",
        border=ft.border.all(2, "#88FFFFFF"),
        alignment=ft.alignment.center,
        animate_scale=ft.Animation(350, "bounceOut"),
        scale=1.0,
        content=ft.Stack([avatar_fallback, avatar_img], alignment=ft.alignment.center),
    )

    hero_name = ft.Text("Not Logged In", size=20, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    hero_uuid = ft.Text("Paste your access token below to start", size=11, color="#E0E7FF")
    mini_hypixel = ft.Text("Not Checked", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    mini_donut = ft.Text("Not Checked", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    hero_card = ft.Container(
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=["#4F46E5", "#2563EB", "#06B6D4"],
        ),
        border_radius=24,
        padding=18,
        shadow=ft.BoxShadow(blur_radius=24, color="#384F46E5", offset=ft.Offset(0, 10)),
        animate=ft.Animation(400, "easeOut"),
        content=ft.Column(
            [
                ft.Row(
                    [
                        avatar_box,
                        ft.Column([hero_name, hero_uuid], spacing=2, expand=True),
                    ],
                    spacing=14,
                ),
                ft.Row(
                    [
                        ft.Container(
                            expand=True,
                            bgcolor="#26FFFFFF",
                            border_radius=14,
                            padding=10,
                            content=ft.Column(
                                [
                                    ft.Text("HYPIXEL", size=10, color="#E0E7FF", weight=ft.FontWeight.W_600),
                                    mini_hypixel,
                                ],
                                spacing=2,
                            ),
                        ),
                        ft.Container(
                            expand=True,
                            bgcolor="#26FFFFFF",
                            border_radius=14,
                            padding=10,
                            content=ft.Column(
                                [
                                    ft.Text("DONUTSMP", size=10, color="#E0E7FF", weight=ft.FontWeight.W_600),
                                    mini_donut,
                                ],
                                spacing=2,
                            ),
                        ),
                    ],
                    spacing=10,
                ),
            ],
            spacing=14,
        ),
    )

    # ---------- Login Input & Action Buttons ----------
    token_field = ft.TextField(
        label="Minecraft Access Token (Hidden)",
        hint_text="Paste Mojang / MC access token...",
        password=True,
        can_reveal_password=True,
        border_radius=14,
        filled=True,
        fill_color="#F8FAFC",
        border_color="#CBD5E1",
        focused_border_color="#4F46E5",
    )

    full_spinner = ft.ProgressRing(width=16, height=16, stroke_width=2.5, color="#FFFFFF", visible=False)
    full_btn_text = ft.Text("Full Check (Login → Bans → Webhook)", color="#FFFFFF", weight=ft.FontWeight.BOLD, size=14)
    full_check_btn = ft.Container(
        content=ft.Row([full_spinner, ft.Icon(ICONS.BOLT, color="#FFFFFF", size=18), full_btn_text], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
        gradient=ft.LinearGradient(colors=["#059669", "#10B981", "#06B6D4"]),
        border_radius=15,
        padding=14,
        ink=True,
        scale=1.0,
        animate_scale=ft.Animation(140, "easeOut"),
        shadow=ft.BoxShadow(blur_radius=16, color="#3310B981", offset=ft.Offset(0, 6)),
    )

    full_step_text = ft.Text("", size=11, color="#047857", weight=ft.FontWeight.W_600, visible=False)

    login_spinner = ft.ProgressRing(width=16, height=16, stroke_width=2.5, color="#FFFFFF", visible=False)
    login_btn_text = ft.Text("Login Only (Verify Profile)", color="#FFFFFF", weight=ft.FontWeight.BOLD, size=13)
    login_btn = ft.Container(
        content=ft.Row([login_spinner, login_btn_text], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
        gradient=ft.LinearGradient(colors=["#4F46E5", "#2563EB"]),
        border_radius=14,
        padding=12,
        ink=True,
        scale=1.0,
        animate_scale=ft.Animation(140, "easeOut"),
    )

    # ---------- UI Helper Builders ----------
    def tag_colors(tag):
        palette = {
            "UNBANNED": ("#D1FAE5", "#047857", "#10B981"),
            "BLOCKED": ("#FFEDD5", "#C2410C", "#F97316"),
            "BANNED": ("#FEE2E2", "#B91C1C", "#EF4444"),
            "CHECKING": ("#E0F2FE", "#0284C7", "#38BDF8"),
            "KICKED": ("#FEF3C7", "#B45309", "#F59E0B"),
            "ERROR": ("#FEF3C7", "#B45309", "#F59E0B"),
            "IDLE": ("#F1F5F9", "#64748B", "#E2E8F0"),
        }
        return palette.get(tag, ("#F1F5F9", "#64748B", "#E2E8F0"))

    def make_badge(text="IDLE", bg="#F1F5F9", fg="#64748B"):
        txt = ft.Text(text, size=11, weight=ft.FontWeight.BOLD, color=fg)
        box = ft.Container(
            content=txt,
            bgcolor=bg,
            padding=ft.padding.symmetric(horizontal=11, vertical=5),
            border_radius=999,
            animate=ft.Animation(280, "easeOut"),
        )
        return box, txt

    def card(content, padding=16, bg="#FFFFFF"):
        return ft.Container(
            content=content,
            bgcolor=bg,
            border_radius=20,
            padding=padding,
            border=ft.border.all(1, "#E2E8F0"),
            shadow=ft.BoxShadow(blur_radius=14, color="#0D0F172A", offset=ft.Offset(0, 4)),
        )

    def info_row(label, val_ctrl):
        return ft.Row(
            [
                ft.Text(label, size=13, color="#64748B", weight=ft.FontWeight.W_600),
                ft.Container(content=val_ctrl, expand=True, alignment=ft.alignment.center_right),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

    # ---------- Ban Cards ----------
    hyp_badge, hyp_badge_txt = make_badge()
    hyp_meta = ft.Text("mc.hypixel.net:25565", size=11, color="#94A3B8")
    hyp_detail = ft.Text('Tap "Full Check" or "Run Live Ban Check" to test Hypixel.', size=12, color="#475569")
    hyp_bar = ft.ProgressBar(color="#4F46E5", bgcolor="#E0E7FF", visible=False, border_radius=8)
    hyp_card = ft.Container(
        bgcolor="#FFFFFF",
        border_radius=20,
        padding=16,
        border=ft.border.all(1.5, "#E2E8F0"),
        shadow=ft.BoxShadow(blur_radius=14, color="#0D0F172A", offset=ft.Offset(0, 4)),
        animate=ft.Animation(320, "easeOut"),
        animate_scale=ft.Animation(220, "bounceOut"),
        scale=1.0,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [ft.Text("Hypixel", size=16, weight=ft.FontWeight.BOLD, color="#0F172A"), hyp_meta],
                            spacing=1,
                            expand=True,
                        ),
                        hyp_badge,
                    ]
                ),
                hyp_bar,
                ft.Container(content=hyp_detail, bgcolor="#F8FAFC", border_radius=12, padding=12, width=float("inf")),
            ],
            spacing=10,
        ),
    )

    don_badge, don_badge_txt = make_badge()
    don_meta = ft.Text("donutsmp.net:25565", size=11, color="#94A3B8")
    don_detail = ft.Text('Tap "Full Check" or "Run Live Ban Check" to test DonutSMP.', size=12, color="#475569")
    don_bar = ft.ProgressBar(color="#06B6D4", bgcolor="#CFFAFE", visible=False, border_radius=8)
    don_card = ft.Container(
        bgcolor="#FFFFFF",
        border_radius=20,
        padding=16,
        border=ft.border.all(1.5, "#E2E8F0"),
        shadow=ft.BoxShadow(blur_radius=14, color="#0D0F172A", offset=ft.Offset(0, 4)),
        animate=ft.Animation(320, "easeOut"),
        animate_scale=ft.Animation(220, "bounceOut"),
        scale=1.0,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [ft.Text("DonutSMP", size=16, weight=ft.FontWeight.BOLD, color="#0F172A"), don_meta],
                            spacing=1,
                            expand=True,
                        ),
                        don_badge,
                    ]
                ),
                don_bar,
                ft.Container(content=don_detail, bgcolor="#F8FAFC", border_radius=12, padding=12, width=float("inf")),
            ],
            spacing=10,
        ),
    )

    custom_host_field = ft.TextField(
        label="Custom Server IP (Optional)",
        hint_text="e.g. play.minemen.club or ip:25565",
        border_radius=14,
        filled=True,
        fill_color="#F8FAFC",
        border_color="#CBD5E1",
        focused_border_color="#4F46E5",
        dense=True,
    )
    custom_badge, custom_badge_txt = make_badge("READY")
    custom_detail = ft.Text("Enter any Java server IP to test live handshake.", size=12, color="#475569")
    custom_bar = ft.ProgressBar(color="#8B5CF6", bgcolor="#EDE9FE", visible=False, border_radius=8)

    ban_spinner = ft.ProgressRing(width=16, height=16, stroke_width=2.5, color="#FFFFFF", visible=False)
    ban_btn_text = ft.Text("Run Live Ban Check", color="#FFFFFF", weight=ft.FontWeight.BOLD, size=14)
    run_ban_btn = ft.Container(
        content=ft.Row([ban_spinner, ban_btn_text], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
        gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
        border_radius=15,
        padding=14,
        ink=True,
        scale=1.0,
        animate_scale=ft.Animation(140, "easeOut"),
        shadow=ft.BoxShadow(blur_radius=16, color="#334F46E5", offset=ft.Offset(0, 6)),
    )

    # ---------- Bulk Checker Section (File Picker + Queue + Live Feed) ----------
    bulk_field = ft.TextField(
        label="Bulk Tokens (One token per line)",
        hint_text="Import a .txt file or paste tokens here (one per line)...",
        multiline=True,
        min_lines=4,
        max_lines=7,
        border_radius=14,
        filled=True,
        fill_color="#F8FAFC",
        border_color="#CBD5E1",
        focused_border_color="#4F46E5",
    )
    bulk_file_info = ft.Text("No file loaded • Supports any .txt file (1 token per line)", size=11, color="#64748B")
    bulk_status_txt = ft.Text("Idle • Ready for bulk scan.", size=12, weight=ft.FontWeight.W_600, color="#0F172A")
    bulk_bar = ft.ProgressBar(value=0, color="#10B981", bgcolor="#D1FAE5", visible=False, border_radius=8)

    stat_total = ft.Text("0", size=16, weight=ft.FontWeight.BOLD, color="#0F172A")
    stat_valid = ft.Text("0", size=16, weight=ft.FontWeight.BOLD, color="#047857")
    stat_unbanned = ft.Text("0", size=16, weight=ft.FontWeight.BOLD, color="#0284C7")
    stat_invalid = ft.Text("0", size=16, weight=ft.FontWeight.BOLD, color="#DC2626")

    bulk_feed_col = ft.Column(spacing=8)
    bulk_state = {"active": False, "stop": False, "last_valid": []}

    def on_bulk_file_picked(e: ft.FilePickerResultEvent):
        if not e.files:
            return
        fobj = e.files[0]
        fpath = getattr(fobj, "path", None)
        if not fpath:
            toast("Could not read file path on this device.", "#B91C1C")
            return
        try:
            with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            tokens = parse_tokens_from_text(content)
            bulk_field.value = "\n".join(tokens)
            bulk_file_info.value = f"Loaded: {fobj.name} ({len(tokens)} unique tokens)"
            stat_total.value = str(len(tokens))
            page.update()
            toast(f"Imported {len(tokens)} tokens from {fobj.name}!", "#047857")
        except Exception as err:
            toast(f"File read error: {err}", "#B91C1C")

    bulk_file_picker = ft.FilePicker(on_result=on_bulk_file_picked)
    page.overlay.append(bulk_file_picker)

    def pick_bulk_txt(e=None):
        try:
            bulk_file_picker.pick_files(
                dialog_title="Select Tokens .txt File",
                allow_multiple=False,
                allowed_extensions=["txt"],
            )
        except Exception as err:
            toast(f"File picker error: {err}", "#B91C1C")

    def stop_bulk_check(e=None):
        if bulk_state["active"]:
            bulk_state["stop"] = True
            bulk_status_txt.value = "Stopping after current account..."
            page.update()

    def copy_bulk_results(e=None):
        if not bulk_state["last_valid"]:
            toast("No bulk results to copy yet.", "#B45309")
            return
        lines = [
            f"{r['name']} | {r['uuid']} | Hypixel: {r['hyp']} | DonutSMP: {r['don']}"
            for r in bulk_state["last_valid"]
        ]
        copy_text("\n".join(lines), f"Bulk summary ({len(lines)} valid)")

    def run_bulk_check(e=None):
        if bulk_state["active"]:
            toast("Bulk check is already running.", "#B45309")
            return
        tokens = parse_tokens_from_text(bulk_field.value)
        if not tokens:
            toast("Import a .txt file or paste tokens first.", "#B45309")
            return

        bulk_state["active"] = True
        bulk_state["stop"] = False
        bulk_state["last_valid"] = []
        bulk_feed_col.controls.clear()
        bulk_bar.visible = True
        bulk_bar.value = 0
        stat_total.value = str(len(tokens))
        stat_valid.value = "0"
        stat_unbanned.value = "0"
        stat_invalid.value = "0"
        bulk_status_txt.value = f"Scanning 0 / {len(tokens)}..."
        page.update()

        def _worker():
            v_cnt = 0
            u_cnt = 0
            inv_cnt = 0
            try:
                for idx, tok in enumerate(tokens, 1):
                    if bulk_state["stop"]:
                        bulk_status_txt.value = f"Stopped at {idx - 1}/{len(tokens)}."
                        break

                    bulk_status_txt.value = f"[{idx}/{len(tokens)}] Verifying Mojang profile..."
                    bulk_bar.value = (idx - 1) / max(len(tokens), 1)
                    page.update()

                    try:
                        name, uuid_str = fetch_profile(tok)
                    except LoginError:
                        inv_cnt += 1
                        stat_invalid.value = str(inv_cnt)
                        page.update()
                        continue

                    v_cnt += 1
                    stat_valid.value = str(v_cnt)
                    res_map = {}
                    for label, host, port in DEFAULT_SERVERS:
                        bulk_status_txt.value = f"[{idx}/{len(tokens)}] {name}: checking {label}..."
                        page.update()
                        tag, detail, proto, ping = smart_check_server(label, host, port, name, uuid_str, tok)
                        res_map[label] = (tag, detail, proto, ping)

                    ht = res_map["Hypixel"][0]
                    dt = res_map["DonutSMP"][0]
                    if ht == "UNBANNED" or dt == "UNBANNED":
                        u_cnt += 1
                        stat_unbanned.value = str(u_cnt)

                    entry = {
                        "name": name,
                        "uuid": uuid_str,
                        "token": tok,
                        "hypixel_tag": ht,
                        "hypixel_detail": res_map["Hypixel"][1],
                        "donut_tag": dt,
                        "donut_detail": res_map["DonutSMP"][1],
                        "saved_at": time.strftime("%d %b • %I:%M %p"),
                    }
                    upsert_saved_entry(entry)
                    bulk_state["last_valid"].append({"name": name, "uuid": uuid_str, "hyp": ht, "don": dt})

                    # Live feed item
                    h_bg, h_fg, _ = tag_colors(ht)
                    d_bg, d_fg, _ = tag_colors(dt)
                    bulk_feed_col.controls.insert(
                        0,
                        ft.Container(
                            bgcolor="#FFFFFF",
                            border_radius=14,
                            padding=10,
                            border=ft.border.all(1, "#E2E8F0"),
                            content=ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text(name, size=13, weight=ft.FontWeight.BOLD, color="#0F172A"),
                                            ft.Text(uuid_str[:18] + "...", size=10, color="#64748B"),
                                        ],
                                        spacing=1,
                                        expand=True,
                                    ),
                                    ft.Container(
                                        bgcolor=h_bg,
                                        border_radius=8,
                                        padding=ft.padding.symmetric(horizontal=7, vertical=4),
                                        content=ft.Text(f"H: {ht}", size=10, weight=ft.FontWeight.BOLD, color=h_fg),
                                    ),
                                    ft.Container(
                                        bgcolor=d_bg,
                                        border_radius=8,
                                        padding=ft.padding.symmetric(horizontal=7, vertical=4),
                                        content=ft.Text(f"D: {dt}", size=10, weight=ft.FontWeight.BOLD, color=d_fg),
                                    ),
                                ],
                                spacing=6,
                            ),
                        ),
                    )
                    if len(bulk_feed_col.controls) > 30:
                        bulk_feed_col.controls.pop()

                    # Webhook send check
                    should_send = app_settings["webhook_enabled"] and bool(webhook_cfg["url"])
                    if should_send and app_settings["bulk_only_unbanned_wh"]:
                        should_send = (ht == "UNBANNED" or dt == "UNBANNED")

                    if should_send:
                        bulk_status_txt.value = f"[{idx}/{len(tokens)}] {name}: sending CV2..."
                        page.update()
                        send_discord_cv2_webhook(
                            webhook_cfg["url"],
                            name,
                            uuid_str,
                            tok,
                            res_map["Hypixel"],
                            res_map["DonutSMP"],
                            emojis=cv2_emojis,
                            trigger=f"Bulk Check ({idx}/{len(tokens)})",
                        )

                    bulk_bar.value = idx / max(len(tokens), 1)
                    page.update()

                if not bulk_state["stop"]:
                    bulk_status_txt.value = f"Done! {v_cnt} valid ({u_cnt} unbanned), {inv_cnt} invalid."
                    toast(f"Bulk scan done: {v_cnt} valid, {inv_cnt} invalid.", "#047857")
            finally:
                bulk_state["active"] = False
                bulk_state["stop"] = False
                render_saved_list()
                page.update()

        threading.Thread(target=_worker, daemon=True).start()

    # ---------- Saved Vault Helpers & UI ----------
    saved_count_text = ft.Text("0 Saved", size=12, weight=ft.FontWeight.BOLD, color="#4F46E5")
    saved_list_col = ft.Column(spacing=12)

    def upsert_saved_entry(entry):
        for i, old in enumerate(saved_tokens):
            if old.get("uuid") == entry["uuid"]:
                saved_tokens[i] = entry
                persist_saved_tokens()
                return True
        saved_tokens.insert(0, entry)
        persist_saved_tokens()
        return False

    def on_vault_search(e):
        vault_filter["query"] = (e.control.value or "").strip().lower()
        render_saved_list()

    def set_vault_filter(mode):
        vault_filter["status"] = mode
        render_saved_list()

    def export_saved_vault(e=None):
        if not saved_tokens:
            toast("No saved accounts to export.", "#B45309")
            return
        lines = [
            f"{it.get('name')} | {it.get('uuid')} | Hypixel: {it.get('hypixel_tag')} | DonutSMP: {it.get('donut_tag')}"
            for it in saved_tokens
        ]
        copy_text("\n".join(lines), f"Vault summary ({len(lines)} accounts)")

    def render_saved_list():
        saved_list_col.controls.clear()
        q = vault_filter["query"]
        st = vault_filter["status"]

        filtered = []
        for idx, item in enumerate(saved_tokens):
            uname = (item.get("name") or "").lower()
            uid = (item.get("uuid") or "").lower()
            ht = item.get("hypixel_tag", "IDLE")
            dt = item.get("donut_tag", "IDLE")
            if q and (q not in uname and q not in uid):
                continue
            if st == "UNBANNED" and not (ht == "UNBANNED" or dt == "UNBANNED"):
                continue
            if st == "BLOCKED" and not (ht == "BLOCKED" or dt == "BLOCKED"):
                continue
            if st == "BANNED" and not (ht == "BANNED" or dt == "BANNED"):
                continue
            filtered.append((idx, item))

        saved_count_text.value = f"{len(filtered)} / {len(saved_tokens)} Saved"

        if not filtered:
            saved_list_col.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Icon(ICONS.BOOKMARK_BORDER, size=38, color="#94A3B8"),
                            ft.Text("No Matching Saved Accounts", size=15, weight=ft.FontWeight.BOLD, color="#0F172A"),
                            ft.Text(
                                "Use Full Check, Bulk Check, or Save Token to store accounts in your AES-encrypted vault.",
                                size=12,
                                color="#64748B",
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                    ),
                    padding=22,
                )
            )
            page.update()
            return

        for real_idx, item in filtered:
            uname = item.get("name", "Unknown")
            uid = item.get("uuid", "—")
            raw_uid = uid.replace("-", "")
            tok = item.get("token", "")
            hyp_t = item.get("hypixel_tag", "IDLE")
            don_t = item.get("donut_tag", "IDLE")
            saved_at = item.get("saved_at", "—")

            h_bg, h_fg, _ = tag_colors(hyp_t)
            d_bg, d_fg, _ = tag_colors(don_t)

            def _make_load(entry):
                def _on_load(e):
                    session["token"] = entry.get("token")
                    session["name"] = entry.get("name")
                    session["uuid"] = entry.get("uuid")
                    session["verified_at"] = entry.get("saved_at", "Loaded")
                    set_server_ui("Hypixel", entry.get("hypixel_tag", "IDLE"), entry.get("hypixel_detail", "Loaded from vault."))
                    set_server_ui("DonutSMP", entry.get("donut_tag", "IDLE"), entry.get("donut_detail", "Loaded from vault."))
                    sync_session_ui()
                    toast(f"Loaded {entry.get('name')} into active session!", "#047857")
                    switch_tab(0)
                return _on_load

            def _make_copy_tok(t_val, u_val):
                def _on_copy(e):
                    copy_text(t_val, f"Token for {u_val}", sensitive=True)
                return _on_copy

            def _make_send_wh(entry):
                def _on_wh(e):
                    if not webhook_cfg["url"]:
                        toast("Set your Webhook URL in Settings first.", "#B45309")
                        switch_tab(3)
                        return
                    toast("Sending CV2 panel + token file...")

                    def _w():
                        ok, msg = send_discord_cv2_webhook(
                            webhook_cfg["url"],
                            entry.get("name", "Unknown"),
                            entry.get("uuid", "—"),
                            entry.get("token", ""),
                            (entry.get("hypixel_tag", "IDLE"), entry.get("hypixel_detail", "")),
                            (entry.get("donut_tag", "IDLE"), entry.get("donut_detail", "")),
                            emojis=cv2_emojis,
                            trigger="Manual Send",
                        )
                        toast(msg, "#047857" if ok else "#B91C1C")

                    threading.Thread(target=_w, daemon=True).start()
                return _on_wh

            def _make_delete(i_idx, u_val):
                def _on_del(e):
                    if 0 <= i_idx < len(saved_tokens):
                        saved_tokens.pop(i_idx)
                        persist_saved_tokens()
                        render_saved_list()
                        toast(f"Removed {u_val} from Saved.", "#B91C1C")
                return _on_del

            entry_card = card(
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Image(
                                    src=f"https://mc-heads.net/avatar/{raw_uid}/96",
                                    width=46,
                                    height=46,
                                    border_radius=12,
                                    fit=ft.ImageFit.COVER,
                                ),
                                ft.Column(
                                    [
                                        ft.Text(uname, size=15, weight=ft.FontWeight.BOLD, color="#0F172A"),
                                        ft.Text(uid, size=10, color="#64748B", selectable=True),
                                        ft.Text(f"Saved: {saved_at}", size=10, color="#94A3B8"),
                                    ],
                                    spacing=1,
                                    expand=True,
                                ),
                            ],
                            spacing=12,
                        ),
                        ft.Row(
                            [
                                ft.Container(
                                    expand=True,
                                    bgcolor=h_bg,
                                    border_radius=10,
                                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                                    content=ft.Text(f"Hypixel: {hyp_t}", size=11, weight=ft.FontWeight.BOLD, color=h_fg),
                                ),
                                ft.Container(
                                    expand=True,
                                    bgcolor=d_bg,
                                    border_radius=10,
                                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                                    content=ft.Text(f"DonutSMP: {don_t}", size=11, weight=ft.FontWeight.BOLD, color=d_fg),
                                ),
                            ],
                            spacing=8,
                        ),
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Load",
                                    icon=ICONS.LOGIN,
                                    bgcolor="#EEF2FF",
                                    color="#4F46E5",
                                    expand=True,
                                    on_click=_make_load(item),
                                ),
                                ft.IconButton(
                                    icon=ICONS.CONTENT_COPY,
                                    icon_color="#0F172A",
                                    tooltip="Copy Token",
                                    on_click=_make_copy_tok(tok, uname),
                                ),
                                ft.IconButton(
                                    icon=ICONS.SEND,
                                    icon_color="#4F46E5",
                                    tooltip="Send CV2 Webhook",
                                    on_click=_make_send_wh(item),
                                ),
                                ft.IconButton(
                                    icon=ICONS.DELETE_OUTLINE,
                                    icon_color="#DC2626",
                                    tooltip="Delete",
                                    on_click=_make_delete(real_idx, uname),
                                ),
                            ],
                            spacing=4,
                        ),
                    ],
                    spacing=10,
                ),
                padding=14,
            )
            saved_list_col.controls.append(entry_card)

        page.update()

    # ---------- Webhook, CV2 Emoji & Security Settings Controls ----------
    wh_url_field = ft.TextField(
        label="Discord Webhook URL (Encrypted)",
        hint_text="https://discord.com/api/webhooks/...",
        value=webhook_cfg["url"],
        password=True,
        can_reveal_password=True,
        border_radius=14,
        filled=True,
        fill_color="#F8FAFC",
        border_color="#CBD5E1",
        focused_border_color="#4F46E5",
    )
    wh_enable_switch = ft.Switch(
        label="Enable CV2 Webhook Auto-Send",
        value=app_settings["webhook_enabled"],
        active_color="#4F46E5",
    )
    bulk_unbanned_wh_switch = ft.Switch(
        label="Bulk Mode: Only Send Unbanned to Webhook",
        value=app_settings["bulk_only_unbanned_wh"],
        active_color="#F97316",
    )
    auto_save_switch = ft.Switch(
        label="Auto-Save Verified Accounts on Full Check",
        value=app_settings["auto_save_full"],
        active_color="#10B981",
    )
    auto_clip_switch = ft.Switch(
        label="Auto-Clear Copied Tokens from Clipboard (30s)",
        value=app_settings["auto_clear_clip"],
        active_color="#06B6D4",
    )
    wh_status_text = ft.Text(
        "Active • Clean CV2 Panel + [username-token.txt]" if (app_settings["webhook_enabled"] and webhook_cfg["url"]) else "Disabled • Set URL & toggle ON",
        size=12,
        weight=ft.FontWeight.W_600,
        color="#047857" if (app_settings["webhook_enabled"] and webhook_cfg["url"]) else "#64748B",
    )

    def save_webhook_settings(e=None):
        url = (wh_url_field.value or "").strip()
        enabled = bool(wh_enable_switch.value)
        if enabled and not url.startswith("http"):
            toast("Enter a valid Discord Webhook URL first.", "#B45309")
            return
        webhook_cfg["url"] = url
        app_settings["webhook_enabled"] = enabled
        app_settings["auto_save_full"] = bool(auto_save_switch.value)
        app_settings["auto_clear_clip"] = bool(auto_clip_switch.value)
        app_settings["bulk_only_unbanned_wh"] = bool(bulk_unbanned_wh_switch.value)
        persist_webhook_url()
        persist_settings()
        if enabled and url:
            wh_status_text.value = "Active • Clean CV2 Panel + [username-token.txt]"
            wh_status_text.color = "#047857"
        else:
            wh_status_text.value = "Disabled • Set URL & toggle ON"
            wh_status_text.color = "#64748B"
        page.update()
        toast("Webhook & app settings saved (encrypted)!", "#047857")

    def test_webhook(e=None):
        url = (wh_url_field.value or "").strip()
        if not url.startswith("http"):
            toast("Enter a valid Discord Webhook URL first.", "#B45309")
            return
        toast("Sending clean CV2 test panel + token file...")

        def _w():
            ok, msg = send_discord_cv2_webhook(
                url,
                session["name"] or "Steve",
                session["uuid"] or "8667ba71-b85a-4004-af54-457a9734eed7",
                session["token"] or "TEST_TOKEN_INSIDE_ATTACHMENT_FILE",
                session["results"]["Hypixel"],
                session["results"]["DonutSMP"],
                emojis=cv2_emojis,
                trigger="CV2 Test",
            )
            toast(msg, "#047857" if ok else "#B91C1C")

        threading.Thread(target=_w, daemon=True).start()

    # Main-Only CV2 Emoji Customizer Fields
    emoji_fields = {}
    emoji_rows = []
    for key, label in EMOJI_LABELS:
        tf = ft.TextField(
            label=label,
            value=cv2_emojis.get(key, DEFAULT_CV2_EMOJIS[key]),
            hint_text="Unicode or <:name:id>",
            border_radius=12,
            filled=True,
            fill_color="#F8FAFC",
            border_color="#CBD5E1",
            focused_border_color="#4F46E5",
            dense=True,
        )
        emoji_fields[key] = tf
        emoji_rows.append(tf)

    def save_cv2_emojis(e=None):
        for key, tf in emoji_fields.items():
            val = (tf.value or "").strip()
            cv2_emojis[key] = val if val else DEFAULT_CV2_EMOJIS[key]
            tf.value = cv2_emojis[key]
        persist_emojis()
        page.update()
        toast("CV2 emojis saved!", "#047857")

    def reset_cv2_emojis(e=None):
        for key, tf in emoji_fields.items():
            cv2_emojis[key] = DEFAULT_CV2_EMOJIS[key]
            tf.value = DEFAULT_CV2_EMOJIS[key]
        persist_emojis()
        page.update()
        toast("CV2 emojis reset to defaults.")

    # Master PIN Security Controls
    pin_new_field = ft.TextField(
        label="Set / Change Master PIN (4–8 digits)",
        hint_text="Leave empty to keep current",
        password=True,
        can_reveal_password=True,
        border_radius=12,
        filled=True,
        fill_color="#F8FAFC",
        border_color="#CBD5E1",
        dense=True,
    )
    pin_status_lbl = ft.Text(
        "PIN Lock: ENABLED (PBKDF2-SHA256 + AES-128 Vault)" if sec_state["pin_enabled"] else "PIN Lock: OFF (Device AES-128 Encryption Active)",
        size=12,
        weight=ft.FontWeight.W_600,
        color="#047857" if sec_state["pin_enabled"] else "#475569",
    )

    def set_master_pin(e=None):
        new_pin = (pin_new_field.value or "").strip()
        if len(new_pin) < 4:
            toast("PIN must be at least 4 characters.", "#B45309")
            return
        salt = os.urandom(16).hex()
        p_hash = hash_pin_pbkdf2(new_pin, salt)
        storage_set(STORAGE_KEY_PIN_SALT, salt)
        storage_set(STORAGE_KEY_PIN_HASH, p_hash)
        sec_state["pin_enabled"] = True
        sec_state["active_pin"] = new_pin
        sec_state["vault_key"] = derive_vault_key(device_salt, new_pin)
        persist_saved_tokens()
        persist_webhook_url()
        pin_new_field.value = ""
        pin_status_lbl.value = "PIN Lock: ENABLED (PBKDF2-SHA256 + AES-128 Vault)"
        pin_status_lbl.color = "#047857"
        page.update()
        toast("Master PIN enabled & vault re-encrypted!", "#047857")

    def remove_master_pin(e=None):
        if not sec_state["pin_enabled"]:
            toast("PIN lock is already disabled.")
            return
        storage_remove(STORAGE_KEY_PIN_SALT)
        storage_remove(STORAGE_KEY_PIN_HASH)
        sec_state["pin_enabled"] = False
        sec_state["active_pin"] = ""
        sec_state["vault_key"] = derive_vault_key(device_salt, "")
        persist_saved_tokens()
        persist_webhook_url()
        pin_status_lbl.value = "PIN Lock: OFF (Device AES-128 Encryption Active)"
        pin_status_lbl.color = "#475569"
        page.update()
        toast("Master PIN removed. Vault remains AES-128 encrypted.")

    # ---------- State Updaters ----------
    def set_server_ui(label, tag, detail, proto="—", ping="—"):
        session["results"][label] = (tag, detail, proto, ping)
        bg, fg, border_c = tag_colors(tag)
        is_checking = tag == "CHECKING"
        display_detail = detail if is_checking else format_ban_reason(detail, tag)

        if label == "Hypixel":
            hyp_badge.bgcolor = bg
            hyp_badge_txt.color = fg
            hyp_badge_txt.value = tag
            hyp_detail.value = display_detail
            hyp_bar.visible = is_checking
            hyp_card.border = ft.border.all(1.8, border_c)
            hyp_meta.value = f"mc.hypixel.net • proto {proto} • {ping}" if proto != "—" else "mc.hypixel.net:25565"
            mini_hypixel.value = tag
            if tag in ("UNBANNED", "BLOCKED", "BANNED"):
                hyp_card.scale = 1.02
                page.update()
                time.sleep(0.14)
                hyp_card.scale = 1.0
        elif label == "DonutSMP":
            don_badge.bgcolor = bg
            don_badge_txt.color = fg
            don_badge_txt.value = tag
            don_detail.value = display_detail
            don_bar.visible = is_checking
            don_card.border = ft.border.all(1.8, border_c)
            don_meta.value = f"donutsmp.net • proto {proto} • {ping}" if proto != "—" else "donutsmp.net:25565"
            mini_donut.value = tag
            if tag in ("UNBANNED", "BLOCKED", "BANNED"):
                don_card.scale = 1.02
                page.update()
                time.sleep(0.14)
                don_card.scale = 1.0
        else:
            custom_badge.bgcolor = bg
            custom_badge_txt.color = fg
            custom_badge_txt.value = tag
            custom_detail.value = f"{display_detail} (proto {proto}, {ping})" if proto != "—" else display_detail
            custom_bar.visible = is_checking
        page.update()

    def sync_session_ui():
        if session["token"] and session["name"]:
            status_pill.bgcolor = "#D1FAE5"
            status_pill_text.color = "#047857"
            pulse_dot.bgcolor = "#047857"
            status_pill_text.value = session["name"]
            hero_name.value = session["name"]
            hero_uuid.value = session["uuid"]
            raw_uuid = session["uuid"].replace("-", "")
            avatar_img.src = f"https://mc-heads.net/avatar/{raw_uuid}/128"
            avatar_img.visible = True
            avatar_fallback.visible = False
            hero_card.gradient = ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#4F46E5", "#0EA5E9", "#10B981"],
            )
            avatar_box.scale = 1.12
            page.update()
            time.sleep(0.15)
            avatar_box.scale = 1.0
        else:
            status_pill.bgcolor = "#FEF3C7"
            status_pill_text.color = "#B45309"
            pulse_dot.bgcolor = "#B45309"
            status_pill_text.value = "Logged Out"
            hero_name.value = "Not Logged In"
            hero_uuid.value = "Paste your access token below to start"
            avatar_img.visible = False
            avatar_fallback.visible = True
            hero_card.gradient = ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#4F46E5", "#2563EB", "#06B6D4"],
            )
            mini_hypixel.value = "Not Checked"
            mini_donut.value = "Not Checked"
        page.update()

    # ---------- Core Actions ----------
    def save_current_token(e=None, silent=False):
        if not session["token"] or not session["name"]:
            if not silent:
                toast("Login with a valid token first to save it.", "#B45309")
            return
        hyp = session["results"]["Hypixel"]
        don = session["results"]["DonutSMP"]
        entry = {
            "name": session["name"],
            "uuid": session["uuid"],
            "token": session["token"],
            "hypixel_tag": hyp[0],
            "hypixel_detail": hyp[1],
            "donut_tag": don[0],
            "donut_detail": don[1],
            "saved_at": time.strftime("%d %b • %I:%M %p"),
        }
        replaced = upsert_saved_entry(entry)
        render_saved_list()
        if not silent:
            toast(f"{'Updated' if replaced else 'Saved'} {entry['name']} in Encrypted Vault!", "#047857")

    def do_full_check(e=None):
        tok = (token_field.value or "").strip() or session["token"]
        if not tok:
            toast("Paste an access token first.", "#B45309")
            return

        full_spinner.visible = True
        full_step_text.visible = True
        full_step_text.value = "Step 1/3: Verifying token with Mojang..."
        page.update()

        def worker():
            try:
                name, uuid_str = fetch_profile(tok)
                session["token"] = tok
                session["name"] = name
                session["uuid"] = uuid_str
                session["verified_at"] = time.strftime("%I:%M:%S %p")
                token_field.value = ""
                sync_session_ui()

                full_step_text.value = f"Step 2/3: Live ban check for {name}..."
                set_server_ui("Hypixel", "CHECKING", "Connecting & auto-detecting protocol...")
                set_server_ui("DonutSMP", "CHECKING", "Connecting & auto-detecting protocol...")

                for label, host, port in DEFAULT_SERVERS:
                    tag, detail, proto, ping = smart_check_server(
                        label,
                        host,
                        port,
                        name,
                        uuid_str,
                        tok,
                        on_progress=lambda msg, l=label: set_server_ui(l, "CHECKING", msg),
                    )
                    set_server_ui(label, tag, detail, proto, ping)

                if app_settings["auto_save_full"]:
                    save_current_token(silent=True)

                if app_settings["webhook_enabled"] and webhook_cfg["url"]:
                    full_step_text.value = "Step 3/3: Sending clean CV2 panel + token file..."
                    page.update()
                    ok, msg = send_discord_cv2_webhook(
                        webhook_cfg["url"],
                        name,
                        uuid_str,
                        tok,
                        session["results"]["Hypixel"],
                        session["results"]["DonutSMP"],
                        emojis=cv2_emojis,
                        trigger="Full Auto Check",
                    )
                    full_step_text.value = f"Done! {msg}"
                    toast(f"{name}: {msg}", "#047857" if ok else "#B45309")
                else:
                    full_step_text.value = f"Done! Checked {name} (Webhook disabled)."
                    toast(f"Full check complete for {name}!", "#047857")
            except LoginError as err:
                status_pill.bgcolor = "#FEE2E2"
                status_pill_text.color = "#B91C1C"
                pulse_dot.bgcolor = "#B91C1C"
                status_pill_text.value = "Invalid"
                full_step_text.value = f"Failed: {err}"
                toast(str(err), "#B91C1C")
            finally:
                full_spinner.visible = False
                page.update()

        threading.Thread(target=worker, daemon=True).start()

    def do_login(e=None):
        tok = (token_field.value or "").strip()
        if not tok:
            toast("Paste an access token first.", "#B45309")
            return

        login_spinner.visible = True
        login_btn_text.value = "Verifying..."
        page.update()

        def worker():
            try:
                name, uuid_str = fetch_profile(tok)
                session["token"] = tok
                session["name"] = name
                session["uuid"] = uuid_str
                session["verified_at"] = time.strftime("%I:%M:%S %p")
                token_field.value = ""
                set_server_ui("Hypixel", "IDLE", 'Tap "Run Live Ban Check" to test Hypixel.')
                set_server_ui("DonutSMP", "IDLE", 'Tap "Run Live Ban Check" to test DonutSMP.')
                sync_session_ui()
                toast(f"Logged in as {name}", "#047857")
            except LoginError as err:
                status_pill.bgcolor = "#FEE2E2"
                status_pill_text.color = "#B91C1C"
                pulse_dot.bgcolor = "#B91C1C"
                status_pill_text.value = "Error"
                toast(str(err), "#B91C1C")
            finally:
                login_spinner.visible = False
                login_btn_text.value = "Login Only (Verify Profile)"
                page.update()

        threading.Thread(target=worker, daemon=True).start()

    def do_refresh(e=None):
        if not session["token"]:
            toast("Login with a token first.", "#B45309")
            return
        toast("Refreshing Mojang profile...")

        def worker():
            try:
                name, uuid_str = fetch_profile(session["token"])
                session["name"] = name
                session["uuid"] = uuid_str
                session["verified_at"] = time.strftime("%I:%M:%S %p")
                sync_session_ui()
                toast("Profile refreshed!", "#047857")
            except LoginError as err:
                toast(str(err), "#B91C1C")

        threading.Thread(target=worker, daemon=True).start()

    def do_logout(e=None):
        session["token"] = None
        session["name"] = None
        session["uuid"] = None
        session["verified_at"] = "—"
        token_field.value = ""
        full_step_text.visible = False
        set_server_ui("Hypixel", "IDLE", 'Tap "Full Check" or "Run Live Ban Check" to test Hypixel.')
        set_server_ui("DonutSMP", "IDLE", 'Tap "Full Check" or "Run Live Ban Check" to test DonutSMP.')
        sync_session_ui()
        toast("Logged out. Active session cleared.")

    def do_ban_checks(e=None):
        if not session["token"]:
            toast("Login with a token first.", "#B45309")
            switch_tab(0)
            return

        ban_spinner.visible = True
        ban_btn_text.value = "Running Live Handshakes..."
        set_server_ui("Hypixel", "CHECKING", "Connecting & auto-detecting protocol...")
        set_server_ui("DonutSMP", "CHECKING", "Connecting & auto-detecting protocol...")

        def worker():
            try:
                for label, host, port in DEFAULT_SERVERS:
                    tag, detail, proto, ping = smart_check_server(
                        label,
                        host,
                        port,
                        session["name"],
                        session["uuid"],
                        session["token"],
                        on_progress=lambda msg, l=label: set_server_ui(l, "CHECKING", msg),
                    )
                    set_server_ui(label, tag, detail, proto, ping)

                for item in saved_tokens:
                    if item.get("uuid") == session["uuid"]:
                        item["hypixel_tag"] = session["results"]["Hypixel"][0]
                        item["hypixel_detail"] = session["results"]["Hypixel"][1]
                        item["donut_tag"] = session["results"]["DonutSMP"][0]
                        item["donut_detail"] = session["results"]["DonutSMP"][1]
                        persist_saved_tokens()
                        render_saved_list()
                        break

                toast("Live ban check completed!", "#047857")
                if app_settings["webhook_enabled"] and webhook_cfg["url"]:
                    ok, msg = send_discord_cv2_webhook(
                        webhook_cfg["url"],
                        session["name"],
                        session["uuid"],
                        session["token"],
                        session["results"]["Hypixel"],
                        session["results"]["DonutSMP"],
                        emojis=cv2_emojis,
                        trigger="Live Ban Check",
                    )
                    if ok:
                        toast(msg, "#4F46E5")
            finally:
                ban_spinner.visible = False
                ban_btn_text.value = "Run Live Ban Check"
                page.update()

        threading.Thread(target=worker, daemon=True).start()

    def do_custom_check(e=None):
        if not session["token"]:
            toast("Login with a token first.", "#B45309")
            switch_tab(0)
            return
        raw = (custom_host_field.value or "").strip()
        if not raw:
            toast("Enter a server IP first.", "#B45309")
            return
        if ":" in raw:
            host, port_s = raw.rsplit(":", 1)
            port = int(port_s) if port_s.isdigit() else 25565
        else:
            host, port = raw, 25565

        set_server_ui("Custom", "CHECKING", f"Probing {host}:{port}...")

        def worker():
            tag, detail, proto, ping = smart_check_server(
                host,
                host,
                port,
                session["name"],
                session["uuid"],
                session["token"],
                on_progress=lambda msg: set_server_ui("Custom", "CHECKING", msg),
            )
            set_server_ui("Custom", tag, detail, proto, ping)
            toast(f"{host}: {tag}", "#047857" if tag == "UNBANNED" else "#B91C1C")

        threading.Thread(target=worker, daemon=True).start()

    def copy_report(e=None):
        if not session["name"]:
            toast("Login first to copy report.", "#B45309")
            return
        hyp = session["results"]["Hypixel"]
        don = session["results"]["DonutSMP"]
        report = (
            f"Grim Token Report\n"
            f"Username: {session['name']}\n"
            f"UUID: {session['uuid']}\n"
            f"Hypixel: [{hyp[0]}] {format_ban_reason(hyp[1], hyp[0])}\n"
            f"DonutSMP: [{don[0]}] {format_ban_reason(don[1], don[0])}"
        )
        copy_text(report, "Full report")

    full_check_btn.on_click = bounce_click(full_check_btn, do_full_check)
    login_btn.on_click = bounce_click(login_btn, do_login)
    run_ban_btn.on_click = bounce_click(run_ban_btn, do_ban_checks)

    def quick_tile(icon, title, desc, icon_bg, icon_fg, on_click):
        tile = ft.Container(
            expand=True,
            bgcolor="#FFFFFF",
            border_radius=18,
            padding=14,
            border=ft.border.all(1, "#E2E8F0"),
            ink=True,
            scale=1.0,
            animate_scale=ft.Animation(140, "easeOut"),
            shadow=ft.BoxShadow(blur_radius=12, color="#0A0F172A", offset=ft.Offset(0, 4)),
            content=ft.Column(
                [
                    ft.Container(
                        width=40,
                        height=40,
                        border_radius=12,
                        bgcolor=icon_bg,
                        alignment=ft.alignment.center,
                        content=ft.Icon(icon, color=icon_fg, size=20),
                    ),
                    ft.Text(title, size=14, weight=ft.FontWeight.BOLD, color="#0F172A"),
                    ft.Text(desc, size=11, color="#64748B"),
                ],
                spacing=6,
            ),
        )
        tile.on_click = bounce_click(tile, on_click)
        return tile

    def stat_box(label, val_ctrl, bg="#F8FAFC"):
        return ft.Container(
            expand=True,
            bgcolor=bg,
            border_radius=12,
            padding=10,
            border=ft.border.all(1, "#E2E8F0"),
            content=ft.Column(
                [
                    ft.Text(label, size=10, weight=ft.FontWeight.BOLD, color="#64748B"),
                    val_ctrl,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
        )

    # ---------- Screens ----------
    home_screen = ft.Column(
        [
            hero_card,
            card(
                ft.Column(
                    [
                        token_field,
                        full_check_btn,
                        full_step_text,
                        login_btn,
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Save Token",
                                    icon=ICONS.SAVE,
                                    bgcolor="#D1FAE5",
                                    color="#047857",
                                    expand=True,
                                    on_click=save_current_token,
                                ),
                                ft.ElevatedButton(
                                    "Refresh",
                                    icon=ICONS.REFRESH,
                                    bgcolor="#EEF2FF",
                                    color="#4F46E5",
                                    expand=True,
                                    on_click=do_refresh,
                                ),
                            ],
                            spacing=10,
                        ),
                        ft.ElevatedButton(
                            "Logout / Clear Active",
                            icon=ICONS.DELETE_OUTLINE,
                            bgcolor="#FEE2E2",
                            color="#DC2626",
                            width=float("inf"),
                            on_click=do_logout,
                        ),
                    ],
                    spacing=10,
                )
            ),
            ft.Text("QUICK MENU", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            ft.Row(
                [
                    quick_tile(ICONS.SHIELD, "Bans & Bulk", "Live check + .txt bulk", "#E0E7FF", "#4338CA", lambda _: switch_tab(1)),
                    quick_tile(ICONS.BOOKMARK, "Saved Vault", "AES-encrypted tokens", "#D1FAE5", "#047857", lambda _: switch_tab(2)),
                ],
                spacing=12,
            ),
            ft.Row(
                [
                    quick_tile(ICONS.SETTINGS, "CV2 & Emojis", "Webhook, PIN & Emojis", "#CFFAFE", "#0E7490", lambda _: switch_tab(3)),
                    quick_tile(ICONS.CONTENT_COPY, "Copy Report", "Share ban results", "#FEF3C7", "#B45309", copy_report),
                ],
                spacing=12,
            ),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,
    )

    bans_screen = ft.Column(
        [
            ft.Text("LIVE SERVER BAN CHECK", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            hyp_card,
            don_card,
            run_ban_btn,
            ft.ElevatedButton(
                "Save Current Result to Vault",
                icon=ICONS.SAVE,
                bgcolor="#D1FAE5",
                color="#047857",
                width=float("inf"),
                on_click=save_current_token,
            ),
            ft.Text("BULK TOKEN CHECKER (.TXT FILE)", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Import .txt File",
                                    icon=ICONS.UPLOAD_FILE,
                                    bgcolor="#EEF2FF",
                                    color="#4F46E5",
                                    expand=True,
                                    on_click=pick_bulk_txt,
                                ),
                                ft.ElevatedButton(
                                    "Copy Summary",
                                    icon=ICONS.COPY,
                                    bgcolor="#F1F5F9",
                                    color="#0F172A",
                                    expand=True,
                                    on_click=copy_bulk_results,
                                ),
                            ],
                            spacing=8,
                        ),
                        bulk_file_info,
                        bulk_field,
                        ft.Row(
                            [
                                stat_box("TOTAL", stat_total),
                                stat_box("VALID", stat_valid, "#ECFDF5"),
                                stat_box("UNBAN", stat_unbanned, "#F0F9FF"),
                                stat_box("INVALID", stat_invalid, "#FEF2F2"),
                            ],
                            spacing=6,
                        ),
                        bulk_bar,
                        bulk_status_txt,
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Start Bulk Check",
                                    icon=ICONS.BOLT,
                                    bgcolor="#059669",
                                    color="#FFFFFF",
                                    expand=True,
                                    on_click=run_bulk_check,
                                ),
                                ft.ElevatedButton(
                                    "Stop",
                                    icon=ICONS.STOP,
                                    bgcolor="#FEE2E2",
                                    color="#DC2626",
                                    on_click=stop_bulk_check,
                                ),
                            ],
                            spacing=8,
                        ),
                        bulk_feed_col,
                    ],
                    spacing=10,
                )
            ),
            ft.Text("CUSTOM SERVER CHECK", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        ft.Row([ft.Container(custom_host_field, expand=True), custom_badge], spacing=10),
                        custom_bar,
                        ft.Container(content=custom_detail, bgcolor="#F8FAFC", border_radius=12, padding=10, width=float("inf")),
                        ft.ElevatedButton(
                            "Check Custom Server",
                            icon=ICONS.PLAY_ARROW,
                            bgcolor="#EEF2FF",
                            color="#4F46E5",
                            width=float("inf"),
                            on_click=do_custom_check,
                        ),
                    ],
                    spacing=10,
                )
            ),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,
    )

    saved_screen = ft.Column(
        [
            ft.Row(
                [
                    ft.Text("ENCRYPTED SAVED VAULT", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
                    saved_count_text,
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.TextField(
                hint_text="Search username or UUID...",
                prefix_icon=ICONS.SEARCH,
                border_radius=14,
                filled=True,
                fill_color="#FFFFFF",
                border_color="#CBD5E1",
                dense=True,
                on_change=on_vault_search,
            ),
            ft.Row(
                [
                    ft.ElevatedButton("All", bgcolor="#EEF2FF", color="#4F46E5", expand=True, on_click=lambda _: set_vault_filter("ALL")),
                    ft.ElevatedButton("Unban", bgcolor="#D1FAE5", color="#047857", expand=True, on_click=lambda _: set_vault_filter("UNBANNED")),
                    ft.ElevatedButton("Block", bgcolor="#FFEDD5", color="#C2410C", expand=True, on_click=lambda _: set_vault_filter("BLOCKED")),
                    ft.ElevatedButton("Ban", bgcolor="#FEE2E2", color="#B91C1C", expand=True, on_click=lambda _: set_vault_filter("BANNED")),
                ],
                spacing=6,
            ),
            ft.ElevatedButton(
                "Export Vault Summary to Clipboard",
                icon=ICONS.LIST_ALT,
                bgcolor="#FFFFFF",
                color="#0F172A",
                width=float("inf"),
                on_click=export_saved_vault,
            ),
            saved_list_col,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )

    settings_screen = ft.Column(
        [
            ft.Text("DISCORD CV2 WEBHOOK SETTINGS", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(ICONS.LINK, color="#4F46E5", size=20),
                                ft.Text("Clean CV2 Panel + [username-token.txt]", size=14, weight=ft.FontWeight.BOLD, color="#0F172A"),
                            ],
                            spacing=8,
                        ),
                        wh_status_text,
                        wh_url_field,
                        wh_enable_switch,
                        bulk_unbanned_wh_switch,
                        auto_save_switch,
                        auto_clip_switch,
                        ft.Container(
                            bgcolor="#F8FAFC",
                            border_radius=12,
                            padding=12,
                            border=ft.border.all(1, "#E2E8F0"),
                            content=ft.Column(
                                [
                                    ft.Text("Clean CV2 Format", size=12, weight=ft.FontWeight.BOLD, color="#0F172A"),
                                    ft.Text("• Minimalist layout — emojis only on key items", size=11, color="#475569"),
                                    ft.Text("• Cleanly formats BLOCKED / BANNED / UNBANNED reasons", size=11, color="#475569"),
                                    ft.Text("• Attaches [username-token.txt] + Minecraft face thumbnail", size=11, color="#475569"),
                                ],
                                spacing=4,
                            ),
                        ),
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Save Settings",
                                    icon=ICONS.SAVE,
                                    bgcolor="#4F46E5",
                                    color="#FFFFFF",
                                    expand=True,
                                    on_click=save_webhook_settings,
                                ),
                                ft.ElevatedButton(
                                    "Test CV2",
                                    icon=ICONS.SEND,
                                    bgcolor="#EEF2FF",
                                    color="#4F46E5",
                                    expand=True,
                                    on_click=test_webhook,
                                ),
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=10,
                )
            ),
            ft.Text("CV2 EMOJI CUSTOMIZER (MAIN ONLY)", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        ft.Text(
                            "Set custom emojis for the main CV2 elements only (Unicode or Discord custom/animated emojis like <:hypixel:123>).",
                            size=11,
                            color="#475569",
                        ),
                        *emoji_rows,
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Save Emojis",
                                    icon=ICONS.SAVE,
                                    bgcolor="#4F46E5",
                                    color="#FFFFFF",
                                    expand=True,
                                    on_click=save_cv2_emojis,
                                ),
                                ft.ElevatedButton(
                                    "Reset Defaults",
                                    icon=ICONS.RESTART_ALT,
                                    bgcolor="#F1F5F9",
                                    color="#334155",
                                    expand=True,
                                    on_click=reset_cv2_emojis,
                                ),
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=10,
                )
            ),
            ft.Text("SECURITY & VAULT ENCRYPTION", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(ICONS.SECURITY, color="#047857", size=20),
                                ft.Text("PBKDF2-SHA256 + AES-128 Vault", size=15, weight=ft.FontWeight.BOLD, color="#0F172A"),
                            ],
                            spacing=8,
                        ),
                        pin_status_lbl,
                        pin_new_field,
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Set / Update PIN",
                                    icon=ICONS.LOCK,
                                    bgcolor="#047857",
                                    color="#FFFFFF",
                                    expand=True,
                                    on_click=set_master_pin,
                                ),
                                ft.ElevatedButton(
                                    "Remove PIN",
                                    icon=ICONS.LOCK_OPEN,
                                    bgcolor="#FEE2E2",
                                    color="#DC2626",
                                    expand=True,
                                    on_click=remove_master_pin,
                                ),
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=10,
                )
            ),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,
    )

    info_screen = ft.Column(
        [
            ft.Text("CREDITS & DEVELOPER", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            ft.Container(
                gradient=ft.LinearGradient(
                    begin=ft.alignment.top_left,
                    end=ft.alignment.bottom_right,
                    colors=["#312E81", "#4F46E5", "#0EA5E9"],
                ),
                border_radius=22,
                padding=18,
                shadow=ft.BoxShadow(blur_radius=20, color="#334F46E5", offset=ft.Offset(0, 8)),
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Container(
                                    width=52,
                                    height=52,
                                    border_radius=16,
                                    bgcolor="#26FFFFFF",
                                    border=ft.border.all(1.5, "#66FFFFFF"),
                                    alignment=ft.alignment.center,
                                    content=ft.Icon(ICONS.VERIFIED, color="#FFFFFF", size=28),
                                ),
                                ft.Column(
                                    [
                                        ft.Text(OWNER_NAME, size=20, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                        ft.Text("Creator & Lead Developer • Grim Brand", size=11, color="#E0E7FF"),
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
                                        ft.Text("OWNER NAME", size=10, color="#C7D2FE", weight=ft.FontWeight.W_600),
                                        ft.Text(OWNER_NAME, size=14, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ],
                                    spacing=2,
                                    expand=True,
                                ),
                                ft.Column(
                                    [
                                        ft.Text("DISCORD USERNAME", size=10, color="#C7D2FE", weight=ft.FontWeight.W_600),
                                        ft.Text(OWNER_DISCORD_USER, size=14, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ],
                                    spacing=2,
                                    expand=True,
                                ),
                            ]
                        ),
                        ft.Container(
                            bgcolor="#22FFFFFF",
                            border_radius=12,
                            padding=10,
                            content=ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text("DISCORD ID", size=10, color="#C7D2FE", weight=ft.FontWeight.W_600),
                                            ft.Text(OWNER_DISCORD_ID, size=13, color="#FFFFFF", weight=ft.FontWeight.BOLD, selectable=True),
                                        ],
                                        spacing=1,
                                        expand=True,
                                    ),
                                    ft.IconButton(
                                        icon=ICONS.CONTENT_COPY,
                                        icon_color="#FFFFFF",
                                        tooltip="Copy Discord ID",
                                        on_click=lambda _: copy_text(OWNER_DISCORD_ID, "Discord ID"),
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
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
                                    "Copy Discord ID",
                                    icon=ICONS.BADGE,
                                    bgcolor="#26FFFFFF",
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
            ),
            ft.Text("APPLICATION & ENGINE INFO", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        info_row("App Name", ft.Text("Grim Token Login", weight=ft.FontWeight.BOLD, color="#0F172A")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Version", ft.Text(f"v{APP_VERSION} (Native APK)", weight=ft.FontWeight.BOLD, color="#4F46E5")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Execution Mode", ft.Text("100% On-Device Native", weight=ft.FontWeight.BOLD, color="#047857")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Auto-Protocol", ft.Text("1.21.5 → 1.20.1", weight=ft.FontWeight.BOLD, color="#0F172A")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Vault Security", ft.Text("AES-128 + HMAC-SHA256 + PIN", weight=ft.FontWeight.BOLD, color="#047857")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Webhook Engine", ft.Text("Clean CV2 Panel + .txt File", weight=ft.FontWeight.BOLD, color="#0F172A")),
                    ],
                    spacing=12,
                )
            ),
            ft.Text("KEY FEATURES", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        ft.Text("• One-Tap Full Check: Login → Hypixel/DonutSMP Ban & Block Check → Auto-Save → CV2", size=12, color="#334155"),
                        ft.Text("• Bulk .txt File Checker: Import 1-token-per-line files with live stats & stop control", size=12, color="#334155"),
                        ft.Text("• Minimalist Discord CV2 Panel with formatted ban/block reasons & [username-token.txt]", size=12, color="#334155"),
                        ft.Text("• AES-128 Encrypted Local Vault with PBKDF2-SHA256 Master PIN & 30s clipboard auto-wipe", size=12, color="#334155"),
                    ],
                    spacing=6,
                )
            ),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,
    )

    screens = [home_screen, bans_screen, saved_screen, settings_screen, info_screen]

    content_switcher = ft.AnimatedSwitcher(
        content=screens[0],
        transition=ft.AnimatedSwitcherTransition.SCALE,
        duration=260,
        reverse_duration=150,
        switch_in_curve=ft.AnimationCurve.EASE_OUT_CUBIC,
        switch_out_curve=ft.AnimationCurve.EASE_IN,
    )

    # ---------- Drawer & Bottom Nav ----------
    def open_drawer(e):
        page.drawer.open = True
        page.update()

    def on_drawer_change(e):
        idx = e.control.selected_index
        page.drawer.open = False
        if idx == 5:
            do_logout()
            return
        switch_tab(idx)

    page.drawer = ft.NavigationDrawer(
        bgcolor="#FFFFFF",
        on_change=on_drawer_change,
        controls=[
            ft.Container(
                padding=18,
                margin=ft.margin.only(left=12, right=12, top=28, bottom=12),
                border_radius=18,
                gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
                content=ft.Column(
                    [
                        ft.Text(APP_TITLE, size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                        ft.Text(f"v{APP_VERSION} • by {OWNER_NAME}", size=11, color="#E0E7FF"),
                    ],
                    spacing=2,
                ),
            ),
            ft.NavigationDrawerDestination(icon=ICONS.HOME_OUTLINED, selected_icon=ICONS.HOME, label="Dashboard"),
            ft.NavigationDrawerDestination(icon=ICONS.SHIELD_OUTLINED, selected_icon=ICONS.SHIELD, label="Bans & Bulk .txt"),
            ft.NavigationDrawerDestination(icon=ICONS.BOOKMARK_BORDER, selected_icon=ICONS.BOOKMARK, label="Encrypted Vault"),
            ft.NavigationDrawerDestination(icon=ICONS.SETTINGS_OUTLINED, selected_icon=ICONS.SETTINGS, label="CV2, Emojis & PIN"),
            ft.NavigationDrawerDestination(icon=ICONS.INFO_OUTLINE, selected_icon=ICONS.INFO, label="Credits & Info"),
            ft.Divider(thickness=1),
            ft.NavigationDrawerDestination(icon=ICONS.LOGOUT, label="Logout & Clear Active"),
        ],
    )

    nav_bar = ft.NavigationBar(
        bgcolor="#FFFFFF",
        indicator_color="#EEF2FF",
        selected_index=0,
        on_change=lambda e: switch_tab(e.control.selected_index),
        destinations=[
            ft.NavigationBarDestination(icon=ICONS.HOME_OUTLINED, selected_icon=ICONS.HOME, label="Home"),
            ft.NavigationBarDestination(icon=ICONS.SHIELD_OUTLINED, selected_icon=ICONS.SHIELD, label="Bans"),
            ft.NavigationBarDestination(icon=ICONS.BOOKMARK_BORDER, selected_icon=ICONS.BOOKMARK, label="Saved"),
            ft.NavigationBarDestination(icon=ICONS.SETTINGS_OUTLINED, selected_icon=ICONS.SETTINGS, label="Settings"),
            ft.NavigationBarDestination(icon=ICONS.INFO_OUTLINE, selected_icon=ICONS.INFO, label="Info"),
        ],
    )

    def switch_tab(index):
        nav_bar.selected_index = index
        if index == 2:
            render_saved_list()
        content_switcher.content = screens[index]
        page.update()

    # ---------- Top App Bar (Safely Below Android Status Bar) ----------
    top_bar = ft.Container(
        bgcolor="#FFFFFF",
        padding=ft.padding.only(left=14, right=14, top=16, bottom=12),
        border=ft.border.only(bottom=ft.BorderSide(1, "#E2E8F0")),
        content=ft.Row(
            [
                ft.Row(
                    [
                        ft.IconButton(icon=ICONS.MENU, icon_color="#0F172A", on_click=open_drawer),
                        ft.Column(
                            [
                                ft.Text(APP_TITLE, size=17, weight=ft.FontWeight.BOLD, color="#0F172A"),
                                ft.Text(APP_SUBTITLE.upper(), size=10, weight=ft.FontWeight.BOLD, color="#4F46E5"),
                            ],
                            spacing=0,
                        ),
                    ],
                    spacing=6,
                ),
                status_pill,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
    )

    main_layout = ft.SafeArea(
        expand=True,
        top=True,
        bottom=False,
        content=ft.Container(
            expand=True,
            padding=ft.padding.only(top=14),
            content=ft.Column(
                [
                    top_bar,
                    ft.Container(content=content_switcher, padding=16, expand=True),
                ],
                expand=True,
                spacing=0,
            ),
        ),
    )

    # ---------- PIN Lock Overlay ----------
    pin_unlock_input = ft.TextField(
        label="Enter Master PIN",
        password=True,
        can_reveal_password=True,
        border_radius=14,
        filled=True,
        fill_color="#FFFFFF",
        width=260,
        text_align=ft.TextAlign.CENTER,
    )
    pin_unlock_err = ft.Text("", size=12, color="#DC2626", weight=ft.FontWeight.W_600)

    def do_unlock_pin(e=None):
        entered = (pin_unlock_input.value or "").strip()
        if not entered:
            pin_unlock_err.value = "Enter your PIN to unlock."
            page.update()
            return
        check_hash = hash_pin_pbkdf2(entered, pin_salt_stored)
        if hmac.compare_digest(check_hash, pin_hash_stored):
            sec_state["unlocked"] = True
            sec_state["active_pin"] = entered
            sec_state["vault_key"] = derive_vault_key(device_salt, entered)
            load_encrypted_data()
            wh_url_field.value = webhook_cfg["url"]
            if app_settings["webhook_enabled"] and webhook_cfg["url"]:
                wh_status_text.value = "Active • Clean CV2 Panel + [username-token.txt]"
                wh_status_text.color = "#047857"
            render_saved_list()
            pin_lock_overlay.visible = False
            pin_unlock_input.value = ""
            pin_unlock_err.value = ""
            page.update()
            toast("Vault unlocked!", "#047857")
        else:
            pin_unlock_err.value = "Incorrect PIN. Try again."
            page.update()

    pin_unlock_input.on_submit = do_unlock_pin

    pin_lock_overlay = ft.Container(
        expand=True,
        bgcolor="#F4F7FE",
        alignment=ft.alignment.center,
        visible=sec_state["pin_enabled"],
        content=card(
            ft.Column(
                [
                    ft.Container(
                        width=60,
                        height=60,
                        border_radius=18,
                        gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
                        alignment=ft.alignment.center,
                        content=ft.Icon(ICONS.LOCK, color="#FFFFFF", size=30),
                    ),
                    ft.Text("Grim Vault Locked", size=20, weight=ft.FontWeight.BOLD, color="#0F172A"),
                    ft.Text("Enter your Master PIN to decrypt saved tokens.", size=12, color="#64748B"),
                    pin_unlock_input,
                    pin_unlock_err,
                    ft.ElevatedButton(
                        "Unlock Vault",
                        icon=ICONS.LOCK_OPEN,
                        bgcolor="#4F46E5",
                        color="#FFFFFF",
                        width=260,
                        on_click=do_unlock_pin,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
            ),
            padding=24,
        ),
    )

    # ---------- Animated Splash Overlay ----------
    splash_logo = ft.Container(
        width=84,
        height=84,
        border_radius=26,
        gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
        alignment=ft.alignment.center,
        shadow=ft.BoxShadow(blur_radius=28, color="#554F46E5", offset=ft.Offset(0, 10)),
        scale=0.6,
        animate_scale=ft.Animation(500, "bounceOut"),
        content=ft.Text("G", size=38, weight=ft.FontWeight.W_900, color="#FFFFFF"),
    )
    splash_overlay = ft.Container(
        expand=True,
        bgcolor="#F8FAFC",
        alignment=ft.alignment.center,
        opacity=1.0,
        animate_opacity=ft.Animation(400, "easeOut"),
        content=ft.Column(
            [
                splash_logo,
                ft.Text("GRIM TOKEN LOGIN", size=22, weight=ft.FontWeight.W_900, color="#4F46E5"),
                ft.Text(f"v{APP_VERSION} • by {OWNER_NAME}", size=12, color="#64748B"),
                ft.Container(
                    width=160,
                    margin=ft.margin.only(top=10),
                    content=ft.ProgressBar(color="#4F46E5", bgcolor="#E0E7FF", border_radius=8),
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
        ),
    )

    root_stack = ft.Stack([main_layout, pin_lock_overlay, splash_overlay], expand=True)
    page.navigation_bar = nav_bar
    page.add(root_stack)

    if sec_state["unlocked"]:
        render_saved_list()

    def _run_splash():
        time.sleep(0.1)
        splash_logo.scale = 1.0
        page.update()
        time.sleep(1.1)
        splash_overlay.opacity = 0.0
        page.update()
        time.sleep(0.42)
        splash_overlay.visible = False
        page.update()
        threading.Thread(target=_pulse_loop, daemon=True).start()

    threading.Thread(target=_run_splash, daemon=True).start()


if __name__ == "__main__":
    ft.app(target=main)
