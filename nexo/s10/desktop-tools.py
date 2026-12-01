#!/usr/bin/env python
from pathlib import Path
import os,sys,json,subprocess,time,re
base=Path.home()/'.config/nexo-s10'
runtime=Path(os.environ.get('XDG_RUNTIME_DIR','/tmp'))/'nexo-s10'
runtime.mkdir(mode=0o700,exist_ok=True)
def run(args,timeout=4,**kw):
 return subprocess.run(args,capture_output=True,text=True,timeout=timeout,**kw)
def atomic(p,obj):
 tmp=p.with_suffix('.tmp')
 with open(tmp,'w',opener=lambda path,flags:os.open(path,flags,0o600)) as f:json.dump(obj,f,ensure_ascii=False)
 tmp.replace(p)
def read(p):
 try:return p.read_text().strip()
 except OSError:return ''
def status():
 b=Path('/sys/class/power_supply/battery')
 try:net=json.loads(run(['ip','-j','addr']).stdout)
 except Exception:net=[]
 wifi=any(x.get('ifname','').startswith('wlan') and x.get('operstate')=='UP' and any(a.get('family')=='inet' for a in x.get('addr_info',[])) for x in net)
 data=dict(battery=read(b/'capacity'),charging=read(b/'status')=='Charging',temperature=read(b/'temp'),wifi=wifi)
 atomic(base/'status.json',data)
def clip():
 p=base/'clipboard-session.json'
 try:items=json.loads(p.read_text())
 except Exception:items=[]
 action=sys.argv[1]
 if action=='clip-clear':items=[]
 elif action=='clip-save':
  types=run(['wl-paste','--list-types']).stdout.lower()
  if 'password' in types or 'sensitive' in types: return
  r=run(['wl-paste','--no-newline','--type','text'])
  if r.returncode or not r.stdout.strip() or len(r.stdout)>8192:return
  items=[r.stdout]+[x for x in items if x!=r.stdout]
  items=items[:20]
 elif action=='clip-copy':
  i=int(sys.argv[2])
  if 0<=i<len(items):subprocess.run(['wl-copy','--type','text/plain'],input=items[i],text=True,check=True,timeout=5)
  return
 atomic(p,items)
def packages():
 mode=sys.argv[2] if len(sys.argv)>2 else 'browse'
 cmd=['pacman','-Qq'] if mode=='installed' else ['pacman','-Slq']
 r=run(cmd,15)
 if r.returncode:print(r.stderr);input('Enter para salir');return
 names=sorted(set(r.stdout.splitlines()))
 pick=subprocess.run(['fzf','--prompt=Arch ARM > ','--header=Buscar paquete · Enter para información'],input='\n'.join(names),stdout=subprocess.PIPE,text=True)
 name=pick.stdout.strip()
 if pick.returncode or name not in names:return
 subprocess.run(['pacman','-Qi' if mode=='installed' else '-Si',name])
 print('\nAndromarchy utiliza paquetes adaptados. No se actualizarán ni eliminarán componentes automáticamente.')
 if mode=='browse':
  print('Para instalar aplicaciones, usa GNOME Software o consulta las instrucciones de Andromarchy.')
 input('\nEnter para cerrar')
if sys.argv[1]=='status':status()
elif sys.argv[1]=='status-loop':
 owner=int(sys.argv[2]) if len(sys.argv)>2 else os.getppid()
 while Path('/proc',str(owner)).exists():
  try:status()
  except Exception:pass
  time.sleep(20)
elif sys.argv[1].startswith('clip-'):clip()
elif sys.argv[1]=='packages':packages()
