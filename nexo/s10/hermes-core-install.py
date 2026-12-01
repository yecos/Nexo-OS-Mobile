"""Install the locked Hermes core into an isolated Linux ARM64 environment.
Requires the existing Hermes v0.23.5 checkout and verified uv 0.13.5.
Does not claim to finish Hermes's managed PM installation or optional tools.
"""
import os
import platform
import subprocess
from pathlib import Path

home = Path.home()
repo = home / ".hermes/hermes-agent"
uv = home / ".hermes/tools/uv-0.13.5-linux-arm64/uv"
dest = home / ".local/share/nexo-install/hermes-core-venv"
if platform.machine() != "aarch64":
    raise SystemExit("This profile is for Linux ARM64.")
tag = subprocess.check_output(["git", "-C", str(repo), "describe", "--tags", "--exact-match"], text=True).strip()
if tag != "v0.23.5":
    raise SystemExit("Unexpected Hermes release: review before installing.")
if subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True).strip():
    raise SystemExit("The Hermes checkout is modified; review before installing.")
base = Path(os.environ["FAKECHROOT_BASE"])
cache = base.parent / "run/nexo-uv-cache"
cache.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, UV_CACHE_DIR=str(cache), UV_PYTHON_DOWNLOADS="never", UV_LINK_MODE="copy", UV_PROJECT_ENVIRONMENT=str(dest))
subprocess.run([str(uv), "sync", "--locked", "--no-default-groups", "--no-install-project", "--python", "/usr/bin/python", "--link-mode", "copy"], cwd=repo, env=env, check=True)
py = dest / "bin/python"
subprocess.run([str(py), "-c", "import openai,pydantic,cryptography,psutil"], cwd=repo, check=True)
subprocess.run([str(py), "-m", "hermes_cli.main", "--version"], cwd=repo, check=True)
launcher = home / ".local/bin/hermes"
launcher.parent.mkdir(parents=True, exist_ok=True)
if not launcher.exists() and not launcher.is_symlink():
    launcher.write_text('#!/bin/bash\ncd "$HOME/.hermes/hermes-agent" || exit 1\nexec "$HOME/.local/share/nexo-install/hermes-core-venv/bin/python" -m hermes_cli.main "$@"\n')
    launcher.chmod(0o755)
print("Core validated. Existing launchers and credentials preserved.")
