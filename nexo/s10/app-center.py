#!/usr/bin/env python3
"""Native GTK3 Nexo application center. Read-only package inventory."""
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,Gdk,Gio
import json, subprocess, shutil
from pathlib import Path
home=Path.home()
base=Path(__file__).resolve().parent
manifest=json.loads((base/'app-center-manifest.json').read_text())['applications']
labels={'gui-verified':'Interfaz verificada','server-verified':'Servidor verificado','version-verified':'Versión verificada','verified-cli':'CLI verificada','verified-core-chat':'Chat verificado','installed':'Instalado','repository-available':'En repositorio','dependency-blocked':'Bloqueado','untested':'Por probar','experimental':'Experimental','partial-bootstrap':'Instalación parcial'}
desktop={'Nexo Code (VS Code Web)':'nexo-code.desktop','Geany':'geany.desktop','Micro':'nexo-micro.desktop','Nexo App Center':'nexo-app-center.desktop','Hermes Workspace (Web)':'nexo-hermes-webapp.desktop','Hermes Agent':'nexo-hermes.desktop','ChatGPT Desktop':'chatgpt.desktop','Visual Studio Code':'code.desktop'}
class App(Gtk.Window):
 def __init__(self):
  super().__init__(title="Nexo App Center")
  self.set_default_size(760,620);self.connect('destroy',Gtk.main_quit)
  self.installed={a.get_id():a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id()}
  self.packages=[]
  box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14);box.set_border_width(14);self.add(box)
  top=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=3);box.pack_start(top,False,False,0)
  heading=Gtk.Label(label="NEXO / App Center",xalign=0);heading.set_line_wrap(True);heading.get_style_context().add_class('heading');top.pack_start(heading,True,True,0)
  badge=Gtk.Label(label="ARCH LINUX · ARM64");badge.get_style_context().add_class('muted');badge.set_line_wrap(True);badge.set_xalign(0);top.pack_start(badge,False,False,0)
  sub=Gtk.Label(label="Aplicaciones verificadas, herramientas instaladas y catálogo de paquetes.",xalign=0);sub.set_line_wrap(True);sub.get_style_context().add_class('muted');box.pack_start(sub,False,False,0)
  self.mode=Gtk.ComboBoxText()
  for s in ['Selección Nexo','Aplicaciones instaladas','Paquetes disponibles']:self.mode.append_text(s)
  self.mode.set_active(0);self.mode.connect('changed',self.refresh)
  controls=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6);box.pack_start(controls,False,False,0);controls.pack_start(self.mode,False,False,0)
  self.search=Gtk.SearchEntry();self.search.set_placeholder_text("Buscar aplicaciones…");self.search.connect('search-changed',self.refresh);controls.pack_start(self.search,True,True,0)
  scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);box.pack_start(scroll,True,True,0)
  self.rows=Gtk.ListBox();self.rows.set_selection_mode(Gtk.SelectionMode.NONE);scroll.add(self.rows)
  self.status=Gtk.Label(xalign=0);self.status.set_line_wrap(True);self.status.get_style_context().add_class('muted');box.pack_end(self.status,False,False,0)
  self.refresh()
 def launch(self,_,app):
  try:app.launch([],None);self.status.set_text('Aplicación abierta.')
  except Exception as e:self.status.set_text(str(e))
 def info(self,_,pkg):
  if pkg.startswith('-'):return
  try:r=subprocess.run(['pacman','-Si',pkg],capture_output=True,text=True,timeout=4)
  except Exception as e:self.status.set_text(str(e));return
  d=Gtk.MessageDialog(transient_for=self,flags=Gtk.DialogFlags.MODAL,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.CLOSE,text=pkg)
  d.format_secondary_text((r.stdout or r.stderr)[:3000]);d.run();d.destroy()
 def addrow(self,name,desc,status,app=None,pkg=None):
  row=Gtk.Box(spacing=12);row.set_border_width(10);row.get_style_context().add_class('app-row')
  ico=Gtk.Image.new_from_gicon(app.get_icon() if app and app.get_icon() else Gio.ThemedIcon.new('application-x-executable'),Gtk.IconSize.DIALOG);row.pack_start(ico,False,False,0)
  col=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4);row.pack_start(col,True,True,0)
  title=Gtk.Label(label=name,xalign=0);title.set_line_wrap(True);title.get_style_context().add_class('app-name');col.pack_start(title,False,False,0)
  detail=Gtk.Label(label=desc,xalign=0);detail.set_line_wrap(True);detail.set_max_width_chars(45);detail.get_style_context().add_class('muted');col.pack_start(detail,False,False,0)
  actions=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=3);col.pack_start(actions,False,False,0)
  state=Gtk.Label(label=status,xalign=0);state.get_style_context().add_class('state');actions.pack_start(state,True,True,0)
  if app or pkg:
   button=Gtk.Button(label='Abrir' if app else 'Detalles')
   button.connect('clicked',self.launch if app else self.info,app or pkg);button.set_halign(Gtk.Align.START);actions.pack_start(button,False,False,0)
  self.rows.add(row)
 def refresh(self,*_):
  for r in self.rows.get_children():self.rows.remove(r)
  q=self.search.get_text().casefold() if hasattr(self,'search') else ''
  mode=self.mode.get_active();count=0
  if mode==0:
   for a in manifest:
    n=a['name'];desc=a.get('note','Aplicación Linux ARM64')
    if q not in (n+' '+desc).casefold():continue
    app=self.installed.get(desktop.get(n,''));pkg=a.get('package') if a.get('status')=='repository-available' else None
    self.addrow(n,desc,labels.get(a.get('status'),a.get('status','')),app,pkg);count+=1
  elif mode==1:
   for a in sorted(self.installed.values(),key=lambda x:x.get_display_name().casefold()):
    if q not in a.get_display_name().casefold():continue
    self.addrow(a.get_display_name(),a.get_description() or a.get_executable() or '','Instalado',a);count+=1
  else:
   if not self.packages:
    try:self.packages=sorted(set(subprocess.check_output(['pacman','-Slq'],text=True,timeout=6).splitlines()))
    except Exception:self.packages=[]
   matches=[n for n in self.packages if q in n.casefold()]
   for n in matches[:100]:self.addrow(n,'Disponibilidad no garantiza compatibilidad','Repositorio',pkg=n)
   count=len(matches)
  self.rows.show_all();self.status.set_text(f'{count} resultados'+(' · muestra hasta 100; usa el buscador' if mode==2 else '')+'  |  Sin cambios en paquetes del sistema')
css=Gtk.CssProvider()
try:palette=json.loads((home/'.config/nexo-s10/catalog.json').read_text())['palette']
except Exception:palette={}
bg=palette.get('background','#1a1b26');fg=palette.get('foreground','#c0caf5');ac=palette.get('accent','#7aa2f7');raised=palette.get('lighter_background','#24283b')
css.load_from_data(f'window,list {{background:{bg};color:{fg};}} .heading {{font-size:26px;font-weight:bold;color:{ac};}} .muted {{opacity:0.78;}} .app-name {{font-weight:bold;font-size:15px;}} .app-row {{border-bottom:1px solid {raised};}} .state {{color:{ac};font-size:11px;}}'.encode())
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
if __name__=='__main__':
 app=App();app.show_all();Gtk.main()
