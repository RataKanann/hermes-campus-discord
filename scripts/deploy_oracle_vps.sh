#!/usr/bin/env bash
# ==============================================================================
# One-Click Ubuntu VPS Installer (Oracle Cloud Always Free / DigitalOcean / Azure)
# Installs Python, uv, Ollama (if RAM >= 4 GB), Hermes Campus Discord,
# and configures systemd services so all bots run 24/7 with auto-restart.
# ==============================================================================
set -euo pipefail

REPO_URL="https://github.com/RataKanann/hermes-campus-discord.git"
APP_DIR="$HOME/hermes-campus-discord"
HERMES_DIR="$HOME/hermes-agent"
USER_NAME="$(whoami)"

echo "============================================================"
echo "  🏛️  INSTALLER VPS 24/7 — HERMES CAMPUS DISCORD (GUNADARMA)"
echo "============================================================"

# 1. System packages
echo "[1/6] Updating Ubuntu & installing system dependencies..."
sudo apt-get update -y
sudo apt-get install -y git curl python3 python3-venv python3-pip build-essential

# 2. Install uv for fast Python dependency resolution
if ! command -v uv >/dev/null 2>&1; then
  echo "[2/6] Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

# 3. Clone or update repositories
echo "[3/6] Cloning/updating hermes-campus-discord & hermes-agent..."
if [ -d "$APP_DIR/.git" ]; then
  git -C "$APP_DIR" pull --ff-only
else
  git clone "$REPO_URL" "$APP_DIR"
fi

if [ -d "$HERMES_DIR/.git" ]; then
  git -C "$HERMES_DIR" pull --ff-only || true
else
  git clone --depth 1 https://github.com/NousResearch/hermes-agent.git "$HERMES_DIR"
fi

# 4. Python virtual environment + dependencies
echo "[4/6] Setting up Python virtual environment..."
cd "$APP_DIR"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -e "$HERMES_DIR[messaging,ddgs]" || true

# 5. Install Ollama automatically if RAM >= 4 GB (e.g. Oracle Cloud ARM 24 GB)
TOTAL_RAM_MB=$(free -m | awk '/^Mem:/{print $2}')
echo "[5/6] Detected RAM: ${TOTAL_RAM_MB} MB"
if [ "$TOTAL_RAM_MB" -ge 3800 ]; then
  if ! command -v ollama >/dev/null 2>&1; then
    echo "      Installing Ollama + pulling qwen2.5:3b..."
    curl -fsSL https://ollama.com/install.sh | sh
  fi
  sudo systemctl enable --now ollama || true
  ollama pull qwen2.5:3b || true
else
  echo "      RAM < 4 GB: Skipping local Ollama (bots will use Gemini / fast filter fallback)."
fi

# Ensure .env exists
if [ ! -f "$APP_DIR/.env" ]; then
  cp "$APP_DIR/.env.example" "$APP_DIR/.env"
  echo "⚠️  Created $APP_DIR/.env from template — PLEASE FILL IN YOUR TOKENS!"
fi

# 6. Create systemd services for 24/7 operation
echo "[6/6] Creating systemd services..."

create_service() {
  local svc_name="$1"
  local desc="$2"
  local exec_cmd="$3"
  sudo tee "/etc/systemd/system/${svc_name}.service" >/dev/null <<EOF
[Unit]
Description=${desc}
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${USER_NAME}
WorkingDirectory=${APP_DIR}
Environment=PYTHONUNBUFFERED=1
ExecStart=${exec_cmd}
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
}

create_service "gundar-bot"     "Bot Gunadarma (Menfess, Info Kampus, Stats)" "${APP_DIR}/.venv/bin/python ${APP_DIR}/bot_core.py"
create_service "gundar-verif"   "Gundar Verif (Email OTP Gunadarma)"          "${APP_DIR}/.venv/bin/python ${APP_DIR}/verify_gundar_bot.py"
create_service "gundar-praison" "PraisonAI (Asisten Tugas Pribadi Owner)"     "${APP_DIR}/.venv/bin/python ${APP_DIR}/praison_task_bot.py"
create_service "gundar-hermes"  "Hermes AI Gateway (Admin & Security Guard)"  "${APP_DIR}/.venv/bin/hermes gateway"

sudo systemctl daemon-reload

echo ""
echo "============================================================"
echo "  ✅ INSTALASI SELESAI!"
echo "============================================================"
echo "Langkah terakhir:"
echo "  1. Edit file .env dan masukkan token bot & API key kamu:"
echo "     nano $APP_DIR/.env"
echo "  2. Jalankan & aktifkan semua bot 24/7:"
echo "     sudo systemctl enable --now gundar-bot gundar-verif gundar-praison gundar-hermes"
echo "  3. Cek status bot:"
echo "     sudo systemctl status gundar-bot gundar-verif gundar-praison gundar-hermes --no-pager"
echo "============================================================"
