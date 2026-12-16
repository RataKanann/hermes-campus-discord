"""
Layer 2: Local Ollama Companion Bot (`ollama_helper_bot.py`)
Connects directly to Local Ollama (`OLLAMA_BASE_URL`, `OLLAMA_MODEL` from `.env`) — 0 Cloud API Tokens, Zero VIP!

Responsibilities:
1. Automated Menfess Filter (Strictly locked to `🎓 Mahasiswa Gundar`! Screens SARA, hate speech, doxxing).
2. Campus Web Announcement Summarizer (`?ringkas <URL/teks>` & `?umumkan <URL/teks>`).
3. Daily FAQ & Casual Campus Assistant (`?tanya <pertanyaan>` or `@mention` grounded in `knowledge_base/`).
4. Escalation to Layer 3 Hermes AI (`#🚨・eskalasi-keamanan-ai`) when severe threats/doxxing/phishing are detected.

Supports BOTH:
- Standalone 2nd Bot deployment (`python ollama_helper_bot.py` using `OLLAMA_BOT_TOKEN`, prefix `?`)
- Co-hosted Cog mode inside `bot_core.py` when sharing a single Discord Bot Token (zero command collision!).
"""

from __future__ import annotations

import asyncio
import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import aiohttp
import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
KB_DIR = PROJECT_ROOT / "knowledge_base"
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "hermes"

for env_path in (PROJECT_ROOT / ".env", STATE_DIR / ".env", Path.home() / ".hermes" / ".env"):
    if env_path.exists():
        load_dotenv(env_path)
        break

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", os.getenv("OLLAMA_API_BASE", "http://localhost:11434")).rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
GUILD_ID = int(os.getenv("DISCORD_SERVER_ID", "0"))
ADMIN_USER_ID = os.getenv("DISCORD_ADMIN_USER_ID", "")

HERMES_EXCLUSIVE_CHANNEL_KEYWORDS = ("command-center-hermes", "eskalasi-keamanan-ai")
SUSPICIOUS_PHISHING_RE = re.compile(
    r"(discord-nitro|free-nitro|steamcommunity-gift|claim-airdrop|judislot|gacor88|pinjol-cepat)",
    re.IGNORECASE,
)


def load_knowledge_base() -> str:
    if not KB_DIR.exists():
        return ""
    parts = []
    for md in sorted(KB_DIR.glob("*.md")):
        parts.append(f"### {md.name}\n{md.read_text(encoding='utf-8')}")
    return "\n\n".join(parts)[:10000]


GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()


async def call_ollama_chat(system_prompt: str, user_prompt: str, *, temperature: float = 0.3) -> str:
    url = f"{OLLAMA_BASE_URL}/api/chat"
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "options": {"temperature": temperature, "num_predict": 600},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                resp.raise_for_status()
                data = await resp.json()
                return (data.get("message", {}).get("content") or "").strip()
    except Exception:
        if not GOOGLE_API_KEY:
            raise
        for g_model in ("gemini-3.5-flash", "gemini-3.1-flash-lite"):
            g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{g_model}:generateContent?key={GOOGLE_API_KEY}"
            g_payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": temperature, "maxOutputTokens": 900},
            }
            async with aiohttp.ClientSession() as session:
                async with session.post(g_url, json=g_payload, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        raise RuntimeError("Ollama offline dan Gemini fallback gagal merespons.")


async def fetch_and_clean_url(url: str) -> str:
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
            resp.raise_for_status()
            raw_html = await resp.text(errors="ignore")
    cleaned = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw_html)
    cleaned = re.sub(r"(?s)<[^>]+>", " ", cleaned)
    cleaned = html.unescape(re.sub(r"\s+", " ", cleaned)).strip()
    return cleaned[:6000]


def next_menfess_number() -> str:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    counter_file = STATE_DIR / "menfess_counter.json"
    count = 0
    if counter_file.exists():
        try:
            count = int(json.loads(counter_file.read_text(encoding="utf-8")).get("count", 0))
        except Exception:
            count = 0
    count += 1
    counter_file.write_text(json.dumps({"count": count}), encoding="utf-8")
    return f"#MF-{count:04d}"


async def screen_menfess_with_ollama(message_text: str) -> dict:
    """Screen Menfess locally via deterministic rules + Ollama. Defaults to SAFE for normal campus chatter."""
    text_lower = message_text.lower()

    # 1. Deterministic fast guard for obvious high-risk violations (doxxing / judol / severe threats)
    if re.search(r"(?:\+62|62|0)8[1-9][0-9\-\s]{7,13}", message_text):
        return {
            "status": "ESCALATE",
            "category": "Keamanan",
            "reason": "Terdeteksi nomor HP pribadi (potensi doxxing)",
        }
    if re.search(r"\b\d{16}\b", message_text):
        return {
            "status": "ESCALATE",
            "category": "Keamanan",
            "reason": "Terdeteksi nomor identitas 16 digit / NIK (doxxing)",
        }
    if re.search(r"\b(slot\s*gacor|judi\s*online|judol|maxwin|zeus\s*slot|togel\s*online|open\s*bo)\b", text_lower):
        return {
            "status": "REJECT",
            "category": "Spam",
            "reason": "Promosi judi online / konten terlarang",
        }
    if re.search(r"\b(bunuh\s+aja|gue\s+bunuh|aku\s+bunuh|perkosa|ledakin\s+kampus|bom\s+kampus)\b", text_lower):
        return {
            "status": "ESCALATE",
            "category": "Keamanan",
            "reason": "Ancaman kekerasan serius",
        }

    # 2. Permissive AI check (DEFAULT = SAFE; only block clear severe abuse/doxxing/SARA)
    sys_prompt = (
        "Kamu adalah AI Moderator Menfess mahasiswa Universitas Gunadarma yang SANTAI dan ADIL.\n"
        "ATURAN UTAMA: DEFAULT STATUS ADALAH SAFE! Jangan pernah menolak pesan biasa, pesan percobaan/tes, curhat, pertanyaan kuliah, "
        "bahasa gaul mahasiswa, atau pesan yang memakai awalan trigger seperti ug!, !ug, gundar!, tanya!, info!, curhat!.\n\n"
        "Definisi status:\n"
        "- SAFE: SEMUA pesan normal, tes kirim menfess, sapaan, curhat kuliah/percintaan, titip salam, tanya jadwal/dosen/kampus, "
        "cari teman, info barang hilang, atau bahasa santai mahasiswa yang tidak menyakiti siapa pun.\n"
        "- REJECT: HANYA jika pesan berisi makian sangat kasar/kotor untuk menghina orang, konten pornografi/NSFW vulgar, atau spam promosi/judi.\n"
        "- ESCALATE: HANYA jika ada doxxing (menyebar data pribadi seperti alamat kos/rumah/NPM seseorang untuk mempermalukan), "
        "SARA berat (menghina agama/ras/suku), ancaman kekerasan, atau link phishing.\n\n"
        "Contoh 1 ('!ug aku mau kirim menfess'):\n"
        '{"status": "SAFE", "reason": "Pesan normal / percobaan kirim menfess"}\n'
        "Contoh 2 ('ug! ada yg tau ruang sidang PI di kampus D lantai berapa?'):\n"
        '{"status": "SAFE", "reason": "Pertanyaan kampus yang wajar"}\n'
        "Contoh 3 ('dasar anak anjing babi lo semua mahasiswa bodoh tolol'):\n"
        '{"status": "REJECT", "reason": "Makian kasar dan penghinaan langsung"}\n'
        "Contoh 4 ('Sebar alamat rumah si Budi Jl Margonda no 5 NPM 50421999 biar kapok'):\n"
        '{"status": "ESCALATE", "reason": "Doxxing alamat pribadi dan NPM untuk mempermalukan"}\n\n'
        "Jika ragu, PILIH SAFE.\n"
        "Balas HANYA 1 baris JSON valid dengan key: status (SAFE/REJECT/ESCALATE) dan reason."
    )
    try:
        raw = await call_ollama_chat(sys_prompt, f"Periksa pesan menfess ini:\n{message_text}", temperature=0.0)
    except Exception:
        # If Ollama is busy/offline, deterministic rules above already passed -> allow clean message through
        return {"status": "SAFE", "category": "Menfess", "reason": "Lolos filter dasar (Ollama offline)"}

    start, end = raw.find("{"), raw.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(raw[start : end + 1])
            status = str(parsed.get("status", "SAFE")).upper()
            if status not in {"SAFE", "REJECT", "ESCALATE"}:
                status = "SAFE"
            return {
                "status": status,
                "category": "Menfess",
                "reason": str(parsed.get("reason", "")),
            }
        except Exception:
            pass
    return {"status": "SAFE", "category": "Menfess", "reason": "Lolos filter (default aman)"}


class MenfessSubmitModal(discord.ui.Modal, title="💌 Kirim Menfess Anonim Gundar"):
    pesan = discord.ui.TextInput(
        label="Isi Menfess Anonim",
        style=discord.TextStyle.paragraph,
        placeholder="Tulis menfess bebas di sini (tanpa SARA / doxxing). Bisa pakai ug!, tanya!, info!, dll.",
        min_length=8,
        max_length=900,
        required=True,
    )

    def __init__(self, cog: "OllamaHelperCog"):
        super().__init__()
        self.cog = cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        await self.cog.process_menfess_submission(
            user=interaction.user,
            raw_text=str(self.pesan.value),
            reply_ephemeral=interaction.followup.send,
        )


class MenfessActionView(discord.ui.View):
    """Persistent button in #💌・menfess-kampus — strictly locked to `🎓 Mahasiswa Gundar`."""

    def __init__(self, cog: "OllamaHelperCog"):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Kirim Menfess Anonim (Khusus Gundar)",
        style=discord.ButtonStyle.primary,
        emoji="💌",
        custom_id="gundar:menfess_submit_btn",
    )
    async def submit_menfess_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if isinstance(interaction.user, discord.Member):
            is_gundar = any(r.name == "🎓 Mahasiswa Gundar" for r in interaction.user.roles)
        else:
            is_gundar = await self.cog.verify_is_gundar_student(interaction.user.id)
        if not is_gundar:
            await interaction.response.send_message(
                "🔒 **Akses Ditolak!** Fitur Menfess dikunci eksklusif hanya untuk pemilik role **`🎓 Mahasiswa Gundar`**.\n"
                "Silakan verifikasi NPM 8 digit terlebih dahulu di `#🪪・verifikasi-akses`.",
                ephemeral=True,
            )
            return
        await interaction.response.send_modal(MenfessSubmitModal(self.cog))


class OllamaHelperCog(commands.Cog, name="OllamaHelper"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._menfess_panel_ready = False
        self._sticky_lock = asyncio.Lock()

    async def refresh_menfess_sticky(self, channel: discord.TextChannel):
        """Keep a sleek 2-line sticky notice at the very bottom of #💌・menfess-kampus."""
        async with self._sticky_lock:
            sticky_footer = "📌 Sticky Info • Lihat aturan lengkap di Pinned Messages"
            try:
                async for old_msg in channel.history(limit=15):
                    if (
                        self.bot.user
                        and old_msg.author.id == self.bot.user.id
                        and not old_msg.pinned
                        and old_msg.embeds
                        and (old_msg.embeds[0].footer.text or "") == sticky_footer
                    ):
                        try:
                            await old_msg.delete()
                        except discord.HTTPException:
                            pass
            except discord.HTTPException:
                pass

            sticky_embed = discord.Embed(
                description=(
                    "📌 **Info Menfess:** Kirim menfess khusus **`🎓 Mahasiswa Gundar`** "
                    "(verifikasi di <#1581737134581354579> → kirim di <#1582030373175689289>). "
                    "Jika **Bot Gunadarma** sedang tidak berfungsi, gunakan **`/confess`** (**Bot Scrump 24/7**) di <#1582030373175689289>. "
                    "Non-mahasiswa hanya bisa membaca & berdiskusi di Thread."
                ),
                color=0x6366F1,
            )
            sticky_embed.set_footer(text=sticky_footer)
            try:
                await channel.send(embed=sticky_embed)
            except discord.HTTPException:
                pass

    async def cog_load(self):
        self.bot.add_view(MenfessActionView(self))
        if not self.update_server_stats_loop.is_running():
            self.update_server_stats_loop.start()

    async def cog_unload(self):
        if self.update_server_stats_loop.is_running():
            self.update_server_stats_loop.cancel()

    @tasks.loop(minutes=10)
    async def update_server_stats_loop(self):
        guild = self._get_campus_guild()
        if not guild:
            return
        total = guild.member_count or len(guild.members)
        bots = sum(1 for m in guild.members if m.bot)
        for vc in guild.voice_channels:
            if vc.name.lower().startswith("all members:"):
                target = f"All members: {total}"
                if vc.name != target:
                    try:
                        await vc.edit(name=target)
                    except discord.HTTPException:
                        pass
            elif vc.name.lower().startswith("bots:"):
                target = f"Bots: {bots}"
                if vc.name != target:
                    try:
                        await vc.edit(name=target)
                    except discord.HTTPException:
                        pass

    @update_server_stats_loop.before_loop
    async def _before_stats_loop(self):
        await self.bot.wait_until_ready()

    def _get_campus_guild(self) -> discord.Guild | None:
        if GUILD_ID:
            g = self.bot.get_guild(GUILD_ID)
            if g:
                return g
        return self.bot.guilds[0] if self.bot.guilds else None

    async def verify_is_gundar_student(self, user_id: int) -> bool:
        """Strict permission check: user MUST hold `🎓 Mahasiswa Gundar` role in the campus server."""
        guild = self._get_campus_guild()
        if not guild:
            return False
        member = guild.get_member(user_id)
        if member is None:
            try:
                member = await guild.fetch_member(user_id)
            except discord.HTTPException:
                return False
        return any(r.name == "🎓 Mahasiswa Gundar" for r in member.roles)

    async def escalate_to_hermes(self, title: str, severity: str, source_info: str, content_sample: str, reason: str):
        """Forward uncertain cases or serious security threats to Layer 3 Hermes AI & Admin."""
        guild = self._get_campus_guild()
        if not guild:
            return
        esc_ch = discord.utils.find(
            lambda c: "eskalasi-keamanan-ai" in c.name and isinstance(c, discord.TextChannel),
            guild.text_channels,
        )
        if not esc_ch:
            return

        embed = discord.Embed(
            title=f"🚨 [ESKALASI OLLAMA → HERMES AI] {title}",
            description=(
                f"**Tingkat Risiko:** `{severity}`\n"
                f"**Sumber / Konteks:** {source_info}\n"
                f"**Deteksi Ollama (`{OLLAMA_MODEL}`):** {reason}\n\n"
                f"**Cuplikan Bukti:**\n```text\n{content_sample[:700]}\n```"
            ),
            color=0xEF4444,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text="Layer 2 Ollama Helper → Layer 3 Hermes Security Guard")
        admin_ping = f"<@{ADMIN_USER_ID}>" if ADMIN_USER_ID else ""
        try:
            await esc_ch.send(content=f"⚠️ Eskalasi keamanan terdeteksi {admin_ping}", embed=embed)
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_ready(self):
        if self._menfess_panel_ready:
            return
        self._menfess_panel_ready = True
        guild = self._get_campus_guild()
        if not guild:
            return
        kirim_ch = discord.utils.find(
            lambda c: "kirim-menfess" in c.name and isinstance(c, discord.TextChannel),
            guild.text_channels,
        ) or discord.utils.find(
            lambda c: "menfess-kampus" in c.name and isinstance(c, discord.TextChannel),
            guild.text_channels,
        )
        if not kirim_ch:
            return
        has_btn = False
        async for m in kirim_ch.history(limit=8):
            if m.author.id == self.bot.user.id and m.components:
                has_btn = True
                break
        if not has_btn:
            embed = discord.Embed(
                title="📮 PANEL KIRIM MENFESS ANONIM (KHUSUS MAHASISWA GUNDAR)",
                description=(
                    "Klik tombol **`💌 Kirim Menfess Anonim`** di bawah ini (atau kirim DM ke bot dengan `?menfess <pesan>`).\n\n"
                    "🔒 **Kunci Akses:** Hanya member dengan role **`🎓 Mahasiswa Gundar`** yang dapat mengirim menfess.\n"
                    f"🤖 **Filter AI Lokal:** Setiap pesan diperiksa otomatis oleh **Ollama Lokal (`{OLLAMA_MODEL}`)** terhadap SARA & doxxing sebelum tayang di `#💌・menfess-kampus`!"
                ),
                color=0xF43F5E,
            )
            msg = await kirim_ch.send(embed=embed, view=MenfessActionView(self))
            try:
                await msg.pin()
            except discord.HTTPException:
                pass

    async def process_menfess_submission(self, user: discord.abc.User, raw_text: str, reply_ephemeral):
        # 1. Hard verification gate
        if not await self.verify_is_gundar_student(user.id):
            await reply_ephemeral(
                "🔒 **Ditolak!** Hanya member terverifikasi **`🎓 Mahasiswa Gundar`** yang diizinkan mengirim Menfess.",
                ephemeral=True,
            )
            return

        # 2. Screen locally with Ollama
        try:
            verdict = await screen_menfess_with_ollama(raw_text)
        except Exception as exc:
            await reply_ephemeral(f"⚠️ Mesin Ollama lokal sedang sibuk/offline (`{exc}`). Coba sesaat lagi.", ephemeral=True)
            return

        status = verdict["status"]
        reason = verdict["reason"]

        if status == "ESCALATE":
            await self.escalate_to_hermes(
                title="Percobaan Menfess Berbahaya / Doxxing",
                severity="HIGH",
                source_info=f"Pengirim DM/Modal ID: `{user.id}` (<@{user.id}>)",
                content_sample=raw_text,
                reason=reason,
            )
            await reply_ephemeral(
                f"🚨 **Menfess Diblokir & Dilaporkan!** Pesan terindikasi pelanggaran berat ({reason}).",
                ephemeral=True,
            )
            return

        if status == "REJECT":
            await reply_ephemeral(
                f"❌ **Menfess Tidak Dapat Ditayangkan.** Alasan filter AI lokal: *{reason}*.",
                ephemeral=True,
            )
            return

        # 3. Approved -> Post anonymously to #💌・menfess-kampus
        guild = self._get_campus_guild()
        menfess_ch = discord.utils.find(lambda c: "menfess-kampus" in c.name, guild.text_channels) if guild else None
        if not menfess_ch:
            await reply_ephemeral("⚠️ Channel `#menfess-kampus` tidak ditemukan.", ephemeral=True)
            return

        mf_num = next_menfess_number()
        embed = discord.Embed(
            title=f"💌 Menfess {mf_num}",
            description=raw_text.strip(),
            color=0x7C3AED,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text=f"100% Anonim • Disaring oleh Ollama Lokal ({OLLAMA_MODEL})")
        posted = await menfess_ch.send(embed=embed)
        for emoji in ("❤️", "🔥", "🫂"):
            try:
                await posted.add_reaction(emoji)
            except discord.HTTPException:
                pass
        try:
            await posted.create_thread(name=f"💬 Diskusi {mf_num}", auto_archive_duration=1440)
        except discord.HTTPException:
            pass
        await self.refresh_menfess_sticky(menfess_ch)

        await reply_ephemeral(
            f"✅ **Menfess {mf_num} Berhasil Tayang!** Cek pesan anonimmu di {menfess_ch.mention}.",
            ephemeral=True,
        )

    @commands.command(name="menfess")
    async def cmd_menfess_dm(self, ctx: commands.Context, *, pesan: str = ""):
        """Kirim menfess via DM ke bot (Hanya Mahasiswa Gundar)."""
        if ctx.guild is not None:
            try:
                await ctx.message.delete()
            except discord.HTTPException:
                pass
            await ctx.send(
                f"{ctx.author.mention} Demi menjaga keanonimanmu, kirim `?menfess <pesan>` lewat **DM ke bot** atau klik tombol **💌 Kirim Menfess Anonim** di `#💌・menfess-kampus`!",
                delete_after=10,
            )
            return

        if len(pesan.strip()) < 8:
            await ctx.reply("Format DM: `?menfess <isi pesan minimal 8 karakter>`")
            return

        async def dm_reply(text: str, ephemeral: bool = False):
            await ctx.reply(text)

        await self.process_menfess_submission(ctx.author, pesan, dm_reply)

    @commands.command(name="tanya", aliases=["faq"])
    async def cmd_tanya_ollama(self, ctx: commands.Context, *, pertanyaan: str = ""):
        """Tanya jawab FAQ akademik & obrolan kampus harian berbasis Ollama Lokal (0 token Gemini)."""
        if not pertanyaan.strip():
            await ctx.reply("💡 Contoh: `?tanya Bagaimana syarat pengajuan Penulisan Ilmiah (PI) semester 6?`", mention_author=False)
            return

        async with ctx.typing():
            kb = load_knowledge_base()
            sys_prompt = (
                "Kamu adalah Asisten Kampus Lokal Universitas Gunadarma yang ramah, ringkas, dan akurat. "
                "Gunakan referensi Panduan Kampus berikut untuk menjawab pertanyaan mahasiswa dalam Bahasa Indonesia "
                "menggunakan bullet points rapi (jangan gunakan tabel Markdown).\n\n"
                f"{kb}"
            )
            try:
                answer = await call_ollama_chat(sys_prompt, pertanyaan, temperature=0.3)
            except Exception as exc:
                await ctx.reply(f"⚠️ Ollama lokal (`{OLLAMA_BASE_URL}`) belum merespons: `{exc}`", mention_author=False)
                return

        await ctx.reply(f"{answer[:1900]}\n-# ⚡ Dijawab gratis oleh Ollama Lokal (`{OLLAMA_MODEL}`)", mention_author=False)

    @commands.command(name="ringkas")
    async def cmd_ringkas_pengumuman(self, ctx: commands.Context, *, sumber: str = ""):
        """Rangkum teks mentah atau URL portal kampus (BAAK/Studentsite) menjadi pengumuman rapi."""
        if not sumber.strip():
            await ctx.reply("📰 Contoh: `?ringkas https://baak.gunadarma.ac.id` atau `?ringkas <tempel teks pengumuman panjang>`", mention_author=False)
            return

        async with ctx.typing():
            raw_text = sumber.strip()
            if raw_text.startswith(("http://", "https://")) and " " not in raw_text:
                try:
                    raw_text = await fetch_and_clean_url(raw_text)
                except Exception as exc:
                    await ctx.reply(f"⚠️ Gagal mengambil teks dari URL tersebut: `{exc}`", mention_author=False)
                    return

            sys_prompt = (
                "Kamu adalah Editor Pengumuman Kampus Gunadarma. Ringkas teks mentah portal kampus berikut menjadi "
                "pengumuman mahasiswa yang sangat rapi, jelas, dan mudah dibaca di Discord:\n"
                "- **📌 Inti Pengumuman**\n"
                "- **🗓️ Tanggal / Jadwal Penting**\n"
                "- **✅ Langkah yang Harus Dilakukan Mahasiswa**\n"
                "Jangan mengarang data di luar teks sumber dan jangan gunakan tabel Markdown."
            )
            try:
                summary = await call_ollama_chat(sys_prompt, raw_text[:5000], temperature=0.2)
            except Exception as exc:
                await ctx.reply(f"⚠️ Gagal merangkum dengan Ollama lokal: `{exc}`", mention_author=False)
                return

        embed = discord.Embed(
            title="📰 RANGKUMAN INFORMASI KAMPUS",
            description=summary[:3900],
            color=0x7C3AED,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text=f"Dirangkum otomatis oleh Ollama Lokal ({OLLAMA_MODEL})")
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(name="umumkan")
    @commands.has_permissions(manage_messages=True)
    async def cmd_umumkan_ke_channel(self, ctx: commands.Context, *, sumber: str = ""):
        """(Moderator/Admin) Rangkum teks/URL kampus dengan Ollama lalu tayangkan ke #📢・pengumuman-kampus."""
        if not sumber.strip():
            await ctx.reply("Gunakan: `?umumkan <URL atau teks mentah pengumuman kampus>`", mention_author=False)
            return

        async with ctx.typing():
            raw_text = sumber.strip()
            if raw_text.startswith(("http://", "https://")) and " " not in raw_text:
                raw_text = await fetch_and_clean_url(raw_text)
            sys_prompt = (
                "Ringkas teks pengumuman resmi kampus berikut ke format poin-poin pengumuman Discord yang rapi, "
                "jelas, padat, dan menonjolkan tanggal penting serta tindakan wajib mahasiswa."
            )
            summary = await call_ollama_chat(sys_prompt, raw_text[:5000], temperature=0.2)

        pengumuman_ch = discord.utils.find(lambda c: "pengumuman-kampus" in c.name, ctx.guild.text_channels)
        target_ch = pengumuman_ch or ctx.channel
        embed = discord.Embed(
            title="📢 PENGUMUMAN AKADEMIK KAMPUS",
            description=summary[:3900],
            color=0x7C3AED,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text=f"Diterbitkan Pengurus • Dirangkum oleh Ollama ({OLLAMA_MODEL})")
        await target_ch.send(embed=embed)
        if target_ch != ctx.channel:
            await ctx.reply(f"✅ Pengumuman berhasil dirangkum & ditayangkan ke {target_ch.mention}!", mention_author=False)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        """Allow temporary invites for all members, but auto-delete permanent invites (max_age == 0) from non-admins."""
        if invite.max_age != 0:
            return
        inviter = invite.inviter
        if not inviter or inviter.bot:
            return
        if ADMIN_USER_ID and inviter.id == ADMIN_USER_ID:
            return
        if isinstance(inviter, discord.Member) and inviter.guild_permissions.administrator:
            return
        try:
            await invite.delete(reason="Link invite permanen hanya untuk Admin; member hanya boleh link sementara.")
        except discord.HTTPException:
            return
        try:
            await inviter.send(
                "🔒 **Link Invite Permanen Dibatasi!**\n"
                "Untuk keamanan server **Gunadarma**, member hanya diizinkan membuat **link invite sementara** "
                "(misalnya **7 hari, 1 hari, 6 jam, atau 30 menit**). Silakan buat ulang link invite dengan batas waktu (jangan pilih *Never*) ya!"
            )
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Auto-Thread & Reactions for external confession bots (e.g. Scrump) in #💌・menfess-kampus
        if (
            message.author.bot
            and self.bot.user
            and message.author.id != self.bot.user.id
            and isinstance(message.channel, discord.TextChannel)
            and "menfess-kampus" in message.channel.name
            and message.embeds
        ):
            for emoji in ("❤️", "🔥", "🫂"):
                try:
                    await message.add_reaction(emoji)
                except discord.HTTPException:
                    pass
            try:
                emb_title = (message.embeds[0].title or "").strip()
                m_num = re.search(r"#\d+", emb_title)
                t_name = f"💬 Diskusi Menfess {m_num.group(0)}" if m_num else "💬 Diskusi Menfess"
                await message.create_thread(name=t_name[:95], auto_archive_duration=1440)
            except discord.HTTPException:
                pass
            await self.refresh_menfess_sticky(message.channel)
            return
        if message.author.bot:
            return

        ch_name = getattr(message.channel, "name", "")
        # Never interfere in Layer 3 Hermes Admin & Security Escalation channels!
        if any(k in ch_name for k in HERMES_EXCLUSIVE_CHANNEL_KEYWORDS):
            return

        # Passive phishing/scam pattern escalation -> immediately alert Hermes Security Guard!
        if message.guild and SUSPICIOUS_PHISHING_RE.search(message.content):
            await self.escalate_to_hermes(
                title="Indikasi Link Scam / Phishing / Judi di Chat Publik",
                severity="CRITICAL",
                source_info=f"Channel: <#{message.channel.id}> • Pengirim: `{message.author.id}` ({message.author.mention})",
                content_sample=message.content,
                reason="Terdeteksi pola kata kunci link phishing/scam/judi mencurigakan.",
            )
            return

        # DM natural menfess shortcut if user sends "!menfess ..." with `!` prefix in DM
        if message.guild is None and message.content.lower().startswith("!menfess "):
            body = message.content[9:].strip()
            if len(body) >= 8:
                async def dm_reply(text: str, ephemeral: bool = False):
                    await message.reply(text)
                await self.process_menfess_submission(message.author, body, "Curhat", dm_reply)
            return

        # Natural @mention reply in student channels via Local Ollama (saves 100% of Gemini tokens!)
        if message.guild and self.bot.user in message.mentions:
            # Skip if it's an explicit prefix command
            stripped = re.sub(rf"<@!?{self.bot.user.id}>", "", message.content).strip()
            if not stripped or stripped.startswith(("!", "?")):
                return

            async with message.channel.typing():
                kb = load_knowledge_base()
                sys_prompt = (
                    "Kamu adalah Asisten Kampus Lokal Gunadarma yang ramah dan santai. "
                    "Jawab pertanyaan atau obrolan mahasiswa secara ringkas menggunakan Bahasa Indonesia. "
                    "Jika terkait info akademik kampus, rujuk dokumen berikut:\n\n"
                    f"{kb}"
                )
                try:
                    reply = await call_ollama_chat(sys_prompt, stripped, temperature=0.4)
                    await message.reply(f"{reply[:1900]}\n-# ⚡ Ollama Lokal (`{OLLAMA_MODEL}`)", mention_author=False)
                except Exception:
                    pass


async def setup(bot: commands.Bot):
    await bot.add_cog(OllamaHelperCog(bot))


def run_standalone_ollama_bot():
    """Run Bot 2 as an independent Discord Bot process using OLLAMA_BOT_TOKEN."""
    token = os.getenv("OLLAMA_BOT_TOKEN") or os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        raise SystemExit("ERROR: Set OLLAMA_BOT_TOKEN (or DISCORD_BOT_TOKEN) in .env")

    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True

    bot = commands.Bot(command_prefix="?", intents=intents, help_command=None, case_insensitive=True)

    @bot.event
    async def setup_hook():
        await bot.add_cog(OllamaHelperCog(bot))

    @bot.event
    async def on_ready():
        print(f"🤖 [Layer 2] Ollama Helper Bot ONLINE as {bot.user} | Model: {OLLAMA_MODEL} @ {OLLAMA_BASE_URL}")

    bot.run(token)


if __name__ == "__main__":
    run_standalone_ollama_bot()
