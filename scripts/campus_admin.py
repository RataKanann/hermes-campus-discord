"""
Layer 3 Hermes Administrator & Security Enforcement CLI (`scripts/campus_admin.py`)
Strictly locked to DISCORD_ADMIN_USER_ID (Zero-VIP Edition).
Used by Hermes AI for:
- High-level security enforcement (`moderate`: timeout, untimeout, kick, ban, purge)
- Server structure & channel maintenance (`create-channel`, `edit-channel`, `lock-channel`, `delete-channel`)
- Role management (`role`: create, assign, remove) & Embed broadcasting (`send-embed`)
- Live server health metrics (`stats`)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
MANIFEST_PATH = CONFIG_DIR / "server_manifest.json"

for env_path in (
    PROJECT_ROOT / ".env",
    Path(os.environ.get("LOCALAPPDATA", "")) / "hermes" / ".env",
    Path.home() / ".hermes" / ".env",
):
    if env_path.exists():
        load_dotenv(env_path)
        break

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = os.getenv("DISCORD_SERVER_ID")
ADMIN_USER_ID = str(os.getenv("DISCORD_ADMIN_USER_ID", "")).strip()
BASE_URL = "https://discord.com/api/v10"
HEADERS = {"Authorization": f"Bot {TOKEN}", "Content-Type": "application/json"}

PERM_VIEW_CHANNEL = 1 << 10
PERM_SEND_MESSAGES = 1 << 11
PERM_READ_HISTORY = 1 << 16
PERM_CONNECT = 1 << 20
PERM_SPEAK = 1 << 21

COLOR_MAP = {
    "purple": 0x7C3AED, "ungu": 0x7C3AED,
    "gold": 0xF59E0B, "emas": 0xF59E0B,
    "green": 0x10B981, "hijau": 0x10B981,
    "red": 0xEF4444, "merah": 0xEF4444,
    "blue": 0x3B82F6, "biru": 0x3B82F6,
    "cyan": 0x06B6D4, "pink": 0xEC4899,
}


def enforce_admin(caller_id: str):
    cleaned = str(caller_id).strip().strip("<@!>")
    if not ADMIN_USER_ID or cleaned != ADMIN_USER_ID:
        print(json.dumps({"ok": False, "error": f"ACCESS DENIED: Caller {cleaned} bukan DISCORD_ADMIN_USER_ID."}))
        sys.exit(1)


def api(method: str, path: str, json_data=None):
    with httpx.Client(timeout=30.0) as client:
        resp = client.request(method, f"{BASE_URL}{path}", headers=HEADERS, json=json_data)
        if resp.status_code == 429:
            time.sleep(float(resp.json().get("retry_after", 1.5)) + 0.35)
            resp = client.request(method, f"{BASE_URL}{path}", headers=HEADERS, json=json_data)
        resp.raise_for_status()
        return resp.json() if resp.text and resp.status_code != 204 else {}


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {"roles": {}, "channels": {}}


def resolve_channel_id(identifier: str) -> str:
    cleaned = identifier.strip().strip("<#>")
    if cleaned.isdigit():
        return cleaned
    chs = api("GET", f"/guilds/{GUILD_ID}/channels")
    low = cleaned.lower()
    for c in chs:
        if low == c["name"].lower() or low in c["name"].lower():
            return c["id"]
    raise ValueError(f"Channel '{identifier}' tidak ditemukan.")


def resolve_role_id(identifier: str) -> tuple[str, str]:
    cleaned = identifier.strip().strip("<@&>")
    roles = api("GET", f"/guilds/{GUILD_ID}/roles")
    if cleaned.isdigit():
        for r in roles:
            if r["id"] == cleaned:
                return r["id"], r["name"]
    low = cleaned.lower()
    for r in roles:
        if low == r["name"].lower() or low in r["name"].lower():
            return r["id"], r["name"]
    raise ValueError(f"Role '{identifier}' tidak ditemukan.")


def log_security_audit(action_title: str, detail: str):
    try:
        manifest = load_manifest()
        esc_ch = manifest.get("channels", {}).get("security_escalation")
        if esc_ch:
            api(
                "POST",
                f"/channels/{esc_ch}/messages",
                {
                    "embeds": [
                        {
                            "title": f"🛡️ Hermes Audit • {action_title}",
                            "description": detail,
                            "color": 0x7C3AED,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        }
                    ]
                },
            )
    except Exception:
        pass


def parse_color(val: str) -> int:
    v = val.strip().lower()
    if v in COLOR_MAP:
        return COLOR_MAP[v]
    if v.startswith("#"):
        return int(v[1:], 16)
    if v.startswith("0x"):
        return int(v, 16)
    return 0x7C3AED


def cmd_create_channel(args):
    enforce_admin(args.caller_id)
    chs = api("GET", f"/guilds/{GUILD_ID}/channels")
    roles = {r["name"]: r["id"] for r in api("GET", f"/guilds/{GUILD_ID}/roles")}
    everyone_id = roles.get("@everyone", GUILD_ID)
    gundar_id = roles.get("🎓 Mahasiswa Gundar")
    publik_id = roles.get("🌐 Publik / Tamu")
    admin_role_id = roles.get("👑 Rektorat / Admin")

    type_map = {"text": 0, "voice": 2, "category": 4, "news": 5, "stage": 13, "forum": 15}
    ch_type = type_map.get(args.type.lower(), 0)

    parent_id = None
    if args.category and ch_type != 4:
        cat_low = args.category.lower()
        for c in chs:
            if c["type"] == 4 and cat_low in c["name"].lower():
                parent_id = c["id"]
                break

    overwrites = []
    access = args.access.lower()
    allow_rw = str(PERM_VIEW_CHANNEL | PERM_SEND_MESSAGES | PERM_READ_HISTORY | PERM_CONNECT | PERM_SPEAK)
    if access == "admin" and admin_role_id:
        overwrites = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": admin_role_id, "type": 0, "allow": allow_rw},
        ]
    elif access == "gundar" and gundar_id:
        overwrites = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": allow_rw},
        ]
        if publik_id:
            overwrites.append({"id": publik_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)})
    elif access == "community" and gundar_id:
        overwrites = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": allow_rw},
        ]
        if publik_id:
            overwrites.append({"id": publik_id, "type": 0, "allow": allow_rw})
    elif access == "readonly" and gundar_id:
        overwrites = [
            {"id": everyone_id, "type": 0, "deny": str(PERM_VIEW_CHANNEL)},
            {"id": gundar_id, "type": 0, "allow": str(PERM_VIEW_CHANNEL | PERM_READ_HISTORY), "deny": str(PERM_SEND_MESSAGES)},
        ]

    payload = {"name": args.name, "type": ch_type}
    if parent_id:
        payload["parent_id"] = parent_id
    if args.topic and ch_type in (0, 5, 15):
        payload["topic"] = args.topic
    if overwrites:
        payload["permission_overwrites"] = overwrites

    created = api("POST", f"/guilds/{GUILD_ID}/channels", payload)
    log_security_audit("Channel Created", f"Channel <#{created['id']}> (`{created['name']}`) dibuat.")
    print(json.dumps({"ok": True, "channel_id": created["id"], "name": created["name"]}, ensure_ascii=False))


def cmd_edit_channel(args):
    enforce_admin(args.caller_id)
    cid = resolve_channel_id(args.channel)
    payload = {}
    if args.new_name:
        payload["name"] = args.new_name
    if args.topic is not None:
        payload["topic"] = args.topic
    if args.slowmode is not None:
        payload["rate_limit_per_user"] = args.slowmode
    updated = api("PATCH", f"/channels/{cid}", payload)
    log_security_audit("Channel Edited", f"Channel <#{cid}> diperbarui.")
    print(json.dumps({"ok": True, "channel_id": cid, "name": updated.get("name")}, ensure_ascii=False))


def cmd_lock_channel(args):
    enforce_admin(args.caller_id)
    cid = resolve_channel_id(args.channel)
    roles = {r["name"]: r["id"] for r in api("GET", f"/guilds/{GUILD_ID}/roles")}
    for r_key in ("🎓 Mahasiswa Gundar", "🌐 Publik / Tamu"):
        rid = roles.get(r_key)
        if not rid:
            continue
        if args.state == "lock":
            api("PUT", f"/channels/{cid}/permissions/{rid}", {"type": 0, "allow": str(PERM_VIEW_CHANNEL | PERM_READ_HISTORY), "deny": str(PERM_SEND_MESSAGES)})
        else:
            api("PUT", f"/channels/{cid}/permissions/{rid}", {"type": 0, "allow": str(PERM_VIEW_CHANNEL | PERM_READ_HISTORY | PERM_SEND_MESSAGES), "deny": "0"})
    log_security_audit("Channel Lockdown", f"Channel <#{cid}> diatur ke: **{args.state.upper()}**")
    print(json.dumps({"ok": True, "channel_id": cid, "state": args.state}))


def cmd_delete_channel(args):
    enforce_admin(args.caller_id)
    cid = resolve_channel_id(args.channel)
    deleted = api("DELETE", f"/channels/{cid}")
    log_security_audit("Channel Deleted", f"Channel `{deleted.get('name', cid)}` dihapus.")
    print(json.dumps({"ok": True, "deleted_channel_id": cid}))


def cmd_role_manage(args):
    enforce_admin(args.caller_id)
    uid = args.user_id.strip().strip("<@!>")
    if args.action == "create":
        created = api("POST", f"/guilds/{GUILD_ID}/roles", {"name": args.role, "color": parse_color(args.color), "hoist": args.hoist, "mentionable": True})
        log_security_audit("Role Created", f"Role **{created['name']}** dibuat.")
        print(json.dumps({"ok": True, "role_id": created["id"], "name": created["name"]}, ensure_ascii=False))
        return

    rid, rname = resolve_role_id(args.role)
    if args.action == "assign":
        api("PUT", f"/guilds/{GUILD_ID}/members/{uid}/roles/{rid}")
        log_security_audit("Role Assigned", f"Role **{rname}** diberikan ke <@{uid}>.")
    elif args.action == "remove":
        api("DELETE", f"/guilds/{GUILD_ID}/members/{uid}/roles/{rid}")
        log_security_audit("Role Removed", f"Role **{rname}** dicabut dari <@{uid}>.")
    print(json.dumps({"ok": True, "action": args.action, "user_id": uid, "role": rname}, ensure_ascii=False))


def cmd_send_embed(args):
    enforce_admin(args.caller_id)
    cid = resolve_channel_id(args.channel)
    embed = {
        "title": args.title,
        "description": args.description.replace("\\n", "\n"),
        "color": parse_color(args.color),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if args.footer:
        embed["footer"] = {"text": args.footer}
    payload = {"embeds": [embed]}
    if args.content:
        payload["content"] = args.content
    msg = api("POST", f"/channels/{cid}/messages", payload)
    if args.pin and msg.get("id"):
        api("PUT", f"/channels/{cid}/pins/{msg['id']}")
    print(json.dumps({"ok": True, "channel_id": cid, "message_id": msg.get("id")}))


def cmd_moderate(args):
    enforce_admin(args.caller_id)
    if args.action == "purge":
        cid = resolve_channel_id(args.channel)
        limit = min(max(args.count, 2), 50)
        msgs = api("GET", f"/channels/{cid}/messages?limit={limit}")
        ids = [m["id"] for m in msgs]
        if len(ids) >= 2:
            api("POST", f"/channels/{cid}/messages/bulk-delete", {"messages": ids})
        elif len(ids) == 1:
            api("DELETE", f"/channels/{cid}/messages/{ids[0]}")
        log_security_audit("Messages Purged", f"Menghapus {len(ids)} pesan di <#{cid}>.")
        print(json.dumps({"ok": True, "purged": len(ids), "channel_id": cid}))
        return

    uid = args.user_id.strip().strip("<@!>")
    if args.action == "timeout":
        until = (datetime.now(timezone.utc) + timedelta(minutes=args.minutes)).isoformat()
        api("PATCH", f"/guilds/{GUILD_ID}/members/{uid}", {"communication_disabled_until": until})
        log_security_audit("Security Timeout", f"<@{uid}> di-timeout {args.minutes}m. Alasan: {args.reason}")
    elif args.action == "untimeout":
        api("PATCH", f"/guilds/{GUILD_ID}/members/{uid}", {"communication_disabled_until": None})
    elif args.action == "kick":
        api("DELETE", f"/guilds/{GUILD_ID}/members/{uid}")
        log_security_audit("Security Kick", f"<@{uid}> dikeluarkan. Alasan: {args.reason}")
    elif args.action == "ban":
        api("PUT", f"/guilds/{GUILD_ID}/bans/{uid}", {"delete_message_seconds": 86400})
        log_security_audit("Security Ban", f"<@{uid}> di-ban. Alasan: {args.reason}")
    print(json.dumps({"ok": True, "action": args.action, "user_id": uid}))


def cmd_stats(args):
    enforce_admin(args.caller_id)
    guild = api("GET", f"/guilds/{GUILD_ID}?with_counts=true")
    chs = api("GET", f"/guilds/{GUILD_ID}/channels")
    roles = api("GET", f"/guilds/{GUILD_ID}/roles")
    print(
        json.dumps(
            {
                "ok": True,
                "guild_name": guild.get("name"),
                "approximate_members": guild.get("approximate_member_count"),
                "approximate_online": guild.get("approximate_presence_count"),
                "total_channels": len(chs),
                "total_roles": len(roles),
                "architecture": "3-Layer Hybrid (Pure Python + Local Ollama + Hermes Brain) • Zero VIP",
            },
            ensure_ascii=False,
        )
    )


def main():
    parser = argparse.ArgumentParser(description="Layer 3 Hermes Admin & Security CLI (Zero-VIP)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cc = sub.add_parser("create-channel")
    p_cc.add_argument("--caller-id", required=True)
    p_cc.add_argument("--name", required=True)
    p_cc.add_argument("--type", default="text", choices=["text", "voice", "category", "news", "stage", "forum"])
    p_cc.add_argument("--category", default="")
    p_cc.add_argument("--topic", default="")
    p_cc.add_argument("--access", default="community", choices=["public", "gundar", "community", "readonly", "admin"])
    p_cc.set_defaults(func=cmd_create_channel)

    p_ec = sub.add_parser("edit-channel")
    p_ec.add_argument("--caller-id", required=True)
    p_ec.add_argument("--channel", required=True)
    p_ec.add_argument("--new-name", default="")
    p_ec.add_argument("--topic", default=None)
    p_ec.add_argument("--slowmode", type=int, default=None)
    p_ec.set_defaults(func=cmd_edit_channel)

    p_lc = sub.add_parser("lock-channel")
    p_lc.add_argument("--caller-id", required=True)
    p_lc.add_argument("--channel", required=True)
    p_lc.add_argument("--state", required=True, choices=["lock", "unlock"])
    p_lc.set_defaults(func=cmd_lock_channel)

    p_dc = sub.add_parser("delete-channel")
    p_dc.add_argument("--caller-id", required=True)
    p_dc.add_argument("--channel", required=True)
    p_dc.set_defaults(func=cmd_delete_channel)

    p_rm = sub.add_parser("role")
    p_rm.add_argument("--caller-id", required=True)
    p_rm.add_argument("--action", required=True, choices=["create", "assign", "remove"])
    p_rm.add_argument("--role", required=True)
    p_rm.add_argument("--user-id", default="")
    p_rm.add_argument("--color", default="purple")
    p_rm.add_argument("--hoist", action="store_true")
    p_rm.set_defaults(func=cmd_role_manage)

    p_se = sub.add_parser("send-embed")
    p_se.add_argument("--caller-id", required=True)
    p_se.add_argument("--channel", required=True)
    p_se.add_argument("--title", required=True)
    p_se.add_argument("--description", required=True)
    p_se.add_argument("--color", default="purple")
    p_se.add_argument("--footer", default="Pengumuman Resmi Pengurus Kampus")
    p_se.add_argument("--content", default="")
    p_se.add_argument("--pin", action="store_true")
    p_se.set_defaults(func=cmd_send_embed)

    p_mod = sub.add_parser("moderate")
    p_mod.add_argument("--caller-id", required=True)
    p_mod.add_argument("--action", required=True, choices=["timeout", "untimeout", "kick", "ban", "purge"])
    p_mod.add_argument("--user-id", default="")
    p_mod.add_argument("--channel", default="")
    p_mod.add_argument("--minutes", type=int, default=60)
    p_mod.add_argument("--count", type=int, default=10)
    p_mod.add_argument("--reason", default="Pelanggaran keamanan berat")
    p_mod.set_defaults(func=cmd_moderate)

    p_st = sub.add_parser("stats")
    p_st.add_argument("--caller-id", required=True)
    p_st.set_defaults(func=cmd_stats)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
