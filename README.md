# 🏛️ Hermes Campus Discord — Universitas Gunadarma

Ekosistem **Server Discord Kampus Universitas Gunadarma** berbasis **Multi-Bot Hybrid (Python + Ollama Lokal + Gemini + Hermes AI + PraisonAI)** dengan konsep **Zero-VIP** (akses setara berdasarkan verifikasi email resmi kampus).

---

## ✨ Arsitektur & Fitur Utama

### 1. 🤖 4 Bot Lokal (`Python` / `Hermes`)
| Bot | File Utama | Tugas & Fitur |
|---|---|---|
| **`Bot Gunadarma`** | `bot_core.py` + `ollama_helper_bot.py` | • **Menfess Anonim** (`#📮・kirim-menfess` → `#💌・menfess-kampus`): tombol pop-up tanpa kategori paksaan, filter AI lokal (`qwen2.5:3b` anti-doxxing/SARA/judol), **Auto-Thread diskusi**, **Sticky Info** otomatis.<br>• **Info Kampus Lokal** (`?tanya`, `?ringkas`, `?umumkan`) berbasis Ollama.<br>• **Auto-Thread untuk Bot Scrump** di `#💌・menfess-kampus`.<br>• **Auto Server Stats** (`All members` & `Bots`) setiap 10 menit.<br>• **Auto Online/Offline Announcer** (`scripts/bot_status.py`) di `#📢・pengumuman-kampus`. |
| **`Gundar Verif`** | `verify_gundar_bot.py` | • Verifikasi **Email OTP 6-digit** via **Brevo API** untuk `@student.gunadarma.ac.id` (`🎓 Mahasiswa Gundar`) & `@staff.gunadarma.ac.id` (`🏫 Dosen / Staff Gundar`).<br>• Otomatis melepas role `🌐 Publik / Tamu` setelah terverifikasi.<br>• Tersedia mini web health-check (`PORT`) untuk deploy cloud. |
| **`PraisonAI`** | `praison_task_bot.py` | • **Asisten Tugas Pribadi** khusus Owner di `#📚・asisten-tugas-pribadi`.<br>• Mendukung **Gemini 3.5 Flash** (`!mode gemini`) & **Ollama Lokal** (`!mode ollama`).<br>• Bisa membaca lampiran **PDF, Word (`.docx`), `.txt`, & kode**, riset web/Arxiv (`praisonai-tools`), serta export hasil ke **PDF (`jadiin pdf` / `!pdf`)** dan **Excel (`jadiin excel` / `!excel`)**. |
| **`Hermes AI Gateway`** | `hermes gateway` | • Penjaga keamanan & asisten admin privat Owner di `#🛠️・command-center-hermes` dan `#🚨・eskalasi-keamanan-ai` (menggunakan `gemini-3.5-flash`). |

### 2. 🌐 Bot Eksternal 24/7 & Fitur Native Discord
- **Menfess Cadangan 24/7:** `Scrump` (`/confess`, dikunci khusus `🎓 Mahasiswa Gundar` di `#📮・kirim-menfess`).
- **Bot Center Anti-Nyasar (`✦ ━━ 🎮 BOT CENTER ━━ ✦`):** `Mudae`, `OwO`, `Dank Memer`, `Counting`, dan `Arcane` (hanya kirim level-up di `#📈・level-up`).
- **Voice, Stage & Musik:** `TempVoice` (`Room 1`), `VoiceMaster` (`Room 2`), `Lofi Radio` (Stage 24/7 mode Audience), `Jockie Music` (4 instance) + `Green-bot` di `#🎵・music-request`.
- **Hiburan & Feed Otomatis:** `FreeStuff` di `#🎮・daily-steam` (view-only), `Daily Memer` di `#🤣・berbagi-meme`, dan **Carl-bot** untuk **Reaction Roles** di `#🎨・pilih-role`.
- **Discord Native AutoMod:** 5 rule aktif 24/7 (Anti Kata Kasar Indonesia, Anti Judol/Phishing, Anti Spam, Anti Mention Raid) → log ke `#🛡️・automod-log`.

---

## 🛠️ Panduan Instalasi dari 0 Sampai Siap Digunakan

### Prasyarat
- **Python 3.11 – 3.14** *(disarankan 3.12 / 3.14; Python 3.15 belum didukung oleh `hermes-agent`)*
- **Git**
- **Ollama** ([ollama.com](https://ollama.com)) — untuk menjalankan model lokal `qwen2.5:3b` gratis tanpa API token
- **3 Aplikasi Bot Discord** di [Discord Developer Portal](https://discord.com/developers/applications) *(aktifkan **Message Content Intent** & **Server Members Intent** di tab **Bot** untuk ketiganya)*
- **API Key Gratis:**
  - **Google Gemini API Key** ([aistudio.google.com](https://aistudio.google.com/apikey))
  - **Brevo API Key** ([brevo.com](https://app.brevo.com)) + verifikasi 1 alamat email pengirim (*Senders*)

---

### Langkah 1 — Clone Repository & Buat Virtual Environment

**Di Windows (PowerShell):**
```powershell
git clone https://github.com/RataKanann/hermes-campus-discord.git
cd hermes-campus-discord

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Di Linux / VPS Ubuntu:**
```bash
git clone https://github.com/RataKanann/hermes-campus-discord.git
cd hermes-campus-discord

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

*(Opsional untuk Layer 3 Hermes AI Gateway)* — Install `NousResearch/hermes-agent`:
```bash
git clone https://github.com/NousResearch/hermes-agent.git ../hermes-agent
pip install -e "../hermes-agent[messaging,ddgs]"
```

---

### Langkah 2 — Install & Tarik Model Ollama Lokal
1. Install Ollama dari [ollama.com](https://ollama.com) (atau di Linux: `curl -fsSL https://ollama.com/install.sh | sh`).
2. Tarik model ringan `qwen2.5:3b`:
   ```bash
   ollama pull qwen2.5:3b
   ollama serve
   ```

---

### Langkah 3 — Konfigurasi `.env`
Salin `.env.example` menjadi `.env`:
```powershell
Copy-Item .env.example .env
```
Lalu isi variabel wajib di `.env`:
- `DISCORD_SERVER_ID` — ID server Discord kamu
- `DISCORD_ADMIN_USER_ID` — User ID akun Owner Discord kamu
- `DISCORD_BOT_TOKEN` — Token **Bot Gunadarma**
- `VERIFY_BOT_TOKEN` — Token **Gundar Verif**
- `PRAISON_BOT_TOKEN` — Token **PraisonAI**
- `GOOGLE_API_KEY` — Gemini API Key
- `BREVO_API_KEY` & `BREVO_SENDER_EMAIL` — API Key Brevo & email pengirim terverifikasi

> ⚠️ **Keamanan:** Jangan pernah meng-commit atau membagikan file `.env` ke publik!

---

### Langkah 4 — Bangun Struktur Server (Jika Server Baru)
Jalankan skrip pembangun struktur server (role, kategori, channel, & izin) sekali saja:
```bash
python scripts/build_server.py
```

---

### Langkah 5 — Menjalankan Bot

#### A. Mode Windows (Tombol Toggle 1-Klik)
Sesuaikan path di `scripts/toggle_bots.ps1` jika lokasi folder berbeda, lalu cukup **klik 2x `Toggle_4_Bots.bat`**:
- Klik saat mati → menyalakan **Ollama + 4 Bot** di background & kirim status `🟢 ONLINE` di `#📢・pengumuman-kampus`.
- Klik saat menyala → mematikan **ke-4 bot** & kirim status `🔴 OFFLINE`.

#### B. Mode Manual (Windows / Linux)
Jalankan masing-masing di terminal terpisah (atau gunakan `tmux` / `systemd` di VPS):
```bash
python bot_core.py          # Bot Gunadarma (Menfess, Info Kampus, Stats)
python verify_gundar_bot.py # Gundar Verif (Email OTP)
python praison_task_bot.py  # PraisonAI (Asisten Tugas Pribadi)
hermes gateway              # Hermes AI (Admin & Keamanan)
```

---

### Langkah 6 — Deploy 24/7 di VPS Ubuntu (`systemd`)
Agar semua bot tetap hidup 24 jam nonstop di VPS (mis. DigitalOcean / Azure):
1. Buat unit service di `/etc/systemd/system/gundar-bot.service`, `gundar-verif.service`, dan `gundar-praison.service` yang menunjuk ke `.venv/bin/python`.
2. Aktifkan agar otomatis menyala saat VPS reboot:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now gundar-bot gundar-verif gundar-praison
   ```

---

## 📁 Struktur File Penting
```text
├── bot_core.py               # Launcher utama Bot Gunadarma (+ Online/Offline hook)
├── ollama_helper_bot.py      # Menfess, Auto-Thread Scrump, Sticky, Info Kampus, Stats
├── verify_gundar_bot.py      # Bot Verifikasi Email OTP Gunadarma (Brevo API)
├── praison_task_bot.py       # Bot Asisten Tugas Pribadi (PraisonAI + PDF/Excel export)
├── Toggle_4_Bots.bat         # Tombol 1-klik ON/OFF ke-4 bot di Windows
├── scripts/
│   ├── build_server.py       # Pembuat struktur channel & role otomatis
│   ├── bot_status.py         # Pengirim & penghapus status Online/Offline
│   └── toggle_bots.ps1       # Skrip toggle PowerShell untuk 4 bot
├── knowledge_base/           # Referensi panduan akademik Universitas Gunadarma
├── config/                   # Template konfigurasi Hermes & server manifest
├── requirements.txt          # Daftar dependensi Python
└── .env.example              # Template variabel environment
```
