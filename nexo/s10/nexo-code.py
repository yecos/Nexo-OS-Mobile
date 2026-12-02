#!/usr/bin/env python3
"""Start code-server in the Andromarchy guest, on loopback with password authentication."""
import os, secrets, subprocess, sys
from pathlib import Path
home=Path.home()
exe=home/'.local/share/nexo-install/code-server-4.146.0-linux-arm64/bin/code-server'
config=home/'.config/nexo-code/config.yaml'
if not exe.is_file():
    raise SystemExit("code-server ARM64 is not installed.")
config.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
if not config.exists():
    with os.fdopen(os.open(config,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:
        f.write('bind-addr: 127.0.0.1:18791\nauth: password\npassword: '+secrets.token_urlsafe(24)+'\ncert: false\n')
config.chmod(0o600)
workspace=home/'Projects'
workspace.mkdir(exist_ok=True)
print("Nexo Code · Linux ARM64",flush=True)
print("Abre http://127.0.0.1:18791 en un navegador del mismo dispositivo.",flush=True)
print("La contraseña local está en "+str(config),flush=True)
print("Ctrl+C detiene el servidor. No se publica en la red.",flush=True)
os.execv(str(exe),[str(exe),'--config',str(config),'--bind-addr','127.0.0.1:18791','--auth','password',str(workspace)])
