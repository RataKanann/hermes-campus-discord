"""
Personal Academic & Coding Task Assistant Bot powered by PraisonAI (`praisonaiagents`).
Strictly locked to Owner (`DISCORD_ADMIN_USER_ID`) in `#📚・asisten-tugas-pribadi` (and Owner DM).
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

PROJECT_ROOT = Path(__file__).resolve().parent
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "hermes"

for env_path in (PROJECT_ROOT / ".env", STATE_DIR / ".env", Path.home() / ".hermes" / ".env"):
    if env_path.exists():
        load_dotenv(env_path, override=False)

# Ensure LiteLLM / PraisonAI picks up Google API key & Ollama base URL
if os.getenv("GOOGLE_API_KEY") and not os.getenv("GEMINI_API_KEY"):
    os.environ["GEMINI_API_KEY"] = os.environ["GOOGLE_API_KEY"]
os.environ.setdefault("OLLAMA_API_BASE", os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))

from praisonaiagents import Agent  # noqa: E402
from pypdf import PdfReader  # noqa: E402

try:
    from praisonai_tools import arxiv_search, calculate, duckduckgo_search, wikipedia_search
    ACADEMIC_TOOLS = [duckduckgo_search, wikipedia_search, arxiv_search, calculate]
except Exception:
    ACADEMIC_TOOLS = []

PRAISON_TOKEN = os.getenv("PRAISON_BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("DISCORD_ADMIN_USER_ID", "466909810655494154") or 0)
TASK_CHANNEL_ID = int(os.getenv("PRAISON_TASK_CHANNEL_ID", "1582276567789215865") or 0)
GEMINI_MODEL = os.getenv("PRAISON_GEMINI_MODEL", "gemini/gemini-3.5-flash")
OLLAMA_MODEL = f"ollama/{os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')}"

TEXT_EXTS = {
    ".txt", ".md", ".py", ".js", ".ts", ".jsx", ".tsx", ".json",
    ".csv", ".html", ".css", ".java", ".c", ".cpp", ".h", ".sql", ".yaml", ".yml",
}

INSTRUCTIONS = (
    "Kamu adalah Asisten Tugas Pribadi (PraisonAI) khusus untuk pemilik server (mahasiswa Universitas Gunadarma). "
    "Bantu kerjakan dan jelaskan tugas kuliah, coding, algoritma, matematika, rangkuman PDF/materi, maupun penulisan ilmiah/skripsi "
    "secara terstruktur, akurat, jelas, dan langsung pada intinya dalam Bahasa Indonesia. "
    "Jangan gunakan tabel Markdown yang berantakan di Discord — gunakan bullet points dan code block yang rapi."
)


class PraisonTaskBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.mode = "gemini"
        self.agent = self._build_agent(GEMINI_MODEL)
        self.history: list[tuple[str, str]] = []
        self.last_answer: str = ""

    def _build_agent(self, model_name: str) -> Agent:
        return Agent(
            name="PraisonAsisten",
            role="Asisten Tugas Kuliah & Coding Pribadi",
            goal="Membantu pemilik menyelesaikan tugas kuliah, riset, PDF, Word (.docx), dan pemrograman secara cepat dan akurat.",
            backstory=INSTRUCTIONS,
            instructions=INSTRUCTIONS,
            model=model_name,
            tools=ACADEMIC_TOOLS if self.mode == "gemini" else [],
        )

    def switch_mode(self, mode: str) -> str:
        self.mode = mode
        model_name = OLLAMA_MODEL if mode == "ollama" else GEMINI_MODEL
        self.agent = self._build_agent(model_name)
        return model_name

    def reset_session(self):
        model_name = OLLAMA_MODEL if self.mode == "ollama" else GEMINI_MODEL
        self.agent = self._build_agent(model_name)
        self.history.clear()
        self.last_answer = ""


def _latin1_safe(text: str) -> str:
    """Normalize common Unicode punctuation/bullets so standard PDF fonts render cleanly."""
    replacements = {
        "•": "-", "●": "-", "▪": "-", "–": "-", "—": "-",
        "“": '"', "”": '"', "‘": "'", "’": "'", "…": "...",
        "×": "x", "÷": "/", "≤": "<=", "≥": ">=", "≠": "!=", "±": "+/-",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="ignore").decode("latin-1")


def render_text_to_pdf(text: str, title: str = "Hasil Analisis & Jawaban Tugas - PraisonAI") -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(pdf.epw, 8, _latin1_safe(title))
    pdf.ln(3)
    pdf.set_draw_color(180, 180, 180)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)

    for raw_line in text.splitlines():
        line = _latin1_safe(raw_line).rstrip()
        if not line:
            pdf.ln(3)
            continue
        pdf.set_x(pdf.l_margin)
        if line.startswith("### ") or line.startswith("## ") or line.startswith("# "):
            heading = line.lstrip("#").strip().replace("**", "")
            pdf.ln(2)
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "B", 11)
            pdf.multi_cell(pdf.epw, 6, heading)
        else:
            clean_line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(pdf.epw, 5.5, clean_line)

    return bytes(pdf.output())


def render_data_to_excel(raw_json_or_text: str) -> bytes:
    """Parse structured JSON {sheet_name, headers, rows} into a styled .xlsx workbook."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Hasil PraisonAI"

    headers = ["No", "Poin / Isi"]
    rows: list[list] = []

    start, end = raw_json_or_text.find("{"), raw_json_or_text.rfind("}")
    if start != -1 and end > start:
        try:
            data = json.loads(raw_json_or_text[start : end + 1])
            if isinstance(data.get("sheet_name"), str) and data["sheet_name"].strip():
                ws.title = data["sheet_name"].strip()[:31]
            if isinstance(data.get("headers"), list) and data["headers"]:
                headers = [str(h) for h in data["headers"]]
            if isinstance(data.get("rows"), list) and data["rows"]:
                rows = [[("" if c is None else c) for c in r] for r in data["rows"] if isinstance(r, list)]
        except Exception:
            pass

    if not rows:
        lines = [ln.strip() for ln in raw_json_or_text.splitlines() if ln.strip()]
        rows = [[i + 1, ln] for i, ln in enumerate(lines)]

    ws.append(headers)
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for row in rows:
        ws.append(row)

    for row_cells in ws.iter_rows(min_row=2):
        for cell in row_cells:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for col in ws.columns:
        col_letter = col[0].column_letter
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 55)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


bot = PraisonTaskBot()


async def extract_attachments_text(attachments: list[discord.Attachment]) -> str:
    chunks: list[str] = []
    for att in attachments[:3]:
        if att.size > 5 * 1024 * 1024:
            chunks.append(f"[File `{att.filename}` dilewati karena > 5 MB]")
            continue
        ext = Path(att.filename).suffix.lower()
        try:
            raw = await att.read()
        except Exception as exc:
            chunks.append(f"[Gagal membaca `{att.filename}`: {exc}]")
            continue

        if ext == ".pdf":
            try:
                reader = PdfReader(io.BytesIO(raw))
                pages = [p.extract_text() or "" for p in reader.pages[:15]]
                text = "\n".join(pages).strip()
                chunks.append(f"--- Isi PDF `{att.filename}` ---\n{text[:12000]}")
            except Exception as exc:
                chunks.append(f"[Gagal parse PDF `{att.filename}`: {exc}]")
        elif ext == ".docx":
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                    xml_bytes = zf.read("word/document.xml")
                root = ET.fromstring(xml_bytes)
                ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                paras = []
                for p in root.findall(".//w:p", ns):
                    texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
                    if texts:
                        paras.append("".join(texts))
                text = "\n".join(paras).strip()
                chunks.append(f"--- Isi Word `{att.filename}` ---\n{text[:12000]}")
            except Exception as exc:
                chunks.append(f"[Gagal parse Word `{att.filename}`: {exc}]")
        elif ext in TEXT_EXTS:
            text = raw.decode("utf-8", errors="replace").strip()
            chunks.append(f"--- Isi File `{att.filename}` ---\n{text[:12000]}")
        else:
            chunks.append(f"[Lampiran `{att.filename}` ({att.content_type}) — format belum didukung untuk ekstraksi teks]")
    return "\n\n".join(chunks)


async def send_long_reply(target: discord.abc.Messageable, text: str, reference: discord.Message | None = None):
    cleaned = (text or "").strip() or "(Tidak ada jawaban dari PraisonAI)"
    parts: list[str] = []
    while len(cleaned) > 1900:
        split_at = cleaned.rfind("\n", 0, 1900)
        if split_at < 600:
            split_at = 1900
        parts.append(cleaned[:split_at])
        cleaned = cleaned[split_at:].lstrip()
    if cleaned:
        parts.append(cleaned)

    for idx, part in enumerate(parts):
        if idx == 0 and reference is not None:
            await reference.reply(part, mention_author=False)
        else:
            await target.send(part)


@bot.event
async def on_ready():
    print(f"📚 [PraisonAI Task Bot] ONLINE as {bot.user} (Owner={OWNER_ID}, Mode={bot.mode})")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    # Strict Owner-only gate
    if OWNER_ID and message.author.id != OWNER_ID:
        if message.guild is None or message.channel.id == TASK_CHANNEL_ID or (bot.user and bot.user in message.mentions):
            try:
                await message.reply("🔒 **Akses Ditolak.** Bot PraisonAI ini dikunci privat khusus untuk pemilik server.", delete_after=6)
            except discord.HTTPException:
                pass
        return

    # Only respond in the private task channel, Owner DMs, or explicit @mention
    is_dm = message.guild is None
    is_task_ch = message.channel.id == TASK_CHANNEL_ID
    is_mentioned = bool(bot.user and bot.user in message.mentions)
    if not (is_dm or is_task_ch or is_mentioned):
        return

    content = message.content.strip()
    if bot.user:
        content = content.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "").strip()

    low = content.lower()
    if low in {"!help", "/help", "help"}:
        await message.reply(
            "📚 **Panduan Asisten Tugas PraisonAI (Privat):**\n"
            "• Langsung ketik pertanyaan, soal, error coding, atau lampirkan file **PDF / Word (.docx) / kode / txt** di channel ini.\n"
            "• `jadiin pdf` / `!pdf` — ubah jawaban terakhir menjadi file **PDF**\n"
            "• `jadiin excel` / `!excel` — ubah jawaban terakhir menjadi file **Excel (.xlsx)**\n"
            "• `!mode ollama` — pakai **Ollama Lokal (`qwen2.5:3b`)** (100% gratis)\n"
            "• `!mode gemini` — pakai **Gemini 3.5 Flash** (cepat & cerdas, default)\n"
            "• `!reset` — mulai sesi percakapan baru",
            mention_author=False,
        )
        return

    if low == "!reset":
        bot.reset_session()
        await message.reply("🧹 Sesi PraisonAI sudah di-reset. Silakan kirim tugas baru!", mention_author=False)
        return

    if low in {"!mode gemini", "!mode ollama"}:
        target_mode = low.split()[-1]
        model_name = bot.switch_mode(target_mode)
        await message.reply(f"⚙️ Mode PraisonAI diganti ke **`{target_mode}`** (`{model_name}`).", mention_author=False)
        return

    # Direct PDF export of previous answer (e.g. "jadiin pdf", "buat pdf", "!pdf")
    wants_pdf = bool(re.search(r"\b(jadiin|jadikan|buat|export|convert|ubah|kirim)\b.*\bpdf\b|^!pdf$", low))
    if wants_pdf and not message.attachments:
        if not bot.last_answer.strip():
            await message.reply("ℹ️ Belum ada jawaban sebelumnya untuk dijadikan PDF. Kirim dulu soal atau file tugasnya ya!", mention_author=False)
            return
        async with message.channel.typing():
            pdf_bytes = await asyncio.to_thread(render_text_to_pdf, bot.last_answer)
        await message.reply(
            content="📄 Ini file PDF dari hasil analisis/jawaban sebelumnya:",
            file=discord.File(io.BytesIO(pdf_bytes), filename="Hasil_PraisonAI.pdf"),
            mention_author=False,
        )
        return

    # Direct Excel/Spreadsheet export of previous answer (e.g. "jadiin excel", "buat spreadsheet", "!excel")
    wants_excel = bool(re.search(r"\b(jadiin|jadikan|buat|export|convert|ubah|kirim)\b.*\b(excel|xlsx|spreadsheet|tabel)\b|^!excel$", low))
    if wants_excel and not message.attachments:
        if not bot.last_answer.strip():
            await message.reply("ℹ️ Belum ada data/jawaban sebelumnya untuk dijadikan Excel. Kirim dulu soal atau datanya ya!", mention_author=False)
            return
        async with message.channel.typing():
            struct_prompt = (
                "Ubah teks hasil analisis/jawaban berikut menjadi JSON tabel yang rapi untuk file Excel. "
                "Balas HANYA 1 objek JSON valid dengan key: "
                '{"sheet_name": "NamaSheet", "headers": ["Kolom 1", "Kolom 2", ...], "rows": [["isi", "isi", ...], ...]}.\n\n'
                f"Teks sumber:\n{bot.last_answer[:10000]}"
            )
            try:
                raw_struct = await asyncio.to_thread(bot.agent.start, struct_prompt)
                raw_struct = str(raw_struct or bot.last_answer)
            except Exception:
                raw_struct = bot.last_answer
            xlsx_bytes = await asyncio.to_thread(render_data_to_excel, raw_struct)
        await message.reply(
            content="📊 Ini file Excel (`.xlsx`) dari hasil analisis/jawaban sebelumnya:",
            file=discord.File(io.BytesIO(xlsx_bytes), filename="Hasil_PraisonAI.xlsx"),
            mention_author=False,
        )
        return

    attachment_text = ""
    if message.attachments:
        attachment_text = await extract_attachments_text(message.attachments)

    if not content and not attachment_text:
        return

    prompt = content
    if attachment_text:
        prompt = f"{content or 'Tolong analisis dan bantu kerjakan lampiran berikut:'}\n\n{attachment_text}"

    # Include recent conversation context so follow-ups remember previous turns
    if bot.history and not attachment_text:
        ctx_lines = []
        for u_msg, a_msg in bot.history[-4:]:
            ctx_lines.append(f"User: {u_msg[:500]}\nAsisten: {a_msg[:1500]}")
        prompt = "Konteks percakapan sebelumnya:\n" + "\n---\n".join(ctx_lines) + f"\n\nPertanyaan/permintaan terbaru:\n{prompt}"

    async with message.channel.typing():
        try:
            answer = await asyncio.to_thread(bot.agent.start, prompt)
            if answer is None:
                last_err = getattr(bot.agent, "_last_error", None)
                raise RuntimeError(str(last_err or "PraisonAI mengembalikan respons kosong"))
        except Exception as exc:
            # Automatic fallback to local Ollama if Gemini hits quota/network error
            if bot.mode == "gemini":
                try:
                    fallback_agent = bot._build_agent(OLLAMA_MODEL)
                    answer = await asyncio.to_thread(fallback_agent.start, prompt)
                    if answer is None:
                        raise RuntimeError(str(getattr(fallback_agent, "_last_error", "empty")))
                    answer = f"{answer}\n\n-# ⚡ Fallback otomatis ke Ollama Lokal (`{OLLAMA_MODEL}`)"
                except Exception as exc2:
                    await message.reply(f"⚠️ PraisonAI gagal merespons (`{exc}` | fallback: `{exc2}`).", mention_author=False)
                    return
            else:
                await message.reply(f"⚠️ PraisonAI (`{bot.mode}`) gagal merespons: `{exc}`.", mention_author=False)
                return

    answer_str = str(answer)
    bot.last_answer = answer_str
    bot.history.append((content or "[Lampiran File]", answer_str))
    bot.history = bot.history[-6:]
    await send_long_reply(message.channel, answer_str, reference=message)


if __name__ == "__main__":
    if not PRAISON_TOKEN:
        raise SystemExit("❌ PRAISON_BOT_TOKEN belum diisi di .env!")
    bot.run(PRAISON_TOKEN)
