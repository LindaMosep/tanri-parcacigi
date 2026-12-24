#!/bin/bash
# Tanri Parcacigi'ni PC uygulamasi olarak acar; aciksa one getirir. Tarayici cubuklari harita-profil/chrome/userChrome.css ile gizli.
B="Tanrı Parçacığı"; U=kai-harita
python3 -I "$(dirname "$(readlink -f "$0")")/baslat.py" >/dev/null
curl -s -o /dev/null -m 2 http://127.0.0.1:8795/ || systemd-run -q --user --collect --unit=kai-masa -p WorkingDirectory="$HOME/Projects/masa-ozel" "$(command -v node)" sunucu.mjs
if systemctl --user is-active -q $U; then
  js=$(mktemp "$XDG_RUNTIME_DIR/tp-XXXX.js"); echo "workspace.windowList().forEach(function(w){if(w.normalWindow&&/^$B/.test(w.caption)){w.minimized=false;workspace.activeWindow=w}});" > "$js"
  n=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$js" tp$$) && qdbus6 org.kde.KWin "/Scripting/Script$n" org.kde.kwin.Script.run; sleep .5; qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript tp$$ >/dev/null; rm -f "$js"; exit
fi
for i in $(seq 60); do curl -s -o /dev/null -m 2 http://127.0.0.1:8795/ && break; sleep 1; done
exec systemd-run -q --user --collect --unit=$U --setenv=MOZ_ENABLE_WAYLAND=1 --setenv=MOZ_APP_REMOTINGNAME=tanri-parcacigi env -u LD_LIBRARY_PATH /snap/firefox/current/usr/lib/firefox/firefox --name tanri-parcacigi --profile "$HOME/harita-profil" --no-remote http://127.0.0.1:8795/
