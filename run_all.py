"""
Single-process launcher for Altare / PaaS (1 App Slot).
Runs bot_core.py, verify_gundar_bot.py, and praison_task_bot.py concurrently
with automatic restart if any bot exits.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = [
    ("Bot Gunadarma", "bot_core.py", "DISCORD_BOT_TOKEN"),
    ("Gundar Verif", "verify_gundar_bot.py", "VERIFY_BOT_TOKEN"),
    ("PraisonAI", "praison_task_bot.py", "PRAISON_BOT_TOKEN"),
]


def main() -> None:
    procs: dict[str, subprocess.Popen] = {}
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"

    print("🚀 [run_all.py] Starting all Gunadarma Discord bots...")
    for name, script, _ in SCRIPTS:
        path = ROOT / script
        if path.exists():
            print(f"  ▶ Launching {name} ({script})...")
            procs[name] = subprocess.Popen([sys.executable, str(path)], cwd=str(ROOT), env=env)

    try:
        while True:
            time.sleep(5)
            for name, script, _ in SCRIPTS:
                p = procs.get(name)
                if p is not None and p.poll() is not None:
                    print(f"⚠️ [{name}] exited with code {p.returncode}; restarting in 5s...")
                    time.sleep(5)
                    procs[name] = subprocess.Popen([sys.executable, str(ROOT / script)], cwd=str(ROOT), env=env)
    except KeyboardInterrupt:
        print("🛑 Stopping all bots...")
        for p in procs.values():
            p.terminate()


if __name__ == "__main__":
    main()
