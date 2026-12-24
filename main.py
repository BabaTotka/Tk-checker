#!/usr/bin/env python3
"""Grim Token Login v2 - Standalone Native Flet App (Android APK / PC).

Features:
  - 100% On-Device Mojang profile check & live Java Edition ban handshakes
  - Auto-protocol detection & fallback (1.21.5 -> 1.20.1) + latency measurement
  - Custom server check support alongside Hypixel & DonutSMP
  - Bright daylight UI with animated splash screen, pulsing status indicators,
    micro-interaction button scales, smooth tab transitions, and animated scan bars
  - In-memory only (token is never saved to disk)
"""

import hashlib
import json
import os
import re
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.request
import zlib

import flet as ft

# ===================== CONFIGURATION =====================
APP_TITLE = "Grim Token"
APP_SUBTITLE = "Live Checker v2"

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
# =========================================================

ICONS = getattr(ft, "Icons", getattr(ft, "icons", None))


class LoginError(Exception):
    pass


# ===================== SSL & HTTP HELPERS =====================
def _build_ssl_context():
    ctx = ssl.create_default_context()
    ctx.options |= getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0x80)
    return ctx


SSL_CONTEXT = _build_ssl_context()


def _http_request(url, headers=None, data=None, method="GET"):
    req_headers = {"User-Agent": "GrimTokenApp/2.5", "Connection": "close"}
    if headers:
        req_headers.update(headers)
    last_err = None
    for attempt in range(1, HTTP_RETRIES + 1):
        req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS, context=SSL_CONTEXT) as resp:
                return resp.status, resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as err:
            return err.code, ""
        except (urllib.error.URLError, ssl.SSLError, OSError) as err:
            last_err = err
            if attempt < HTTP_RETRIES:
                time.sleep(0.8 * attempt)
                continue
    raise LoginError(f"Network error: {getattr(last_err, 'reason', last_err)}") from None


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
    def __init__(self, key):
        self.rk = self._expand_key(key)
        self.enc_iv = bytearray(key)
        self.dec_iv = bytearray(key)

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
                low = reason.lower()
                if any(w in low for w in ("ban", "permanently", "temporarily", "suspended", "blacklist", "watchdog", "compromised", "security alert")):
                    return "BANNED", reason
                if any(w in low for w in ("version", "outdated", "cannot be used", "unsupported", "recommend using")):
                    return "VERSION", reason
                if any(w in low for w in ("already online", "already connected", "already logged")):
                    return "ONLINE", reason
                if any(w in low for w in ("throttle", "too fast", "wait before", "try again")):
                    return "THROTTLE", reason
                return "KICKED", reason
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
            if tag in ("BANNED", "UNBANNED"):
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


# ===================== BRIGHT ANIMATED FLET UI =====================
def main(page: ft.Page):
    page.title = f"{APP_TITLE} - {APP_SUBTITLE}"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F7FE"
    page.padding = 0
    page.window.width = 420
    page.window.height = 840

    session = {
        "token": None,
        "name": None,
        "uuid": None,
        "verified_at": "—",
        "results": {
            "Hypixel": ("IDLE", 'Tap "Run Live Ban Check" to test Hypixel.', "—", "—"),
            "DonutSMP": ("IDLE", 'Tap "Run Live Ban Check" to test DonutSMP.', "—", "—"),
        },
        "custom_result": None,
    }

    def toast(msg, color="#0F172A"):
        sb = ft.SnackBar(
            content=ft.Text(msg, color="#FFFFFF", weight=ft.FontWeight.W_600),
            bgcolor=color,
            duration=2400,
        )
        page.overlay.append(sb)
        sb.open = True
        page.update()

    def bounce_click(ctrl, callback):
        """Micro-interaction press bounce animation."""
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

    # Background pulse thread for status dot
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

    # ---------- Login Input & Button ----------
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

    login_spinner = ft.ProgressRing(width=16, height=16, stroke_width=2.5, color="#FFFFFF", visible=False)
    login_btn_text = ft.Text("Login & Verify Token", color="#FFFFFF", weight=ft.FontWeight.BOLD, size=14)
    login_btn = ft.Container(
        content=ft.Row([login_spinner, login_btn_text], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
        gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
        border_radius=15,
        padding=14,
        ink=True,
        scale=1.0,
        animate_scale=ft.Animation(140, "easeOut"),
        shadow=ft.BoxShadow(blur_radius=16, color="#334F46E5", offset=ft.Offset(0, 6)),
    )

    # ---------- Ban Cards with Animated Borders & Progress ----------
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

    hyp_badge, hyp_badge_txt = make_badge()
    hyp_meta = ft.Text("mc.hypixel.net:25565", size=11, color="#94A3B8")
    hyp_detail = ft.Text('Tap "Run Live Ban Check" to test Hypixel.', size=12, color="#475569")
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
    don_detail = ft.Text('Tap "Run Live Ban Check" to test DonutSMP.', size=12, color="#475569")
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

    # Custom Server Probe Card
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

    # Session Info Controls
    sess_status = ft.Text("Not logged in", weight=ft.FontWeight.BOLD, color="#0F172A")
    sess_name = ft.Text("—", weight=ft.FontWeight.BOLD, color="#0F172A")
    sess_uuid = ft.Text("—", weight=ft.FontWeight.BOLD, color="#0F172A", size=12)
    sess_ram = ft.Text("Empty (RAM Only)", weight=ft.FontWeight.BOLD, color="#0F172A")
    sess_time = ft.Text("—", weight=ft.FontWeight.BOLD, color="#0F172A")

    # ---------- State Updaters ----------
    def set_server_ui(label, tag, detail, proto="—", ping="—"):
        session["results"][label] = (tag, detail, proto, ping)
        palette = {
            "UNBANNED": ("#D1FAE5", "#047857", "#10B981"),
            "BANNED": ("#FEE2E2", "#B91C1C", "#EF4444"),
            "CHECKING": ("#E0F2FE", "#0284C7", "#38BDF8"),
            "KICKED": ("#FEF3C7", "#B45309", "#F59E0B"),
            "ERROR": ("#FEF3C7", "#B45309", "#F59E0B"),
            "IDLE": ("#F1F5F9", "#64748B", "#E2E8F0"),
        }
        bg, fg, border_c = palette.get(tag, ("#F1F5F9", "#64748B", "#E2E8F0"))
        is_checking = tag == "CHECKING"

        if label == "Hypixel":
            hyp_badge.bgcolor = bg
            hyp_badge_txt.color = fg
            hyp_badge_txt.value = tag
            hyp_detail.value = detail
            hyp_bar.visible = is_checking
            hyp_card.border = ft.border.all(1.8, border_c)
            hyp_meta.value = f"mc.hypixel.net • proto {proto} • {ping}" if proto != "—" else "mc.hypixel.net:25565"
            mini_hypixel.value = tag
            if tag in ("UNBANNED", "BANNED"):
                hyp_card.scale = 1.02
                page.update()
                time.sleep(0.14)
                hyp_card.scale = 1.0
        elif label == "DonutSMP":
            don_badge.bgcolor = bg
            don_badge_txt.color = fg
            don_badge_txt.value = tag
            don_detail.value = detail
            don_bar.visible = is_checking
            don_card.border = ft.border.all(1.8, border_c)
            don_meta.value = f"donutsmp.net • proto {proto} • {ping}" if proto != "—" else "donutsmp.net:25565"
            mini_donut.value = tag
            if tag in ("UNBANNED", "BANNED"):
                don_card.scale = 1.02
                page.update()
                time.sleep(0.14)
                don_card.scale = 1.0
        else:
            custom_badge.bgcolor = bg
            custom_badge_txt.color = fg
            custom_badge_txt.value = tag
            custom_detail.value = f"{detail} (proto {proto}, {ping})" if proto != "—" else detail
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

            sess_status.value = "Active (Verified)"
            sess_name.value = session["name"]
            sess_uuid.value = session["uuid"]
            sess_ram.value = "Loaded in RAM (Hidden)"
            sess_time.value = session["verified_at"]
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

            sess_status.value = "Not logged in"
            sess_name.value = "—"
            sess_uuid.value = "—"
            sess_ram.value = "Empty (RAM Only)"
            sess_time.value = "—"
        page.update()

    # ---------- Actions ----------
    def do_login(e=None):
        tok = (token_field.value or "").strip()
        if not tok:
            toast("Paste an access token first.", "#B45309")
            return

        login_spinner.visible = True
        login_btn_text.value = "Verifying with Mojang..."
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
                toast(f"Logged in as {name}", "#047857")
            except LoginError as err:
                status_pill.bgcolor = "#FEE2E2"
                status_pill_text.color = "#B91C1C"
                pulse_dot.bgcolor = "#B91C1C"
                status_pill_text.value = "Error"
                toast(str(err), "#B91C1C")
            finally:
                login_spinner.visible = False
                login_btn_text.value = "Login & Verify Token"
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
        set_server_ui("Hypixel", "IDLE", 'Tap "Run Live Ban Check" to test Hypixel.')
        set_server_ui("DonutSMP", "IDLE", 'Tap "Run Live Ban Check" to test DonutSMP.')
        sync_session_ui()
        toast("Logged out. Token cleared from RAM.")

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
                toast("Live ban check completed!", "#047857")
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

    def copy_uuid(e=None):
        if not session["uuid"]:
            toast("No active session UUID.", "#B45309")
            return
        page.set_clipboard(session["uuid"])
        toast("UUID copied to clipboard!", "#047857")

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
            f"Hypixel: [{hyp[0]}] {hyp[1]}\n"
            f"DonutSMP: [{don[0]}] {don[1]}"
        )
        page.set_clipboard(report)
        toast("Full report copied!", "#047857")

    login_btn.on_click = bounce_click(login_btn, do_login)
    run_ban_btn.on_click = bounce_click(run_ban_btn, do_ban_checks)

    # ---------- UI Helpers ----------
    def card(content, padding=16, bg="#FFFFFF"):
        return ft.Container(
            content=content,
            bgcolor=bg,
            border_radius=20,
            padding=padding,
            border=ft.border.all(1, "#E2E8F0"),
            shadow=ft.BoxShadow(blur_radius=14, color="#0D0F172A", offset=ft.Offset(0, 4)),
        )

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

    def info_row(label, val_ctrl):
        return ft.Row(
            [
                ft.Text(label, size=13, color="#64748B", weight=ft.FontWeight.W_600),
                ft.Container(content=val_ctrl, expand=True, alignment=ft.alignment.center_right),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

    # ---------- Screens ----------
    home_screen = ft.Column(
        [
            hero_card,
            card(
                ft.Column(
                    [
                        token_field,
                        login_btn,
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "Refresh",
                                    icon=ICONS.REFRESH,
                                    bgcolor="#EEF2FF",
                                    color="#4F46E5",
                                    expand=True,
                                    on_click=do_refresh,
                                ),
                                ft.ElevatedButton(
                                    "Logout",
                                    icon=ICONS.DELETE_OUTLINE,
                                    bgcolor="#FEE2E2",
                                    color="#DC2626",
                                    expand=True,
                                    on_click=do_logout,
                                ),
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=12,
                )
            ),
            ft.Text("QUICK MENU", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            ft.Row(
                [
                    quick_tile(ICONS.SHIELD, "Ban Check", "Hypixel & DonutSMP", "#E0E7FF", "#4338CA", lambda _: switch_tab(1)),
                    quick_tile(ICONS.BADGE, "Session", "UUID & RAM state", "#CFFAFE", "#0E7490", lambda _: switch_tab(2)),
                ],
                spacing=12,
            ),
            ft.Row(
                [
                    quick_tile(ICONS.CONTENT_COPY, "Copy Report", "Share ban results", "#D1FAE5", "#047857", copy_report),
                    quick_tile(ICONS.INFO_OUTLINE, "Engine", "Native TCP info", "#FFE4E6", "#BE123C", lambda _: switch_tab(3)),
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

    session_screen = ft.Column(
        [
            ft.Text("CURRENT IN-MEMORY SESSION", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        info_row("Status", sess_status),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Username", sess_name),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("UUID", sess_uuid),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Token Storage", sess_ram),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Last Verified", sess_time),
                    ],
                    spacing=12,
                )
            ),
            ft.Row(
                [
                    ft.ElevatedButton("Copy UUID", icon=ICONS.COPY, bgcolor="#EEF2FF", color="#4F46E5", expand=True, on_click=copy_uuid),
                    ft.ElevatedButton("Copy Report", icon=ICONS.DESCRIPTION_OUTLINED, bgcolor="#D1FAE5", color="#047857", expand=True, on_click=copy_report),
                ],
                spacing=10,
            ),
            ft.ElevatedButton("Clear Session (RAM)", icon=ICONS.DELETE_OUTLINE, bgcolor="#FEE2E2", color="#DC2626", width=float("inf"), on_click=do_logout),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,
    )

    about_screen = ft.Column(
        [
            ft.Text("NATIVE ENGINE INFO", size=12, weight=ft.FontWeight.BOLD, color="#64748B"),
            card(
                ft.Column(
                    [
                        info_row("Execution Mode", ft.Text("100% On-Device Native", weight=ft.FontWeight.BOLD, color="#047857")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Bridge / Termux", ft.Text("Not Required", weight=ft.FontWeight.BOLD, color="#0F172A")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Auto-Protocol", ft.Text("1.21.5 → 1.20.1", weight=ft.FontWeight.BOLD, color="#0F172A")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Crypto Engine", ft.Text("Pure Python AES-CFB8 + RSA", weight=ft.FontWeight.BOLD, color="#0F172A")),
                        ft.Divider(height=1, color="#E2E8F0"),
                        info_row("Token Storage", ft.Text("RAM Only (Zero Disk)", weight=ft.FontWeight.BOLD, color="#0F172A")),
                    ],
                    spacing=12,
                )
            ),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,
    )

    screens = [home_screen, bans_screen, session_screen, about_screen]

    content_switcher = ft.AnimatedSwitcher(
        content=screens[0],
        transition=ft.AnimatedSwitcherTransition.SCALE,
        duration=280,
        reverse_duration=160,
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
        if idx == 4:
            do_logout()
            return
        switch_tab(idx)

    page.drawer = ft.NavigationDrawer(
        bgcolor="#FFFFFF",
        on_change=on_drawer_change,
        controls=[
            ft.Container(
                padding=18,
                margin=12,
                border_radius=18,
                gradient=ft.LinearGradient(colors=["#4F46E5", "#06B6D4"]),
                content=ft.Column(
                    [
                        ft.Text(APP_TITLE, size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                        ft.Text("Standalone Native APK • RAM Only", size=11, color="#E0E7FF"),
                    ],
                    spacing=2,
                ),
            ),
            ft.NavigationDrawerDestination(icon=ICONS.HOME_OUTLINED, selected_icon=ICONS.HOME, label="Dashboard"),
            ft.NavigationDrawerDestination(icon=ICONS.SHIELD_OUTLINED, selected_icon=ICONS.SHIELD, label="Ban Checker"),
            ft.NavigationDrawerDestination(icon=ICONS.PERSON_OUTLINE, selected_icon=ICONS.PERSON, label="Session Info"),
            ft.NavigationDrawerDestination(icon=ICONS.INFO_OUTLINE, selected_icon=ICONS.INFO, label="Engine Info"),
            ft.Divider(thickness=1),
            ft.NavigationDrawerDestination(icon=ICONS.LOGOUT, label="Logout & Clear Token"),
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
            ft.NavigationBarDestination(icon=ICONS.PERSON_OUTLINED, selected_icon=ICONS.PERSON, label="Session"),
            ft.NavigationBarDestination(icon=ICONS.INFO_OUTLINE, selected_icon=ICONS.INFO, label="Info"),
        ],
    )

    def switch_tab(index):
        nav_bar.selected_index = index
        content_switcher.content = screens[index]
        page.update()

    # ---------- Top App Bar ----------
    top_bar = ft.Container(
        bgcolor="#FFFFFF",
        padding=ft.padding.symmetric(horizontal=14, vertical=12),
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

    main_layout = ft.Column(
        [
            top_bar,
            ft.Container(content=content_switcher, padding=16, expand=True),
        ],
        expand=True,
        spacing=0,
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
                ft.Text("Native On-Device Engine", size=12, color="#64748B"),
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

    root_stack = ft.Stack([main_layout, splash_overlay], expand=True)
    page.navigation_bar = nav_bar
    page.add(root_stack)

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
