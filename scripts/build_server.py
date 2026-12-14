"""
Campus Discord Server Builder v4.0 — 3-Layer Hybrid Architecture (Zero-VIP Edition)
100% Equal Community Access based strictly on Verification Status:
  - `🎓 Mahasiswa Gundar` (8-digit NPM verified): Full access including Academic Forums & `#💌・menfess-kampus`
  - `🌐 Publik / Tamu` (Visitors / non-Gundar): Access to General Lounge, Hiburan/Games, Public Bot Arena, & Temp Voice

Features configured:
- Purges ALL legacy VIP roles/channels/categories (Zero VIP mode)
- 6 Official Gunadarma Regions (Depok, Kalimalang, Karawaci, Simatupang, Cengkareng, Salemba) & 7 Faculties
- `➕ Buat Room Voice` Join-to-Create trigger channel
- `#🎮・hiburan-dan-game` for automated Daily Memes & Daily Steam Free/Discount Deals
- Plug-and-Play Public Bot Channels: `#🎨・pilih-role` (Sapphire/Carl-bot), `#🎲・bot-games` (OwO/Mudae/Dank Memer), `#📈・rank-level` (Arcane/ProBot)
- `#🚨・eskalasi-keamanan-ai` & `#🛠️・command-center-hermes` for Layer 3 Hermes Security & System Dev
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

env_candidates = [
    PROJECT_ROOT / ".env",
    Path(os.environ.get("LOCALAPPDATA", "")) / "hermes" / ".env",
    Path.home() / ".hermes" / ".env",
]
for env_path in env_candidates:
    if env_path.exists():
        load_dotenv(env_path)
        break

TOKEN = os.getenv("CAMPUS_BOT_TOKEN") or os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = os.getenv("DISCORD_SERVER_ID")
ADMIN_USER_ID = os.getenv("DISCORD_ADMIN_USER_ID")
CAMPUS_NAME = os.getenv("CAMPUS_NAME", "Universitas Gunadarma")

if not TOKEN or not GUILD_ID:
    print("ERROR: DISCORD_BOT_TOKEN (or CAMPUS_BOT_TOKEN) and DISCORD_SERVER_ID must be set in .env")
    sys.exit(1)

BASE_URL = "https://discord.com/api/v10"
JSON_HEADERS = {"Authorization": f"Bot {TOKEN}", "Content-Type": "application/json"}

PERM_ADMINISTRATOR = 1 << 3
PERM_MANAGE_CHANNELS = 1 << 4
PERM_ADD_REACTIONS = 1 << 6
PERM_PRIORITY_SPEAKER = 1 << 8
PERM_STREAM = 1 << 9
PERM_VIEW_CHANNEL = 1 << 10
PERM_SEND_MESSAGES = 1 << 11
PERM_MANAGE_MESSAGES = 1 << 13
PERM_EMBED_LINKS = 1 << 14
PERM_ATTACH_FILES = 1 << 15
PERM_READ_HISTORY = 1 << 16
PERM_USE_EXTERNAL_EMOJIS = 1 << 18
PERM_CONNECT = 1 << 20
PERM_SPEAK = 1 << 21
PERM_MOVE_MEMBERS = 1 << 24
PERM_USE_VAD = 1 << 25
PERM_CHANGE_NICKNAME = 1 << 26
PERM_MANAGE_ROLES = 1 << 28
PERM_REQUEST_TO_SPEAK = 1 << 32
PERM_MANAGE_THREADS = 1 << 34
PERM_CREATE_PUBLIC_THREADS = 1 << 35
PERM_CREATE_PRIVATE_THREADS = 1 << 36
PERM_SEND_MESSAGES_IN_THREADS = 1 << 38

MEMBER_BASE_PERMS = (
    PERM_VIEW_CHANNEL | PERM_SEND_MESSAGES | PERM_EMBED_LINKS | PERM_ATTACH_FILES
    | PERM_ADD_REACTIONS | PERM_READ_HISTORY | PERM_USE_EXTERNAL_EMOJIS
    | PERM_CONNECT | PERM_SPEAK | PERM_STREAM | PERM_USE_VAD | PERM_CHANGE_NICKNAME
    | PERM_CREATE_PUBLIC_THREADS | PERM_SEND_MESSAGES_IN_THREADS | PERM_REQUEST_TO_SPEAK
)
BOT_FULL_PERMS = (
    MEMBER_BASE_PERMS | PERM_MANAGE_CHANNELS | PERM_MANAGE_ROLES | PERM_MOVE_MEMBERS
    | PERM_MANAGE_MESSAGES | PERM_PRIORITY_SPEAKER | PERM_CREATE_PRIVATE_THREADS | PERM_MANAGE_THREADS
)

READ_ONLY_ALLOW = str(PERM_VIEW_CHANNEL | PERM_READ_HISTORY | PERM_ADD_REACTIONS)
READ_ONLY_DENY = str(PERM_SEND_MESSAGES | PERM_CREATE_PUBLIC_THREADS)
FORUM_ALLOW = str(
    PERM_VIEW_CHANNEL | PERM_SEND_MESSAGES | PERM_CREATE_PUBLIC_THREADS
    | PERM_SEND_MESSAGES_IN_THREADS | PERM_EMBED_LINKS | PERM_ATTACH_FILES
    | PERM_ADD_REACTIONS | PERM_READ_HISTORY
)
VOICE_ALLOW = str(PERM_VIEW_CHANNEL | PERM_CONNECT | PERM_SPEAK | PERM_STREAM | PERM_USE_VAD | PERM_READ_HISTORY | PERM_SEND_MESSAGES)
STAGE_ALLOW = str(PERM_VIEW_CHANNEL | PERM_CONNECT | PERM_REQUEST_TO_SPEAK | PERM_READ_HISTORY)

COLOR_PRIMARY = 0x7C3AED
COLOR_GOLD = 0xF59E0B
COLOR_EMERALD = 0x10B981
COLOR_CYAN = 0x06B6D4
COLOR_ROSE = 0xF43F5E
COLOR_BLUE = 0x3B82F6


def api(client: httpx.Client, method: str, path: str, json_data=None, *, allow_error: bool = False):
    for _ in range(4):
        resp = client.request(method, f"{BASE_URL}{path}", headers=JSON_HEADERS, json=json_data)
        if resp.status_code == 429:
            time.sleep(float(resp.json().get("retry_after", 1.5)) + 0.35)
            continue
        if not allow_error and resp.status_code >= 400:
            print(f"  [API WARN] {method} {path} -> {resp.status_code}: {resp.text[:250]}")
            resp.raise_for_status()
        return resp.json() if resp.text and resp.status_code != 204 else {}
    return {}


def pin_message(client: httpx.Client, channel_id: str, message_id: str):
    time.sleep(0.25)
    api(client, "PUT", f"/channels/{channel_id}/pins/{message_id}", allow_error=True)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def main():
    with httpx.Client(timeout=45.0) as client:
        guild = api(client, "GET", f"/guilds/{GUILD_ID}?with_counts=true")
        member_count = guild.get("approximate_member_count") or 2
        print(f"🏛️  Rebuilding {CAMPUS_NAME} to v4.0 (3-Layer Hybrid • ZERO VIP Edition)")

        # ------------------------------------------------------------------
        # 1. PURGE ALL VIP ROLES & UPGRADE ROLE HIERARCHY (GUNDAR vs PUBLIK)
        # ------------------------------------------------------------------
        existing_roles = api(client, "GET", f"/guilds/{GUILD_ID}/roles")
        roles_by_name = {}
        for r in existing_roles:
            if "VIP" in r["name"] or "Supporter" in r["name"]:
                api(client, "DELETE", f"/guilds/{GUILD_ID}/roles/{r['id']}", allow_error=True)
                print(f"  [Purged VIP Role] {r['name']}")
                time.sleep(0.2)
            else:
                roles_by_name[r["name"]] = r

        everyone_id = roles_by_name["@everyone"]["id"]

        # Rename legacy role names smoothly
        role_renames = {
            "🎓 Mahasiswa Terverifikasi": "🎓 Mahasiswa Gundar",
            "📍 Kampus Depok & Kelapa Dua": "📍 Region Depok",
            "📍 Kampus Kalimalang": "📍 Region Kalimalang",
            "📍 Kampus Karawaci & Cengkareng": "📍 Region Karawaci",
        }
        for old_r, new_r in role_renames.items():
            if old_r in roles_by_name and new_r not in roles_by_name:
                robj = roles_by_name.pop(old_r)
                updated = api(client, "PATCH", f"/guilds/{GUILD_ID}/roles/{robj['id']}", {"name": new_r})
                roles_by_name[new_r] = updated
                print(f"  [Role Renamed] {old_r} -> {new_r}")

        roles_spec = [
            # Staff & Bots
            {"name": "👑 Rektorat / Admin", "color": 0xE74C3C, "permissions": str(PERM_ADMINISTRATOR), "hoist": True, "mentionable": True},
            {"name": "🛡️ BEM & Moderator", "color": 0xF59E0B, "permissions": str(MEMBER_BASE_PERMS | PERM_MANAGE_MESSAGES | PERM_MANAGE_THREADS), "hoist": True, "mentionable": True},
            {"name": "🤖 Hermes AI Pengurus", "color": COLOR_PRIMARY, "permissions": str(BOT_FULL_PERMS), "hoist": True, "mentionable": True},
            {"name": "🌟 Mentor & Aslab", "color": 0x06B6D4, "permissions": str(MEMBER_BASE_PERMS), "hoist": True, "mentionable": True},
            # Equal Custom Color Roles (Free for everyone via #pilih-role!)
            {"name": "🌸 Color: Sakura Pink", "color": 0xFF758F, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "🩵 Color: Cyber Cyan", "color": 0x00BBF9, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "💛 Color: Royal Gold", "color": 0xFEE440, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "💜 Color: Neon Violet", "color": 0x9B5DE5, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "❤️ Color: Crimson Flame", "color": 0xF15BB5, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "💚 Color: Mint Emerald", "color": 0x00F5D4, "permissions": "0", "hoist": False, "mentionable": False},
            # Dual Verification Roles (Core Access Gate)
            {"name": "🎓 Mahasiswa Gundar", "color": COLOR_EMERALD, "permissions": str(MEMBER_BASE_PERMS), "hoist": True, "mentionable": False},
            {"name": "🌐 Publik / Tamu", "color": COLOR_BLUE, "permissions": str(MEMBER_BASE_PERMS), "hoist": True, "mentionable": False},
            # Cohorts
            {"name": "📘 Angkatan 2022", "color": 0x2563EB, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "📘 Angkatan 2023", "color": 0x3B82F6, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "📗 Angkatan 2024", "color": 0x10B981, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "📙 Angkatan 2025", "color": 0xF97316, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "📕 Angkatan 2026", "color": 0xEC4899, "permissions": "0", "hoist": False, "mentionable": False},
            {"name": "🎓 Alumni Kampus", "color": 0x94A3B8, "permissions": "0", "hoist": False, "mentionable": False},
            # 7 Gunadarma Faculties
            {"name": "💻 FTI — Informatika & Teknik", "color": 0x8B5CF6, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🖥️ FIKTI — Sistem Informasi & SK", "color": 0x0EA5E9, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "📊 FE — Ekonomi & Bisnis", "color": 0x14B8A6, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🧠 FPSI — Psikologi", "color": 0xF472B6, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🏗️ FTSP — Sipil, Arsitektur & Desain", "color": 0xFB923C, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🗣️ FSB & FIKOM — Sastra & Komunikasi", "color": 0xFACC15, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🩺 FK & FIKES — Kedokteran & Kesehatan", "color": 0xEF4444, "permissions": "0", "hoist": False, "mentionable": True},
            # 6 Official Gunadarma Regions
            {"name": "📍 Region Depok", "color": 0x6366F1, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "📍 Region Kalimalang", "color": 0x6366F1, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "📍 Region Karawaci", "color": 0x6366F1, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "📍 Region Simatupang", "color": 0x6366F1, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "📍 Region Cengkareng", "color": 0x6366F1, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "📍 Region Salemba", "color": 0x6366F1, "permissions": "0", "hoist": False, "mentionable": True},
            # Opt-in Notification Pings
            {"name": "🔔 Radar Lomba & Beasiswa", "color": 0xFBBF24, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🔔 Radar Magang & Karir", "color": 0x38BDF8, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🔔 Squad Belajar & Pomodoro", "color": 0x34D399, "permissions": "0", "hoist": False, "mentionable": True},
            {"name": "🔔 Squad Mabar & Esports", "color": 0xA78BFA, "permissions": "0", "hoist": False, "mentionable": True},
        ]

        role_ids = {"@everyone": everyone_id}
        for spec in roles_spec:
            rname = spec["name"]
            if rname in roles_by_name:
                role_ids[rname] = roles_by_name[rname]["id"]
            else:
                created = api(client, "POST", f"/guilds/{GUILD_ID}/roles", spec)
                role_ids[rname] = created["id"]
                print(f"  [Role Created] {rname}")
                time.sleep(0.2)

        admin_role_id = role_ids["👑 Rektorat / Admin"]
        mod_role_id = role_ids["🛡️ BEM & Moderator"]
        bot_role_id = role_ids["🤖 Hermes AI Pengurus"]
        gundar_id = role_ids["🎓 Mahasiswa Gundar"]
        publik_id = role_ids["🌐 Publik / Tamu"]

        if ADMIN_USER_ID:
            for rid in (admin_role_id, gundar_id):
                api(client, "PUT", f"/guilds/{GUILD_ID}/members/{ADMIN_USER_ID}/roles/{rid}", allow_error=True)

        # ------------------------------------------------------------------
        # 2. PURGE ALL VIP CHANNELS & CATEGORIES FROM LIVE SERVER
        # ------------------------------------------------------------------
        existing_channels = api(client, "GET", f"/guilds/{GUILD_ID}/channels")
        vip_keywords = ("info-vip", "vip-supporter", "VIP, EVENT")
        for pass_cat in (False, True):
            for ch in list(existing_channels):
                is_cat = ch["type"] == 4
                if is_cat == pass_cat and any(vk.lower() in ch["name"].lower() for vk in vip_keywords):
                    api(client, "DELETE", f"/channels/{ch['id']}", allow_error=True)
                    existing_channels.remove(ch)
                    print(f"  [Purged VIP Channel/Category] {ch['name']}")
                    time.sleep(0.25)

        # ------------------------------------------------------------------
        # 3. PERMISSION OVERWRITE MATRICES (GUNDAR ONLY vs GUNDAR + PUBLIK)
        # ------------------------------------------------------------------
        ow_billboard = [
            {"id": everyone_id, "type": 0, "allow": str(PERM_VIEW_CHANNEL), "deny": str(PERM_CONNECT | PERM_SEND_MESSAGES)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_admin_only = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": admin_role_id, "type": 0, "allow": str(MEMBER_BASE_PERMS | PERM_MANAGE_MESSAGES)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_public_readonly = [
            {"id": everyone_id, "type": 0, "allow": READ_ONLY_ALLOW, "deny": READ_ONLY_DENY},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_verifikasi_gate = [
            {"id": everyone_id, "type": 0, "allow": str(PERM_VIEW_CHANNEL | PERM_SEND_MESSAGES | PERM_READ_HISTORY)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        # STRICTLY MAHASISWA GUNDAR ONLY (Publik/Tamu & @everyone DENIED!)
        ow_gundar_text = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": publik_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": str(MEMBER_BASE_PERMS)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_gundar_menfess = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": publik_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL | PERM_SEND_MESSAGES)},
            {"id": gundar_id, "type": 0, "allow": READ_ONLY_ALLOW, "deny": READ_ONLY_DENY},
            {"id": mod_role_id, "type": 0, "allow": str(MEMBER_BASE_PERMS)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_gundar_readonly = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": publik_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": READ_ONLY_ALLOW, "deny": READ_ONLY_DENY},
            {"id": mod_role_id, "type": 0, "allow": str(MEMBER_BASE_PERMS)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_gundar_forum = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": publik_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": FORUM_ALLOW},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        # SHARED COMMUNITY (BOTH Mahasiswa Gundar AND Publik / Tamu!)
        ow_community_text = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": str(MEMBER_BASE_PERMS)},
            {"id": publik_id, "type": 0, "allow": str(MEMBER_BASE_PERMS)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_community_readonly = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": READ_ONLY_ALLOW, "deny": READ_ONLY_DENY},
            {"id": publik_id, "type": 0, "allow": READ_ONLY_ALLOW, "deny": READ_ONLY_DENY},
            {"id": mod_role_id, "type": 0, "allow": str(MEMBER_BASE_PERMS)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_community_voice = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": VOICE_ALLOW},
            {"id": publik_id, "type": 0, "allow": VOICE_ALLOW},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]
        ow_community_stage = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": STAGE_ALLOW},
            {"id": publik_id, "type": 0, "allow": STAGE_ALLOW},
            {"id": mod_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
            {"id": bot_role_id, "type": 0, "allow": str(BOT_FULL_PERMS)},
        ]

        # Smooth channel renames so existing history & IDs are preserved
        channel_renames = {
            "🟢・Hermes AI: ONLINE 24/7": "🟢・3-Layer Hybrid: ONLINE",
            "📜・audit-log-dan-laporan": "🚨・eskalasi-keamanan-ai",
            "🪪・verifikasi-ktm": "🪪・verifikasi-akses",
            "🎭・ambil-role-minat": "🎨・pilih-role",
            "🤖・tanya-hermes-ai": "🤖・asisten-kampus-lokal",
            "💬・kantin-kampus": "💬・obrolan-umum",
            "🎮・mabar-dan-esports": "🎮・hiburan-dan-game",
            "🕹️・level-absen-minigame": "🎲・bot-games",
        }
        # Delete redundant old color/meme duplicate channels if superseded
        obsolete_channels = {"🎨・custom-warna-nama", "🤣・meme-dan-receh"}
        for ch in list(existing_channels):
            if ch["name"] in obsolete_channels:
                api(client, "DELETE", f"/channels/{ch['id']}", allow_error=True)
                existing_channels.remove(ch)
                print(f"  [Merged/Cleaned Channel] {ch['name']}")
            elif ch["name"] in channel_renames:
                new_n = channel_renames[ch["name"]]
                api(client, "PATCH", f"/channels/{ch['id']}", {"name": new_n}, allow_error=True)
                print(f"  [Channel Renamed] {ch['name']} -> {new_n}")
                ch["name"] = new_n

        cat_renames = {
            "✦ ━━ 🎓 AKADEMIK & AI ━━ ✦": "✦ ━━ 🎓 KHUSUS GUNDAR ━━ ✦",
            "✦ ━━ ☕ MAIN LOUNGE ━━ ✦": "✦ ━━ ☕ LOUNGE & HIBURAN ━━ ✦",
            "✦ ━━ 🎌 ANIME & GAMING ━━ ✦": "✦ ━━ 🕹️ ZONA BOT PUBLIK ━━ ✦",
            "✦ ━━ 🔊 VOICE & HANGOUT ━━ ✦": "✦ ━━ 🔊 VOICE & TEMP ROOM ━━ ✦",
        }
        for ch in existing_channels:
            if ch["type"] == 4 and ch["name"] in cat_renames:
                new_cn = cat_renames[ch["name"]]
                api(client, "PATCH", f"/channels/{ch['id']}", {"name": new_cn}, allow_error=True)
                ch["name"] = new_cn

        existing_cats = {c["name"]: c for c in existing_channels if c["type"] == 4}
        existing_noncats = {c["name"]: c for c in existing_channels if c["type"] != 4}

        architecture = [
            {
                "category": "✦ ━━ 📊 SERVER STATS ━━ ✦",
                "overwrites": ow_billboard,
                "channels": [
                    {"key": "stat_ai", "name": "🟢・3-Layer Hybrid: ONLINE", "type": 2, "overwrites": ow_billboard},
                    {"key": "stat_members", "name": f"👥・Member Kampus: {member_count}", "type": 2, "overwrites": ow_billboard},
                ],
            },
            {
                "category": "✦ ━━ 👑 RUANG REKTORAT ━━ ✦",
                "overwrites": ow_admin_only,
                "channels": [
                    {"key": "admin_cmd", "name": "🛠️・command-center-hermes", "type": 0, "overwrites": ow_admin_only, "topic": "Konsol Dev & System Maintainer khusus Owner bersama Hermes AI (Silent Mode, tanpa log berisik)."},
                    {"key": "security_escalation", "name": "🚨・eskalasi-keamanan-ai", "type": 0, "overwrites": ow_admin_only, "topic": "Laporan eskalasi ancaman berat dari Bot Ollama ke Hermes AI Security Guard & Admin."},
                ],
            },
            {
                "category": "✦ ━━ 🏛️ PUSAT KAMPUS ━━ ✦",
                "overwrites": [],
                "channels": [
                    {"key": "welcome", "name": "👋・selamat-datang", "type": 0, "overwrites": ow_public_readonly, "topic": "Sambutan member baru otomatis (Welcome & Goodbye) oleh Bot Python Core."},
                    {"key": "rules", "name": "📜・peraturan-kampus", "type": 0, "overwrites": ow_public_readonly},
                    {"key": "verifikasi", "name": "🪪・verifikasi-akses", "type": 0, "overwrites": ow_verifikasi_gate, "topic": "Verifikasi instan (<1 detik)! Klik tombol Mahasiswa Gundar (NPM 8 digit) atau Masuk Sebagai Publik/Tamu."},
                    {"key": "pilih_role", "name": "🎨・pilih-role", "type": 0, "overwrites": ow_community_text, "topic": "Ambil warna nama & role notifikasi gratis! (Siap diintegrasikan juga dengan Sapphire / Carl-bot)."},
                    {"key": "pengumuman", "name": "📢・pengumuman-kampus", "type": 5, "overwrites": ow_public_readonly, "topic": "Pengumuman resmi & rangkuman otomatis berita BAAK/Studentsite oleh Bot Ollama Lokal."},
                    {"key": "tiket", "name": "🎫・pusat-bantuan-tiket", "type": 0, "overwrites": ow_community_text, "topic": "Bantuan kendala verifikasi, pengajuan Media Partner, & laporan keamanan komunitas."},
                ],
            },
            {
                "category": "✦ ━━ 🎓 KHUSUS GUNDAR ━━ ✦",
                "overwrites": ow_gundar_text,
                "channels": [
                    {"key": "menfess", "name": "💌・menfess-kampus", "type": 0, "overwrites": ow_gundar_menfess, "topic": "EKSKLUSIF MAHASISWA GUNDAR! Klik tombol Kirim Menfess atau DM bot (Disaring otomatis oleh AI Ollama Lokal)."},
                    {"key": "asisten_lokal", "name": "🤖・asisten-kampus-lokal", "type": 0, "overwrites": ow_gundar_text, "topic": "Tanya jawab FAQ akademik Gunadarma & obrolan harian bersama Bot Ollama Lokal (Gratis & Bebas Kuota!)."},
                    {"key": "diskusi_kuliah", "name": "📚・diskusi-kuliah", "type": 0, "overwrites": ow_gundar_text},
                    {"key": "bank_materi", "name": "📂・bank-materi-dan-soal", "type": 15, "overwrites": ow_gundar_forum},
                    {"key": "forum_skripsi", "name": "🧪・forum-pi-dan-skripsi", "type": 15, "overwrites": ow_gundar_forum},
                    {"key": "kos_kuliner", "name": "🏠・info-kos-kuliner-bursa", "type": 15, "overwrites": ow_gundar_forum},
                ],
            },
            {
                "category": "✦ ━━ 🚀 KARIR & LOMBA ━━ ✦",
                "overwrites": ow_gundar_text,
                "channels": [
                    {"key": "lomba_beasiswa", "name": "🏆・radar-lomba-beasiswa", "type": 5, "overwrites": ow_gundar_readonly},
                    {"key": "magang_karir", "name": "💼・magang-dan-karir", "type": 0, "overwrites": ow_gundar_text},
                    {"key": "cari_tim", "name": "🤝・cari-tim-dan-proyek", "type": 15, "overwrites": ow_gundar_forum},
                    {"key": "showcase", "name": "✨・showcase-karya", "type": 0, "overwrites": ow_community_text},
                ],
            },
            {
                "category": "✦ ━━ ☕ LOUNGE & HIBURAN ━━ ✦",
                "overwrites": ow_community_text,
                "channels": [
                    {"key": "obrolan_umum", "name": "💬・obrolan-umum", "type": 0, "overwrites": ow_community_text, "topic": "Ruang ngobrol santai terbuka untuk Mahasiswa Gundar maupun Publik / Tamu!"},
                    {"key": "hiburan_game", "name": "🎮・hiburan-dan-game", "type": 0, "overwrites": ow_community_text, "topic": "Feed Meme Harian otomatis, Info Game Gratis/Diskon Steam Harian, & cari teman mabar!"},
                    {"key": "anime", "name": "🎌・anime-manga-wibu", "type": 0, "overwrites": ow_community_text},
                    {"key": "gacha", "name": "🎲・gacha-hoyoverse-wuwa", "type": 0, "overwrites": ow_community_text},
                    {"key": "media_dump", "name": "📸・media-dump-dan-kucing", "type": 0, "overwrites": ow_community_text},
                    {"key": "event_giveaway", "name": "🎁・event-dan-giveaway", "type": 5, "overwrites": ow_community_readonly},
                    {"key": "partnership", "name": "🤝・media-partner-kampus", "type": 0, "overwrites": ow_community_readonly},
                    {"key": "ukm_bem", "name": "🏅・mading-bem-dan-ukm", "type": 0, "overwrites": ow_community_text},
                    {"key": "kreatif", "name": "🎨・musik-film-kreatif", "type": 0, "overwrites": ow_community_text},
                    {"key": "curhat", "name": "🌱・ruang-curhat-support", "type": 0, "overwrites": ow_community_text},
                ],
            },
            {
                "category": "✦ ━━ 🕹️ ZONA BOT PUBLIK ━━ ✦",
                "overwrites": ow_community_text,
                "channels": [
                    {"key": "bot_games", "name": "🎲・bot-games", "type": 0, "overwrites": ow_community_text, "topic": "Arena bermain bot publik gratis: OwO, Mudae, Dank Memer, Karuta, & Pokétwo!"},
                    {"key": "rank_level", "name": "📈・rank-level", "type": 0, "overwrites": ow_community_text, "topic": "Cek level keaktifan & notifikasi naik rank (Siap plug-and-play untuk Arcane / ProBot)!"},
                ],
            },
            {
                "category": "✦ ━━ 🔊 VOICE & TEMP ROOM ━━ ✦",
                "overwrites": ow_community_voice,
                "channels": [
                    {"key": "join_to_create", "name": "➕ Buat Room Voice", "type": 2, "overwrites": ow_community_voice},
                    {"key": "stage", "name": "🎙️・Auditorium Seminar", "type": 13, "overwrites": ow_community_stage},
                    {"key": "lofi_vc", "name": "🎵・Lo-Fi & Music Radio", "type": 2, "overwrites": ow_community_voice},
                    {"key": "pomodoro_vc", "name": "🍅・Pomodoro Silent Study", "type": 2, "overwrites": ow_community_voice},
                    {"key": "perpus_vc", "name": "📖・Perpustakaan 24 Jam", "type": 2, "overwrites": ow_community_voice},
                    {"key": "diskusi_vc1", "name": "💡・Meja Diskusi Kelompok 1", "type": 2, "overwrites": ow_gundar_text},
                    {"key": "diskusi_vc2", "name": "💡・Meja Diskusi Kelompok 2", "type": 2, "overwrites": ow_gundar_text},
                    {"key": "kantin_vc", "name": "☕・Meja Nongkrong Kantin", "type": 2, "overwrites": ow_community_voice},
                    {"key": "mabar_vc", "name": "🎮・Squad Mabar Casual", "type": 2, "overwrites": ow_community_voice},
                    {"key": "ranked_vc", "name": "⚔️・Ranked Party (5-Stack)", "type": 2, "overwrites": ow_community_voice, "user_limit": 5},
                    {"key": "afk_vc", "name": "💤・AFK / Tidur Malam", "type": 2, "overwrites": ow_community_voice},
                ],
            },
        ]

        channel_ids: dict[str, str] = {}
        for cat_pos, cat_block in enumerate(architecture):
            cat_name = cat_block["category"]
            if cat_name in existing_cats:
                cat_id = existing_cats[cat_name]["id"]
                api(client, "PATCH", f"/channels/{cat_id}", {"position": cat_pos, "permission_overwrites": cat_block["overwrites"]}, allow_error=True)
            else:
                cat_obj = api(
                    client,
                    "POST",
                    f"/guilds/{GUILD_ID}/channels",
                    {"name": cat_name, "type": 4, "position": cat_pos, "permission_overwrites": cat_block["overwrites"]},
                )
                cat_id = cat_obj["id"]
                print(f"[Category Created] {cat_name}")
                time.sleep(0.25)

            for ch_pos, ch_spec in enumerate(cat_block["channels"]):
                ch_name = ch_spec["name"]
                matched = existing_noncats.get(ch_name)
                if not matched and ch_spec["key"] == "stat_members":
                    matched = next((v for k, v in existing_noncats.items() if k.startswith("👥・Member")), None)

                if matched:
                    ch_id = matched["id"]
                    patch_payload = {
                        "parent_id": cat_id,
                        "name": ch_name,
                        "position": ch_pos,
                        "permission_overwrites": ch_spec["overwrites"],
                    }
                    if "topic" in ch_spec:
                        patch_payload["topic"] = ch_spec["topic"]
                    api(client, "PATCH", f"/channels/{ch_id}", patch_payload, allow_error=True)
                else:
                    payload = {
                        "name": ch_name,
                        "type": ch_spec["type"],
                        "parent_id": cat_id,
                        "position": ch_pos,
                        "permission_overwrites": ch_spec["overwrites"],
                    }
                    if "topic" in ch_spec:
                        payload["topic"] = ch_spec["topic"]
                    if "user_limit" in ch_spec:
                        payload["user_limit"] = ch_spec["user_limit"]
                    created_ch = api(client, "POST", f"/guilds/{GUILD_ID}/channels", payload)
                    ch_id = created_ch["id"]
                    print(f"  [Channel Created] {ch_name}")
                    time.sleep(0.25)

                channel_ids[ch_spec["key"]] = ch_id

        # ------------------------------------------------------------------
        # 4. REFRESH KEY CHANNEL EMBEDS SO ZERO VIP REFERENCES REMAIN!
        # ------------------------------------------------------------------
        def replace_recent_bot_embeds(cid: str, new_embed: dict, *, pin: bool = True):
            msgs = api(client, "GET", f"/channels/{cid}/messages?limit=5", allow_error=True) or []
            for m in msgs:
                if m.get("author", {}).get("bot"):
                    api(client, "DELETE", f"/channels/{cid}/messages/{m['id']}", allow_error=True)
                    time.sleep(0.2)
            posted = api(client, "POST", f"/channels/{cid}/messages", {"embeds": [new_embed]})
            if pin and posted.get("id"):
                pin_message(client, cid, posted["id"])

        replace_recent_bot_embeds(
            channel_ids["pilih_role"],
            {
                "title": "🎨 PILIH ROLE WARNA NAMA & NOTIFIKASI (100% GRATIS & SETARA)",
                "description": (
                    "Seluruh member terverifikasi bebas mengambil warna nama dan role notifikasi tanpa syarat berbayar!\n\n"
                    "**Cara Cepat via Bot Python (`< 1 detik`):**\n"
                    "• Warna Nama: `!warna <sakura | cyan | gold | violet | crimson | emerald | reset>`\n"
                    "• Radar Info: `!role <lomba | magang | belajar | mabar>`\n\n"
                    "🔌 *Channel ini juga sudah disiapkan plug-and-play untuk Reaction/Dropdown Role **Sapphire** atau **Carl-bot**.*"
                ),
                "color": COLOR_GOLD,
            },
        )

        replace_recent_bot_embeds(
            channel_ids["asisten_lokal"],
            {
                "title": "🤖 ASISTEN KAMPUS LOKAL (POWERED BY OLLAMA — GRATIS TANPA KUOTA)",
                "description": (
                    "Selamat datang di ruang tanya-jawab harian **Mahasiswa Gunadarma**!\n\n"
                    "Channel ini dilayani langsung oleh **Bot Asisten Lokal (Ollama)** yang terhubung ke dokumen panduan kampus (`knowledge_base/`):\n"
                    "• Ketik **`?tanya <pertanyaanmu>`** (atau mention bot) untuk bertanya seputar KRS, BAAK, V-Class, Studentsite, Lepkom, PI Semester 6, & Skripsi.\n"
                    "• Ketik **`?ringkas <teks pengumuman kampus>`** untuk merangkum informasi panjang dari web kampus menjadi poin-poin rapi.\n"
                    "• **100% Gratis & Setara** tanpa batasan tier VIP!"
                ),
                "color": COLOR_CYAN,
            },
        )

        replace_recent_bot_embeds(
            channel_ids["bot_games"],
            {
                "title": "🎲 ARENA BOT GAMES KOMUNITAS (PLUG-AND-PLAY)",
                "description": (
                    "Ruang khusus bermain mini-games bot publik populer agar tidak memenuhi channel diskusi utama!\n"
                    "• Siap digunakan bersama **OwO Bot**, **Mudae**, **Dank Memer**, **Karuta**, & **Pokétwo**.\n"
                    "• Cobain juga perintah instan bot kampus: `!meme` (meme random segar) & `!steam` (cek game gratis/diskon Steam hari ini)!"
                ),
                "color": COLOR_PRIMARY,
            },
        )

        replace_recent_bot_embeds(
            channel_ids["rank_level"],
            {
                "title": "📈 PAPAN RANK & LEVEL KEAKTIFAN SERVER",
                "description": (
                    "Channel khusus untuk mengecek kartu rank/level keaktifan member dan notifikasi *Level Up*!\n"
                    "🔌 *Siap diintegrasikan langsung (plug-and-play) dengan **Arcane Bot** atau **ProBot**.*"
                ),
                "color": COLOR_EMERALD,
            },
        )

        replace_recent_bot_embeds(
            channel_ids["tiket"],
            {
                "title": "🎫 PUSAT BANTUAN, MEDIA PARTNER & LAPORAN KOMUNITAS",
                "description": (
                    "mengalami kendala verifikasi NPM, ingin mengajukan kerja sama **Media Partner BEM/UKM/Event**, "
                    "atau melaporkan pelanggaran serius? Silakan hubungi pengurus atau laporkan di sini!"
                ),
                "color": COLOR_GOLD,
            },
        )

        replace_recent_bot_embeds(
            channel_ids["admin_cmd"],
            {
                "title": "👑 HERMES AI — SECURITY GUARD & SYSTEM MAINTAINER CONSOLE",
                "description": (
                    "Arsitektur **3-Layer Hybrid** aktif! Tugas rutin mahasiswa kini ditangani oleh:\n"
                    "1️⃣ **Layer 1 (`bot_core.py` — Pure Python `< 1s`)**: Verifikasi UI Modal NPM 8-digit & Tamu, Temp Voice `➕ Buat Room Voice`, Welcome/Goodbye, & Daily Meme/Steam.\n"
                    "2️⃣ **Layer 2 (`ollama_helper_bot.py` — Local Ollama)**: Filter Menfess Gundar, Peringkas Web Kampus, & FAQ Harian (0 token Gemini!).\n"
                    "3️⃣ **Layer 3 (`Hermes AI` — Ruang Ini)**: Fokus khusus menangani **Eskalasi Keamanan Berat** di <#"
                    + channel_ids["security_escalation"]
                    + "> serta **Pengembangan Sistem / Administrasi Tingkat Tinggi** atas perintah Owner (Mode Silent aktif: tanpa log berisik)."
                ),
                "color": COLOR_PRIMARY,
            },
        )

        manifest = {
            "guild_id": GUILD_ID,
            "campus_name": CAMPUS_NAME,
            "version": "4.0-three-layer-zero-vip",
            "updated_at": now_iso(),
            "roles": role_ids,
            "channels": channel_ids,
        }
        manifest_path = CONFIG_DIR / "server_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n📄 Manifest v4.0 saved to {manifest_path}")
        print("✅ V4.0 3-LAYER HYBRID (ZERO VIP) SERVER STRUCTURE DEPLOYED!")


if __name__ == "__main__":
    main()
