"""
Automated installer for DietrichGebert/ponytail into Hermes Agent (`plugins/ponytail`).
Enables Ponytail's lazy-senior-dev token-saving engine (-45% tokens, -53% code, -41% time)
on every Hermes LLM turn (`pre_llm_call` & `pre_gateway_dispatch` hooks).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def get_hermes_home() -> Path:
    if os.environ.get("HERMES_HOME"):
        return Path(os.environ["HERMES_HOME"])
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "hermes"
    return Path.home() / ".hermes"


def main():
    hermes_home = get_hermes_home()
    target_dir = hermes_home / "plugins" / "ponytail"
    target_dir.parent.mkdir(parents=True, exist_ok=True)

    git_bin = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    if target_dir.exists():
        print(f"[Ponytail] Updating existing checkout at {target_dir}...")
        subprocess.run([git_bin, "-C", str(target_dir), "pull", "--ff-only"], check=True)
    else:
        print(f"[Ponytail] Cloning DietrichGebert/ponytail into {target_dir}...")
        subprocess.run([git_bin, "clone", "--depth", "1", "https://github.com/DietrichGebert/ponytail.git", str(target_dir)], check=True)

    hermes_bin = shutil.which("hermes")
    if hermes_bin:
        subprocess.run([hermes_bin, "plugins", "enable", "ponytail"], check=False)
    print("✅ Ponytail v5+ installed! Run `hermes plugins enable ponytail` and restart `hermes gateway`.")


if __name__ == "__main__":
    main()
