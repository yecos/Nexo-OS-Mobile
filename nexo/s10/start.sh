#!/bin/bash
export QT_QUICK_BACKEND=software QT_QPA_PLATFORM=wayland QS_DISABLE_FILE_WATCHER=1
python "$HOME/.config/nexo-s10/catalog.py" >>"$HOME/.config/nexo-s10/catalog.log" 2>&1
sleep 3
python "$HOME/.config/nexo-s10/desktop-tools.py" status-loop "$$" >/dev/null 2>&1 &
exec quickshell -n -p "$HOME/.config/nexo-s10" >>"$HOME/.config/nexo-s10/startup.log" 2>&1
