"""
Campus Bot Core (`bot_core.py`)
Streamlined launcher focusing strictly on:
1. Informasi Kampus (FAQ & Ringkasan Pengumuman via Ollama Lokal `ollama_helper_bot.py`)
2. Menfess Kampus Anonim (Filter AI Lokal + Panel `#💌・menfess-kampus`)
3. Penjaga Server / Eskalasi Keamanan ke Hermes AI (`#🚨・eskalasi-keamanan-ai`)
"""

from __future__ import annotations

import asyncio
import atexit
import os
import signal
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import discord
from discord.ext import commands
from dotenv import load_dotenv

from scripts.bot_status import set_bot_status
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "hermes"

for env_path in (PROJECT_ROOT / ".env", STATE_DIR / ".env", Path.home() / ".hermes" / ".env"):
    if env_path.exists():
        load_dotenv(env_path)
        break

CORE_TOKEN = os.getenv("CAMPUS_BOT_TOKEN") or os.getenv("DISCORD_BOT_TOKEN")
HERMES_EXCLUSIVE_CHANNELS = ("command-center-hermes", "eskalasi-keamanan-ai")


class CampusCoreBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix=("?", "!"),
            intents=intents,
            help_command=None,
            case_insensitive=True,
        )

    async def setup_hook(self):
        await self.load_extension("ollama_helper_bot")
        print("  [Loaded] ollama_helper_bot (Info Kampus + Menfess + Security Escalation)")

    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        ch_name = getattr(message.channel, "name", "")
        if any(k in ch_name for k in HERMES_EXCLUSIVE_CHANNELS):
            return
        await self.process_commands(message)

    async def on_ready(self):
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="Keamanan & Info Kampus • ?bantuan",
        )
        await self.change_presence(status=discord.Status.online, activity=activity)
        if not getattr(self, "_announced_online", False):
            self._announced_online = True
            await asyncio.to_thread(set_bot_status, "online")
        print(f"🛡️ [ONLINE] Campus Guard & Info Bot ready as {self.user} (Latency: {round(self.latency * 1000)}ms)")


bot = CampusCoreBot()


@bot.command(name="bantuan", aliases=["menu", "help"])
async def cmd_bantuan(ctx: commands.Context):
    embed = discord.Embed(
        title="🛡️ PANDUAN BOT PENJAGA & INFORMASI KAMPUS",
        description="Bot ini berfokus pada **Keamanan Server**, **Informasi Kampus**, dan **Menfess Anonim**:",
        color=0x7C3AED,
    )
    embed.add_field(
        name="📚 Informasi Kampus (Ollama Lokal)",
        value=(
            "• `?tanya <pertanyaan>` (atau `@mention` bot) — Tanya FAQ akademik & info kampus\n"
            "• `?ringkas <URL/teks>` — Rangkum pengumuman panjang web kampus\n"
            "• `?umumkan <URL/teks>` — *(Admin/Mod)* Rangkum & kirim ke `#📢・pengumuman-kampus`"
        ),
        inline=False,
    )
    embed.add_field(
        name="💌 Menfess Anonim",
        value="• Klik tombol di `#💌・menfess-kampus` atau kirim DM `?menfess <pesan>`",
        inline=False,
    )
    embed.set_footer(text="Keamanan berat & sistem ditangani oleh Hermes AI.")
    await ctx.reply(embed=embed, mention_author=False)


def _announce_offline_once():
    if not getattr(_announce_offline_once, "_done", False):
        _announce_offline_once._done = True
        set_bot_status("offline")


if __name__ == "__main__":
    if not CORE_TOKEN:
        raise SystemExit("ERROR: DISCORD_BOT_TOKEN or CAMPUS_BOT_TOKEN must be set in .env")
    atexit.register(_announce_offline_once)
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, lambda *_: (_announce_offline_once(), sys.exit(0)))
        except Exception:
            pass
    try:
        bot.run(CORE_TOKEN)
    finally:
        _announce_offline_once()
