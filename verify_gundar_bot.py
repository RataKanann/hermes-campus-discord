"""
Gunadarma Email OTP Verification Bot (`verify_gundar_bot.py`)
Standalone pure-Python Discord bot that verifies active Gunadarma Students & Lecturers
by sending a 6-digit OTP to their official Gunadarma email:
  - `@student.gunadarma.ac.id` -> grants `🎓 Mahasiswa Gundar`
  - `@staff.gunadarma.ac.id` or `@gunadarma.ac.id` -> grants `🏫 Dosen / Staff Gundar`

Requires in `.env`:
  VERIFY_BOT_TOKEN=... (or DISCORD_BOT_TOKEN)
  SMTP_EMAIL=your_sender_gmail@gmail.com
  SMTP_APP_PASSWORD=your_16_char_gmail_app_password
"""

from __future__ import annotations

import asyncio
import os
import re
import secrets
import smtplib
import time
from email.message import EmailMessage
from pathlib import Path

import discord
import httpx
from aiohttp import web
from discord.ext import commands
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "hermes"

for env_path in (PROJECT_ROOT / ".env", STATE_DIR / ".env", Path.home() / ".hermes" / ".env"):
    if env_path.exists():
        load_dotenv(env_path)
        break

TOKEN = os.getenv("VERIFY_BOT_TOKEN") or os.getenv("DISCORD_BOT_TOKEN")
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
BREVO_SENDER_EMAIL = os.getenv("BREVO_SENDER_EMAIL", "rafihibatullah2@gmail.com").strip()
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL", "Verifikasi Gunadarma <onboarding@resend.dev>").strip()
SMTP_EMAIL = os.getenv("SMTP_EMAIL", "").strip()
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD", "").strip()

STUDENT_DOMAIN = "@student.gunadarma.ac.id"
STAFF_DOMAINS = ("@staff.gunadarma.ac.id", "@gunadarma.ac.id")
EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

# In-memory OTP store: user_id -> {code, email, role_name, nickname, expires_at}
PENDING_OTPS: dict[int, dict] = {}
OTP_TTL_SECONDS = 300


def classify_gundar_email(email: str) -> tuple[bool, str]:
    e = email.strip().lower()
    if not EMAIL_RE.fullmatch(e):
        return False, ""
    if e.endswith(STUDENT_DOMAIN):
        return True, "🎓 Mahasiswa Gundar"
    if any(e.endswith(d) for d in STAFF_DOMAINS):
        return True, "🏫 Dosen / Staff Gundar"
    return False, ""


def send_otp_email(to_email: str, otp_code: str, nama: str):
    if BREVO_API_KEY:
        resp = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": BREVO_API_KEY,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "sender": {"name": "Verifikasi Kampus Gunadarma", "email": BREVO_SENDER_EMAIL},
                "to": [{"email": to_email, "name": nama}],
                "subject": f"Kode Verifikasi Discord Gunadarma: {otp_code}",
                "textContent": (
                    f"Halo {nama},\n\n"
                    f"Kode OTP verifikasi Discord Universitas Gunadarma kamu adalah:\n\n"
                    f"    {otp_code}\n\n"
                    f"Kode ini berlaku selama 5 menit. Jangan bagikan kode ini kepada siapa pun."
                ),
            },
            timeout=15.0,
        )
        if resp.status_code >= 400:
            raise RuntimeError(f"Brevo API {resp.status_code}: {resp.text[:200]}")
        return

    if RESEND_API_KEY:
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {RESEND_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "from": RESEND_FROM_EMAIL,
                "to": [to_email],
                "subject": f"Kode Verifikasi Discord Gunadarma: {otp_code}",
                "text": (
                    f"Halo {nama},\n\n"
                    f"Kode OTP verifikasi Discord Universitas Gunadarma kamu adalah:\n\n"
                    f"    {otp_code}\n\n"
                    f"Kode ini berlaku selama 5 menit. Jangan bagikan kode ini kepada siapa pun."
                ),
            },
            timeout=15.0,
        )
        if resp.status_code >= 400:
            raise RuntimeError(f"Resend API {resp.status_code}: {resp.text[:200]}")
        return

    if not SMTP_EMAIL or not SMTP_APP_PASSWORD:
        raise RuntimeError("RESEND_API_KEY atau SMTP_EMAIL/SMTP_APP_PASSWORD belum diisi di .env")

    msg = EmailMessage()
    msg["Subject"] = f"Konfirmasi Akses Komunitas Kampus ({otp_code})"
    msg["From"] = SMTP_EMAIL
    msg["To"] = to_email
    msg["Reply-To"] = SMTP_EMAIL
    msg.set_content(
        f"Halo {nama},\n\n"
        f"Berikut kode konfirmasi 6 digit untuk membuka akses komunitas mahasiswa Gunadarma:\n\n"
        f"{otp_code}\n\n"
        f"Kode ini berlaku selama 5 menit.\n"
        f"Terima kasih."
    )

    app_pass = SMTP_APP_PASSWORD.replace(" ", "").strip()
    is_microsoft = any(
        SMTP_EMAIL.lower().endswith(d)
        for d in ("@outlook.com", "@hotmail.com", "@live.com", "@msn.com", "@student.gunadarma.ac.id", "@staff.gunadarma.ac.id")
    )
    smtp_host = "smtp.office365.com" if is_microsoft else "smtp.gmail.com"
    with smtplib.SMTP(smtp_host, 587, timeout=20) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(SMTP_EMAIL, app_pass)
        smtp.send_message(msg)


class EmailRequestModal(discord.ui.Modal, title="📧 Verifikasi Email Resmi Gunadarma"):
    nama = discord.ui.TextInput(
        label="Nama Panggilan",
        placeholder="Contoh: Sugeng",
        min_length=2,
        max_length=24,
        required=True,
    )
    email = discord.ui.TextInput(
        label="Email Resmi Gundar (@student / @staff)",
        placeholder="nama@student.gunadarma.ac.id atau nama@staff.gunadarma.ac.id",
        min_length=10,
        max_length=80,
        required=True,
    )

    async def on_submit(self, interaction: discord.Interaction):
        email_val = str(self.email.value).strip().lower()
        ok, role_name = classify_gundar_email(email_val)
        if not ok:
            await interaction.response.send_message(
                "❌ **Email ditolak!** Wajib menggunakan email resmi Gunadarma:\n"
                "• Mahasiswa: `@student.gunadarma.ac.id`\n"
                "• Dosen/Staff: `@staff.gunadarma.ac.id` atau `@gunadarma.ac.id`",
                ephemeral=True,
            )
            return

        otp_code = f"{secrets.randbelow(900000) + 100000}"
        PENDING_OTPS[interaction.user.id] = {
            "code": otp_code,
            "email": email_val,
            "role_name": role_name,
            "nickname": str(self.nama.value).strip()[:32],
            "expires_at": time.time() + OTP_TTL_SECONDS,
        }

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await asyncio.to_thread(send_otp_email, email_val, otp_code, str(self.nama.value).strip())
        except Exception as exc:
            await interaction.followup.send(
                f"⚠️ Gagal mengirim email OTP (`{exc}`).",
                ephemeral=True,
            )
            return

        await interaction.followup.send(
            f"📩 **Kode OTP 6 digit sudah dikirim ke `{email_val}`!**\n"
            "Silakan cek Inbox/Spam email Gundar kamu, lalu klik tombol **`🔢 Masukkan Kode OTP`** di bawah (berlaku 5 menit).",
            ephemeral=True,
        )


class EnterOTPModal(discord.ui.Modal, title="🔢 Masukkan Kode OTP"):
    kode = discord.ui.TextInput(
        label="Kode OTP (6 Digit)",
        placeholder="Contoh: 482910",
        min_length=6,
        max_length=6,
        required=True,
    )

    async def on_submit(self, interaction: discord.Interaction):
        if not isinstance(interaction.user, discord.Member):
            return
        record = PENDING_OTPS.get(interaction.user.id)
        if not record:
            await interaction.response.send_message(
                "❌ Tidak ada permintaan OTP aktif. Klik tombol **`📧 Kirim OTP ke Email Gundar`** terlebih dahulu.",
                ephemeral=True,
            )
            return
        if time.time() > record["expires_at"]:
            PENDING_OTPS.pop(interaction.user.id, None)
            await interaction.response.send_message("⏳ Kode OTP sudah kedaluwarsa. Silakan minta ulang.", ephemeral=True)
            return
        if str(self.kode.value).strip() != record["code"]:
            await interaction.response.send_message("❌ **Kode OTP salah!** Periksa kembali email kamu.", ephemeral=True)
            return

        role_name = record["role_name"]
        role = discord.utils.get(interaction.guild.roles, name=role_name)
        if not role:
            try:
                role = await interaction.guild.create_role(name=role_name, color=discord.Color.green(), hoist=True)
            except discord.HTTPException:
                await interaction.response.send_message(f"⚠️ Role `{role_name}` belum ada dan gagal dibuat.", ephemeral=True)
                return

        try:
            await interaction.user.add_roles(role, reason=f"Verified via Gunadarma Email OTP ({record['email']})")
            tamu_role = discord.utils.get(interaction.guild.roles, name="🌐 Publik / Tamu")
            if tamu_role and tamu_role in interaction.user.roles:
                try:
                    await interaction.user.remove_roles(tamu_role, reason="Auto-remove Tamu role after Gunadarma verification")
                except discord.HTTPException:
                    pass
            try:
                await interaction.user.edit(nick=record["nickname"])
            except discord.HTTPException:
                pass
        except discord.Forbidden:
            await interaction.response.send_message(
                "⚠️ Bot gagal memasang role. Naikkan posisi role bot di atas role target pada **Server Settings → Roles**.",
                ephemeral=True,
            )
            return

        PENDING_OTPS.pop(interaction.user.id, None)
        await interaction.response.send_message(
            f"✅ **Verifikasi Berhasil!** Kamu resmi terverifikasi sebagai **{role_name}**!",
            ephemeral=True,
        )


class GundarOTPView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Kirim OTP ke Email Gundar",
        style=discord.ButtonStyle.primary,
        emoji="📧",
        custom_id="gundar_otp:send_btn",
    )
    async def send_otp_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EmailRequestModal())

    @discord.ui.button(
        label="Masukkan Kode OTP",
        style=discord.ButtonStyle.success,
        emoji="🔢",
        custom_id="gundar_otp:verify_btn",
    )
    async def verify_otp_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EnterOTPModal())


intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)


@bot.event
async def setup_hook():
    bot.add_view(GundarOTPView())
    port = int(os.getenv("PORT", "0"))
    if port > 0:
        app = web.Application()
        app.router.add_get("/", lambda _: web.Response(text="Gundar Verif Bot OK"))
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", port).start()


def build_otp_embed() -> discord.Embed:
    return discord.Embed(
        title="🎓 VERIFIKASI EMAIL RESMI UNIVERSITAS GUNADARMA (OTP)",
        description=(
            "⚠️ **WAJIB TAHAP 1 (UNTUK SEMUA MEMBER BARU):**\n"
            "Klik reaction **✅** pada pesan **Dyno (`VERIFICATION`) di atas** terlebih dahulu untuk membuka akses dasar server (`🌐 Publik / Tamu`).\n\n"
            "🎓 **TAHAP 2 (KHUSUS MAHASISWA / DOSEN GUNADARMA):**\n"
            "Setelah klik ✅ di atas, lanjutkan verifikasi email resmi Gundar untuk membuka akses **Khusus Gundar & Menfess** (role Tamu akan otomatis dilepas):\n"
            "• **Mahasiswa:** `@student.gunadarma.ac.id` → Role **`🎓 Mahasiswa Gundar`**\n"
            "• **Dosen / Staff:** `@staff.gunadarma.ac.id` / `@gunadarma.ac.id` → Role **`🏫 Dosen / Staff Gundar`**\n\n"
            "1️⃣ Klik **`📧 Kirim OTP ke Email Gundar`**\n"
            "2️⃣ Cek Inbox / Junk (Spam) di **Outlook (Microsoft 365)** email Gundar kamu, lalu klik **`🔢 Masukkan Kode OTP`**\n\n"
            "🔒 **Privasi & Keamanan Terjamin:**\n"
            "Tenang aja, bot ini **tidak pernah meminta password akunmu** dan **tidak menyimpan email/data pribadi apa pun** "
            "(kode OTP cuma disimpan sementara di memori & otomatis hangus dalam 5 menit; Menfess juga 100% anonim). "
            "Kalau masih ragu, kamu bisa cek langsung seluruh source code bot ini di "
            "[github.com/RataKanann/hermes-campus-discord](https://github.com/RataKanann/hermes-campus-discord)."
        ),
        color=0x10B981,
    )


@bot.event
async def on_ready():
    print(f"📧 [Verify Bot] ONLINE as {bot.user}")
    for guild in bot.guilds:
        ch = discord.utils.find(lambda c: "verifikasi" in c.name and isinstance(c, discord.TextChannel), guild.text_channels)
        if not ch:
            continue
        has_otp_panel = False
        async for m in ch.history(limit=10):
            if m.author.id == bot.user.id and m.components:
                has_otp_panel = True
                break
        if not has_otp_panel:
            msg = await ch.send(embed=build_otp_embed(), view=GundarOTPView())
            try:
                await msg.pin()
            except discord.HTTPException:
                pass


@bot.command(name="setupotp")
@commands.has_permissions(administrator=True)
async def cmd_setup_otp(ctx: commands.Context):
    """Post panel verifikasi Email OTP Gunadarma di channel saat ini."""
    msg = await ctx.send(embed=build_otp_embed(), view=GundarOTPView())
    try:
        await msg.pin()
    except discord.HTTPException:
        pass


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("ERROR: Set VERIFY_BOT_TOKEN or DISCORD_BOT_TOKEN in .env")
    bot.run(TOKEN)
