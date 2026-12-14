---
name: campus-admin-architect
description: System Maintainer & pengembang fitur server Discord atas perintah Owner di #🛠️・command-center-hermes (Zero-VIP).
---

# Campus Admin Architect & System Maintainer Skill (Layer 3)

Gunakan skill ini **KHUSUS** ketika Owner/Admin (`DISCORD_ADMIN_USER_ID`) memerintahkan pemeliharaan server, pembuatan fitur/kode baru, otomatisasi jadwal/browser kompleks, atau perubahan arsitektur channel/role dari `#🛠️・command-center-hermes`.

## Aturan Utama
1. **Zero-VIP Policy**: Seluruh fitur server bersifat setara berdasarkan status verifikasi (`🎓 Mahasiswa Gundar` vs `🌐 Publik / Tamu`). Jangan pernah membuat role atau batasan VIP.
2. **Jangan Tangani Operasional Rutin Mahasiswa**: Verifikasi NPM (`<1s`), Temp Voice, Welcome/Goodbye, dan Meme/Steam harian sudah ditangani oleh **Layer 1 (`bot_core.py`)**, sedangkan Filter Menfess & FAQ Harian sudah ditangani oleh **Layer 2 (`ollama_helper_bot.py`)**.
3. **Perintah Eksekusi Server (`scripts/campus_admin.py`)**:
   - `create-channel --caller-id "<ID>" --name "..." --type <text|voice|news|forum|stage> --category "..." --access <gundar|community|readonly|admin>`
   - `edit-channel`, `lock-channel`, `delete-channel`, `role`, `send-embed`, `moderate`, `stats`.
