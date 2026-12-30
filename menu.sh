if [ "${1:-}" = wb-return ]; then
 u=/run/media/usb
 [ -f "$u/StartWB.txt" ] || exit 0
 mode=$(cat "$u/StartWB.txt")
 case "$mode" in select|start) ;; *) exit 0;; esac
 mkdir /tmp/wb-return-once || exit 0
 exec >>"$u/StartWB.log" 2>&1
 date
 echo "AutoNet RC2 $mode"
 menu(){
  [ -f "$u/StartWB.txt" ] && [ "$(cat "$u/StartWB.txt")" = "$mode" ] || return 1
 }
 menu || { echo "menu not ready"; exit 0; }
 dev=
 main=
 for p in /sys/class/input/event*/device; do
  [ -f "$p/id/vendor" ] || continue
  [ "$(cat "$p/id/vendor")-$(cat "$p/id/product")" = 1c59-fe01 ] || continue
  e=${p%/device}
  e=${e##*/}
  phys=$(cat "$p/phys")
  mask=$(cat "$p/capabilities/key")
  echo "$e $phys $mask"
  case "$mask" in *ffffffe|*fffffff) ;; *) continue;; esac
  case "$mask" in *[13579bdf]???????) ;; *) continue;; esac
  case "$phys" in */input0) main=${main:+multiple}; main=${main:-/dev/input/$e};; esac
  if [ -n "$dev" ]; then dev=multiple; else dev=/dev/input/$e; fi
 done
 if [ "$dev" = multiple ]; then dev=$main; fi
 echo "selected $dev"
 [ -c "$dev" ] && [ -w "$dev" ] || { echo "no keyboard"; exit 0; }
 now(){
  read t rest </proc/uptime || exit 1
  a=${t%.*}; b=${t#*.}
  ms=$((a*100+1$b-100))
 }
 now
 base=$ms
 echo "begin $base cs"
 m=
 for p in /proc/1/root/../proc/[0-9]*/comm; do
  [ -r "$p" ] && read name <"$p" && [ "$name" = manhattan ] || continue
  m=${p%/comm}
  break
 done
 owns(){
  [ -n "$m" ] && [ -r "$m/comm" ] && read name <"$m/comm" && [ "$name" = manhattan ] || return 2
  read id name state rest <"$m/stat" || return 2
  case $state in R|S) ;; *) return 1;; esac
  [ -r "$m/fd" ] || return 2
  for f in "$m"/fd/*; do
   [ "$f" -ef "$dev" ] && return 0
  done
  return 1
 }
 last=x; edge=0; reason=timer
 while :; do
  now
  age=$((ms-base))
  owns; v=$?
  if [ "$v" != "$last" ]; then
   echo "$ms cs keyboard=$v"
   edge=0
   if [ "$v" = 0 ]; then edge=$ms; fi
   last=$v
  fi
  if [ "$edge" -gt 0 ] && [ "$age" -ge 150 ] && [ $((ms-edge)) -ge 100 ]; then reason=keyboard; break; fi
  [ "$age" -lt 700 ] || break
  usleep 100000 || exit 1
 done
 echo "$ms cs $reason"
 [ "$reason" = keyboard ] && menu && owns || exit 0
 exec 7>"$dev" || exit 1
 key(){
  printf "\000\000\000\000\000\000\000\000\001\000$1\000$2\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000" >/tmp/wb-return-once/ev && cat /tmp/wb-return-once/ev >&7
 }
 tap(){
  key "$1" '\001' || exit 1
  usleep 120000
  key "$1" '\000' || exit 1
  usleep 400000 || exit 1
 }
 tap '\147'
 date
 echo up1
 if [ "$mode" = start ] && menu; then owns || exit 0; tap '\034'; echo return; fi
 sleep 5
 echo "finished"
 exit 0
fi
