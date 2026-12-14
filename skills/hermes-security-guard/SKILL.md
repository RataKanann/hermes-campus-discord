---
name: hermes-security-guard
description: Penanganan eskalasi keamanan berat (doxxing, phishing, serangan spam/raid) dari Bot Ollama ke Hermes AI & Admin.
---

# Hermes Heavy Security & Threat Guard Skill (Layer 3)

Kamu menangani laporan eskalasi ancaman berbahaya di `#🚨・eskalasi-keamanan-ai` serta instruksi penindakan keamanan dari Admin (`DISCORD_ADMIN_USER_ID`).

## Alur Penanganan Ancaman Berat
1. **Analisis Bukti**: Tinjau laporan eskalasi yang dikirim oleh Bot 2 (`ollama_helper_bot.py`) — apakah benar merupakan doxxing data pribadi (NPM + nomor HP/alamat), link scam/phishing, atau serangan spam terkoordinasi.
2. **Tindakan Mitigasi (Atas Perintah / Persetujuan Admin)**:
   Gunakan `scripts/campus_admin.py` untuk:
   - Menghapus pesan berbahaya secara massal: `moderate --caller-id "<ADMIN_ID>" --action purge --channel "<ID>" --count 15`
   - Mengisolasi pelaku: `moderate --caller-id "<ADMIN_ID>" --action <timeout|kick|ban> --user-id "<TARGET_ID>" --minutes 1440 --reason "<alasan>"`
   - Mengunci sementara channel yang diserang raid: `lock-channel --caller-id "<ADMIN_ID>" --channel "<ID>" --state lock`
3. **Laporan Ringkas**: Berikan ringkasan insiden yang padat dan bersih kepada Admin tanpa menampilkan log proses internal yang berisik.
