import json,os,sys,shlex,tomllib,shutil,subprocess,re
from pathlib import Path
import gi
from gi.repository import Gio
try:
 gi.require_version("Gtk","3.0")
 from gi.repository import Gtk
 Gtk.init([])
 icon_theme=Gtk.IconTheme.get_default()
except Exception: icon_theme=None
base=Path.home()/'.config/nexo-s10'
out=base/'catalog.json'
old=json.loads(out.read_text()) if out.exists() else {}
state=Path.home()/'.local/state/omarchy/current'
default=(state/'theme.name').read_text().strip()
themes={p.name:p for p in Path('/usr/share/omarchy/themes').iterdir() if (p/'colors.toml').is_file()}
theme=old.get('theme',default)
if len(sys.argv)>2 and sys.argv[1]=='theme' and sys.argv[2] in themes:theme=sys.argv[2]
if theme not in themes:theme=default
folder=themes.get(theme,state/'theme')
palette=tomllib.loads((folder/'colors.toml').read_text())
backgrounds=sorted(p for p in (folder/'backgrounds').glob('*') if p.suffix.lower() in ('.png','.webp','.jpg','.jpeg','.bmp'))
idx=old.get('wallIndex',0) if old.get('theme')==theme else 0
if len(sys.argv)>1 and sys.argv[1]=='wallpaper':idx+=1
if backgrounds:
 idx%=len(backgrounds); wallpaper=backgrounds[idx].as_uri()
else:wallpaper=(state/'background').as_uri()
apps=[]
for a in Gio.AppInfo.get_all():
 if not a.should_show() or not a.get_id():continue
 aid=a.get_id();exe=a.get_executable();cmd='gtk-launch '+shlex.quote(aid)
 if aid=='org.gnome.Nautilus.desktop':cmd='env GSK_RENDERER=cairo nautilus --new-window'
 elif aid=='org.gnome.Software.desktop':cmd='env GSK_RENDERER=cairo gnome-software'
 elif aid in ('nvim.desktop','vim.desktop','btop.desktop','htop.desktop','lstopo.desktop'):cmd='foot -e '+shlex.quote(exe)
 elif aid=='brave-origin.desktop':cmd='brave-origin'
 elif aid=='foot.desktop':cmd='foot'
 icon=a.get_icon()
 names=icon.get_names() if isinstance(icon,Gio.ThemedIcon) else []
 image=''
 if isinstance(icon,Gio.FileIcon):
  f=icon.get_file().get_path()
  if f and Path(f).is_file():image=Path(f).as_uri()
 elif icon_theme:
  for n in names:
   try:
    info=icon_theme.lookup_icon(n,48,0)
    if info and info.get_filename():
     image=Path(info.get_filename()).as_uri();break
   except Exception:pass
 glyph={'org.gnome.Nautilus.desktop':'󰉋','brave-origin.desktop':'󰖟','foot.desktop':'󰆍','nvim.desktop':'󰷈','btop.desktop':'󰍛','org.gnome.Software.desktop':'󰏖','mpv.desktop':'󰕧'}.get(aid,'󰀻')
 apps.append(dict(id=aid,name=a.get_display_name(),detail=(a.get_description() or exe or '')[:90],icon=names[0] if names else '',image=image,glyph=glyph,cmd=cmd))
apps.sort(key=lambda a:a['name'].casefold())
rows=[dict(name=n.replace('-',' ').title(),detail='Tema Omarchy · '+('Activo' if n==theme else 'Seleccionar'),glyph='󰏘',cmd='python /root/.config/nexo-s10/catalog.py theme '+shlex.quote(n),stay=True,image=(themes[n]/'preview.png').as_uri() if (themes[n]/'preview.png').exists() else '') for n in sorted(themes)]
triggers=[dict(name='Terminal',detail='Abrir terminal',glyph='󰆍',cmd='foot'),dict(name='Monitor de recursos',detail='CPU y memoria',glyph='󰍛',cmd='foot -e btop')]
if shutil.which('grim'):
 triggers.append(dict(name='Captura de pantalla',detail='Guardar en Pictures',glyph='󰄀',cmd="bash -c 'mkdir -p ~/Pictures; grim ~/Pictures/capture-$(date +%Y%m%d-%H%M%S).png'"))
if shutil.which('wl-paste'):
 triggers.append(dict(name='Portapapeles',detail='Ver contenido de texto',glyph='󰅌',cmd="foot -e bash -c 'wl-paste; read -r'"))
bindings=[]
try:
 for a in json.loads(subprocess.check_output(['hyprctl','binds','-j'],timeout=3)):
  if not a.get('description'):continue
  mods='+'.join(n for bit,n in [(64,'SUPER'),(1,'SHIFT'),(4,'CTRL'),(8,'ALT')] if a.get('modmask',0)&bit)
  k=a.get('key') or ('code:'+str(a.get('keycode')))
  bindings.append(dict(name=(mods+'+' if mods else '')+k,detail=a['description'],glyph='󰌌'))
except Exception:pass
# Write color-only overrides for terminal and window borders. Keep original files intact.
def color(key, fallback):
 v=str(palette.get(key,fallback))
 return v[1:] if re.fullmatch(r'#[0-9a-fA-F]{6}',v) else fallback[1:]
bg=color('background','#1a1b26'); fg=color('foreground','#a9b1d6'); ac=color('accent','#7aa2f7')
foot='[colors-dark]\nforeground='+fg+'\nbackground='+bg+'\n'
for i,key in enumerate(['background','red','green','yellow','blue','magenta','cyan','foreground']):
 foot+='regular'+str(i)+'='+color(key,'#'+fg)+'\n'
for i,key in enumerate(['dark_foreground','bright_red','bright_green','bright_yellow','bright_blue','bright_magenta','bright_cyan','bright_foreground']):
 foot+='bright'+str(i)+'='+color(key,'#'+fg)+'\n'
foot+='selection-background='+color('selection','#292e42')+'\nselection-foreground='+fg+'\ncursor='+bg+' '+ac+'\n'
(base/'theme-foot.ini').write_text(foot)
(base/'theme-hypr.lua').write_text('hl.config({general={col={active_border="rgba('+ac+'ff)",inactive_border="rgba('+color('muted','#565f89')+'aa)"}},group={col={border_active="rgba('+ac+'ff)",border_inactive="rgba('+color('muted','#565f89')+'aa)"}}})\n')
if len(sys.argv)>2 and sys.argv[1]=='theme':
 subprocess.run(['hyprctl','reload'],timeout=5,capture_output=True)
 subprocess.run(['gsettings','set','org.gnome.desktop.interface','color-scheme','prefer-light' if palette.get('mode')=='light' else 'prefer-dark'],timeout=5,capture_output=True)
data=dict(bindings=bindings,triggers=triggers,theme=theme,palette=palette,wallIndex=idx,wallpaper=wallpaper,apps=apps,themes=rows)
tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=True));tmp.replace(out)
