#!/usr/bin/env python3
"""Install selected Nexo ARM64 user-space tools, without system package changes."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
APPDIR = HOME / ".local/share/nexo-app-center"
BIN = HOME / ".local/bin"
DESKTOP = HOME / ".local/share/applications"
MICRO_URL = "https://github.com/micro-editor/micro/releases/download/v2.0.15/micro-2.0.15-linux-arm64.tar.gz"
MICRO_SHA = "5ca127857bf5500be3879f1a70b27556e737a49da04a1be5334de9e8e8781ad9"

def install_file(path, data, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() == data:
            return
        backup = path.with_name(path.name + ".before-nexo-install")
        if not backup.exists():
            shutil.copy2(path, backup)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    tmp.chmod(mode)
    tmp.replace(path)

def desktop(name, display, args, icon):
    # User home is a local filesystem path, not an externally supplied command.
    command = " ".join('"' + str(a).replace("\\", "\\\\").replace('"', '\\"').replace('%', '%%') + '"' for a in args)
    data = f"[Desktop Entry]\nType=Application\nName={display}\nExec={command}\nIcon={icon}\nTerminal=false\nCategories=Development;Utility;\n"
    install_file(DESKTOP / name, data.encode())

def micro():
    target = BIN / "micro"
    if not target.exists():
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "micro.tar.gz"
            with urllib.request.urlopen(MICRO_URL, timeout=60) as source, p.open("wb") as out:
                shutil.copyfileobj(source, out)
            with p.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != MICRO_SHA:
                    raise RuntimeError("Micro checksum mismatch")
            with tarfile.open(p) as t:
                member = t.getmember("micro-2.0.15/micro")
                if not member.isfile():
                    raise RuntimeError("Invalid binary")
                install_file(target, t.extractfile(member).read(), 0o755)
    subprocess.run([str(target), "-version"], check=True, timeout=10)
    desktop("nexo-micro.desktop", "Micro", ["foot", "-e", target], "accessories-text-editor")

def center():
    subprocess.run(["python", "-c", 'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk'], check=True)
    compile((ROOT / "app-center.py").read_bytes(), "app-center.py", "exec")
    json.loads((ROOT / "apps.json").read_text())
    install_file(APPDIR / "app-center.py", (ROOT / "app-center.py").read_bytes())
    install_file(APPDIR / "app-center-manifest.json", (ROOT / "apps.json").read_bytes())
    desktop("nexo-app-center.desktop", "Nexo App Center", ["/usr/bin/python", APPDIR / "app-center.py"], "system-software-install")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Perform installation; default is preview")
    parser.add_argument("--micro", action="store_true")
    parser.add_argument("--center", action="store_true")
    args = parser.parse_args()
    if not (args.micro or args.center):
        args.micro = args.center = True
    print("User-space only:", ", ".join(n for n, ok in [("Micro", args.micro), ("Nexo App Center", args.center)] if ok))
    if not args.apply:
        print("Preview: no changes. Use --apply to install.")
        return
    if platform.machine() != "aarch64":
        raise SystemExit("Expected Linux ARM64")
    if args.micro:
        micro()
    if args.center:
        center()
    catalog = HOME / ".config/nexo-s10/catalog.py"
    if catalog.is_file():
        subprocess.run(["python", str(catalog)], timeout=20, check=True)
    print("Done. Existing system packages unchanged.")
if __name__ == "__main__":
    main()
