"""
Short Online / Offline status announcer in `#📢・pengumuman-kampus`.
Automatically deletes the previous status message before posting the new one.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "hermes"

for env_path in (PROJECT_ROOT / ".env", STATE_DIR / ".env", Path.home() / ".hermes" / ".env"):
    if env_path.exists():
        load_dotenv(env_path, override=False)

STATUS_CHANNEL_ID = os.getenv("STATUS_CHANNEL_ID", "1581737143108108308")
STATUS_FILE = STATE_DIR / "bot_status_msg.json"


def set_bot_status(status: str) -> None:
    token = (os.getenv("CAMPUS_BOT_TOKEN") or os.getenv("DISCORD_BOT_TOKEN") or "").strip()
    if not token:
        return
    headers = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}

    # 1. Delete previous online/offline status message if tracked
    if STATUS_FILE.exists():
        try:
            old_id = json.loads(STATUS_FILE.read_text(encoding="utf-8")).get("msg_id")
            if old_id:
                httpx.delete(
                    f"https://discord.com/api/v10/channels/{STATUS_CHANNEL_ID}/messages/{old_id}",
                    headers=headers,
                    timeout=8,
                )
        except Exception:
            pass

    # 2. Post short status message (tagging @everyone)
    if status == "online":
        content = (
            "@everyone 🟢 **Bot Gunadarma & Verifikasi OTP sekarang ONLINE!** "
            "(Menfess tombol, Info Kampus & Verifikasi Email aktif kembali)."
        )
    else:
        content = (
            "@everyone 🔴 **Bot Gunadarma & Verifikasi OTP sedang OFFLINE sementara.** "
            "(Menfess cadangan 24/7 tetap bisa pakai `/confess` dari **Bot Scrump** di <#1582030373175689289>)."
        )

    try:
        r = httpx.post(
            f"https://discord.com/api/v10/channels/{STATUS_CHANNEL_ID}/messages",
            headers=headers,
            json={"content": content, "allowed_mentions": {"parse": ["everyone"]}},
            timeout=8,
        )
        if r.status_code < 300:
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            STATUS_FILE.write_text(
                json.dumps({"msg_id": r.json()["id"], "status": status}),
                encoding="utf-8",
            )
    except Exception:
        pass


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "online").lower()
    set_bot_status("online" if arg == "online" else "offline")
