# 🏛️ Hermes Campus Discord v4.0 — 3-Layer Hybrid Architecture (Zero-VIP)

Sistem server Discord komunitas kampus skala besar (**Universitas Gunadarma**) dengan arsitektur **3-Layer Hybrid** yang memisahkan operasional instan, asisten AI lokal gratis, dan otak keamanan/pengembangan tingkat tinggi — **100% Setara & Gratis (Tanpa Tier VIP)**.

![Campus Community Hub Banner](assets/campus_welcome_banner.jpg)

---

## 🏗️ Arsitektur 3-Layer Hybrid (Tanpa Konflik & Hemat 100% Kuota Harian)

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ LAYER 1: Pure Python Core Bot (`bot_core.py` + `cogs/` • Prefix `!`)        │
│ ⚡ Kecepatan < 1 Detik • 0 Pemanggilan AI • Rp0 Biaya                        │
│ • Verifikasi UI Button & Modal NPM 8 Digit (`🎓 Mahasiswa Gundar` vs Tamu)   │
│ • Join-to-Create Temp Voice (`➕ Buat Room Voice` -> Auto-Spawn & Delete)   │
│ • Welcome & Goodbye Embed Otomatis + Sync Counter Member                    │
│ • Daily Meme & Daily Free/Discount Steam Deals (`discord.ext.tasks`)        │
├─────────────────────────────────────────────────────────────────────────────┤
│ LAYER 2: Local Ollama Companion Bot (`ollama_helper_bot.py` • Prefix `?`)   │
│ 🤖 Terhubung ke Ollama Lokal (`http://localhost:11434`) • 0 Token Cloud!     │
│ • Penyaring Menfess Otomatis (Anti-SARA/Doxxing, eksklusif Mahasiswa Gundar)│
│ • Peringkas Pengumuman Web Kampus (`?ringkas` & `?umumkan` BAAK/Studentsite)│
│ • Asisten FAQ Harian (`?tanya` / `@mention`) berbasis `knowledge_base/`     │
│ • Auto-Eskalasi ancaman serius/ragu-ragu ke Layer 3 Hermes AI               │
├─────────────────────────────────────────────────────────────────────────────┤
│ LAYER 3: Hermes AI Main Brain (`hermes gateway` + `Ponytail v5`)            │
│ 🛡️ Fokus Khusus Keamanan Berat & System Dev • Mode Silent (Tanpa Log Bising)│
│ • Security & Threat Guard di `#🚨・eskalasi-keamanan-ai`                    │
│ • System Maintainer & Pengembang Fitur atas perintah Owner di Command Center│
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔒 Sistem Hak Akses Setara (Zero-VIP Policy)

Seluruh fitur komunitas diakses secara setara tanpa sistem VIP/donasi, murni berdasarkan status verifikasi di `#🪪・verifikasi-akses`:
1. **`🎓 Mahasiswa Gundar`** *(Validasi Modal Form: NPM 8 Digit + Angkatan + 7 Fakultas Resmi + 6 Region Kampus: Depok, Kalimalang, Karawaci, Simatupang, Cengkareng, Salemba)*:
   - Akses penuh ke seluruh channel akademik, Bank Materi, Forum PI & Skripsi, Asisten Lokal Ollama, serta **akses eksklusif membaca & mengirim `#💌・menfess-kampus`**.
2. **`🌐 Publik / Tamu`** *(Pengunjung luar / lintas kampus)*:
   - Akses ke Lounge Umum (`#💬・obrolan-umum`), `#🎮・hiburan-dan-game`, `#🎲・bot-games`, `#📈・rank-level`, `#🎨・pilih-role`, serta pembuatan Custom Voice Room (`➕ Buat Room Voice`).
   - Diblokir otomatis dari `#💌・menfess-kampus` (baik channel maupun pengiriman via tombol/DM).

---

## 🔌 Rekomendasi Integrasi Bot Publik Gratis (Plug-and-Play)

Struktur server `scripts/build_server.py` sudah menyiapkan channel khusus agar Anda dapat menambahkan bot publik populer secara *plug-and-play*:

| Channel di Server | Rekomendasi Bot Publik Gratis | Fungsi Utama |
| :--- | :--- | :--- |
| `#🎨・pilih-role` | **Sapphire** atau **Carl-bot** | Dropdown menu / Reaction Roles visual tambahan untuk hobi & warna nama. |
| `#🎲・bot-games` | **OwO**, **Mudae**, **Dank Memer**, **Karuta** | Mini-games komunitas, koleksi kartu anime, & ekonomi hiburan tanpa mengganggu chat utama. |
| `#📈・rank-level` | **Arcane** atau **ProBot** | Sistem XP chatting visual, kartu Rank profil, & pengumuman naik level otomatis. |

---

## 📂 Struktur Repositori

```text
hermes-campus-discord/
├── bot_core.py                         # Layer 1: Launcher Bot Python Murni (<1s, prefix !)
├── ollama_helper_bot.py                # Layer 2: Bot Pendamping Ollama Lokal (prefix ?)
├── cogs/
│   ├── verification.py                 # UI Button & Modal NPM 8-digit Gundar vs Tamu
│   ├── temp_voice.py                   # Join-to-Create `➕ Buat Room Voice` & auto-cleanup
│   ├── greetings.py                    # Welcome & Goodbye Embeds otomatis
│   └── daily_fun.py                    # Daily Meme API & Steam Free/Discount Deals loop
├── scripts/
│   ├── build_server.py                 # Auto-builder struktur Discord v4.0 (Zero-VIP)
│   ├── campus_admin.py                 # CLI eksekusi keamanan & manajemen server untuk Hermes
│   └── install_ponytail.py             # Installer plugin hemat token DietrichGebert/ponytail
├── skills/
│   ├── campus-admin-architect/SKILL.md # Skill System Maintainer khusus Layer 3 Hermes
│   └── hermes-security-guard/SKILL.md  # Skill penanganan eskalasi ancaman berat Layer 3 Hermes
├── knowledge_base/                     # Basis pengetahuan akademik untuk Layer 2 Ollama
├── config/
│   ├── config.template.yaml            # Konfigurasi Silent Mode & Fast Gemini Hermes
│   └── SOUL.md                         # Persona & batasan peran Layer 3 Hermes AI
├── requirements.txt
├── .env.example
├── .gitignore
└── LICENSE
```

---

## 🚀 Cara Menjalankan (Berdampingan Tanpa Konflik)

1. **Siapkan `.env`**:
   Salin `.env.example` menjadi `.env`, lalu isi `DISCORD_SERVER_ID`, `DISCORD_ADMIN_USER_ID`, `DISCORD_BOT_TOKEN`, `GOOGLE_API_KEY`, `OLLAMA_BASE_URL=http://localhost:11434`, dan `OLLAMA_MODEL=qwen2.5:7b` (atau `qwen2.5:3b` / `llama3.2`).
   - *Mode 1 Token Bersama*: Kosongkan `CAMPUS_BOT_TOKEN` & `OLLAMA_BOT_TOKEN` — `bot_core.py` otomatis menggabungkan Cogs Layer 1 (`!`) & Layer 2 (`?`) dalam satu koneksi efisien, sementara Hermes hanya mendengarkan channel privat Admin (`DISCORD_ALLOWED_CHANNELS`).
   - *Mode Multi-Bot Terpisah*: Isi `CAMPUS_BOT_TOKEN` dan `OLLAMA_BOT_TOKEN` dengan token bot masing-masing, lalu jalankan `python bot_core.py` dan `python ollama_helper_bot.py` di terminal terpisah.

2. **Bangun Struktur Server Discord (0% → 100%)**:
   ```bash
   pip install -r requirements.txt
   python scripts/build_server.py
   ```

3. **Jalankan Ketiga Layer**:
   ```bash
   # Terminal 1: Layer 1 (Pure Python <1s) + Layer 2 (Ollama Local Helper)
   python bot_core.py

   # Terminal 2 (Opsional hanya jika memakai OLLAMA_BOT_TOKEN terpisah):
   python ollama_helper_bot.py

   # Terminal 3: Layer 3 (Hermes AI Security Guard & System Maintainer — Silent Mode)
   hermes gateway run --accept-hooks
   ```

## 🛡️ Lisensi
Dirilis di bawah lisensi [MIT](LICENSE).
