"""Opt-in, reversible cache compatibility test for Hermes on Andromarchy.
Does not replace system libraries or disable kernel security.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", type=Path, default=Path.home()/".hermes/hermes-agent")
    p.add_argument("--install", action="store_true")
    args = p.parse_args()
    base = Path(os.environ["FAKECHROOT_BASE"])
    cache = base.parent/"run"/"nexo-uv-cache"
    cache.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, NEXO_UV_CACHE=str(cache), UV_CACHE_DIR=str(cache), UV_LINK_MODE="copy")
    uv = Path.home()/".hermes/tools/uv-0.13.5-linux-arm64/uv"
    subprocess.run([str(uv),"--cache-dir",str(cache),"python","find","--system","--no-project","/usr/bin/python"], cwd="/", env=env, check=True)
    if not args.install:
        return
    # The caller must run this against an unmodified checkout and ensure no other PM install is active.
    source = args.repo/"pm/packages.py"
    original = source.read_text()
    needle = '    return get_default_hermes_root() / "cache" / "uv"'
    if original.count(needle) != 1:
        raise RuntimeError("Unexpected Hermes PM source; review before adapting.")
    backup = source.with_name("packages.py.nexo-original")
    if backup.exists():
        raise RuntimeError("Existing backup; restore or review it before continuing.")
    backup.write_text(original)
    try:
        source.write_text(original.replace(needle, '    import os\n    override = os.environ.get("NEXO_UV_CACHE")\n    if override:\n        return Path(override)\n'+needle))
        subprocess.run([sys.executable,"-m","pm.cli","install","--without","agent-browser","--without","cua-driver"],cwd=args.repo,env=env,check=True)
    finally:
        source.write_text(original)
        backup.unlink()

if __name__ == "__main__":
    main()
