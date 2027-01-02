#!/bin/bash
# The scenarios behind docs/TEST_REPORT.md. Pictures of the display, mmu.log, uart.log and trace.csv end up in run/<name>/.
#
# usage: scenarios.sh <scenario> [arguments]       several at once are fine, one core each
# settings: on = sensor at the gears, tube = sensor on the tube, off = the MMU has never been on, single = the MMU has been switched off, sensor at the gears
#
#   memories                   run this one first: memories of the printer for all the others
#   question                   the MMU switched on for the first time, NO = sensor on the tube, then off and on again, then the sensor off
#   print <file> [setting]     from the first line to the last one, then where the filament tips have been
#   runout [setting] [slip]    the spool gets empty during a print, a new one comes (single: first nobody does) | the rest gets stuck in the nozzle
#   change                     Filament Change in the Tune menu
#   load                       Load Filament with the MMU off and the sensor at the gears, nobody inserts any
#   material [none]            the file wants another material than slot 2 has: a warning, nothing when the slot is corrected | has no material set
#   cable [on|tube] [late]     cable out during a toolchange, DISABLE MMU, a filament loaded by hand | the old filament already out of the gears
#   noise                      cable out for a while, then every 7th byte on it broken
#   miss | hold | cutter       the gears miss the filament | do not let go of it | miss it until the MMU cuts the tip
#   stuck                      the filament gets stuck in the tube behind the gears until somebody frees it
#   broken                     the filament sensor sees a filament all the time until somebody mends it
#   menu                       the Filament MMU menu and the Loading Test
#   home                       the home screen, pictures of its tiles
#   names [setting]            a file with Czech letters in its name
#   czech [code...]            the menu switched to Czech, then all errors of the MMU, or just some
#   errors [code...]           all errors of the MMU, or just some
#   network                    PrusaLink and our stand-in for Prusa Connect: files, a print, pause, an error of the MMU solved from there
#   abort                      the print stopped from Prusa Connect in the middle of a load
#   crash [czech]              an instruction that does not exist, a mistake the firmware finds in itself, a broken thermistor
#   calibration [loaded]       first layer calibration with nothing loaded | with a filament of the MMU loaded, UNLOAD changes it
#   sensor [setting]           filament sensor calibration, the extruder pulls the filament in when the sensor watches its gears
#   power [mm] [YES|NO]        power cut with the tip that far from the MMU, the same print again, the answer to Unload filament now?
#
# environment: FW = build directory with `firmware` and `firmware.bbf`, BOOT = bootloader.bin, SIM and MMU_EMULATOR see README.md
here=$(dirname "$(realpath "$0")"); E=$here/mmu_emulator R=$here/run G=$here/gcode
export EXACT=1 SIM=${SIM:-$here/mini404-src/build/qemu-system-buddy} MMU_EMULATOR=${MMU_EMULATOR:-$here/mmu_emulator.elf}
FW=${FW:-$here/../src/build/mini-en-cs_release_boot} BOOT=${BOOT:-$(ls "$here"/../src/.dependencies/bootloader-mini-*/bootloader.bin 2> /dev/null | tail -1)}

say() { echo "$(date +%T) $*"; }
die() { say "FAILED: $*, see failed.png"; python3 "$E/simctl.py" "$D" "shot $D/failed.png"; stop; exit 1; }
ctl() { python3 "$E/simctl.py" "$D" "$@" || die "$1"; }
stop() { pkill -f -- "-gdb tcp::$port "; pkill -f "fake_connect.py $((port + 1000)) "; sleep 0.5; }
shot() { ctl "shot $D/$1.png"; say "picture $1.png"; }
heat() { ctl "wait ${2:-0}" "thermistor::Set(60)" "wait 1" "thermistor::Set(130)" "wait 1" "thermistor::Set($1)"; }
# until_file <pattern> <file> [count]
until_file() { local i n; for i in $(seq 1500); do n=$(grep -cs -- "$1" "$D/$2"); [ "${n:-0}" -ge "${3:-1}" ] && return; sleep 0.3; done; die "no $1 in $2"; }
# until_tip <slot> <mm>
until_tip() { local i; for i in $(seq 1500); do tail -1 "$D/trace.csv" | awk -F, -v c=$(($1 + 2)) -v mm="$2" '{exit !($c > mm)}' && return; sleep 0.2; done; die "the filament has not got to $2 mm"; }
# place <nozzle|gears|sensor>: its distance from the start of the path [mm]
place() { sed -n "s/.*$1 at \([0-9]*\).*/\1/p" "$D/mmu.log"; }
debug() { timeout 60 gdb-multiarch -q -batch -ex "set confirm off" -ex "set language c++" -ex "target remote :$port" "$@" -ex detach "$FW/firmware" 2>&1; }

# gcode <line>...: put them into the queue, right in the task of Marlin
gcode() {
  local a=() g
  for g in "$@"; do
    a+=(-ex "set {char[96]}0x1000ff80 = \"${g//\"/\\\"}\"" -ex "call ((void(*)(const char*))'marlin_server::enqueue_gcode(char const*)')((const char*)0x1000ff80)")
  done
  debug -ex "tbreak *'manage_inactivity()'" -ex c "${a[@]}" > "$D/gdb.log"
}

# setting <name> <byte> [offset]: change a setting in RAM only
setting() {
  debug -ex "set \$o = (long)&((config_store_ns::CurrentStore *)0)->mmu2_gears_to_nozzle_mm" -ex "find /b1 0x20000000, 0x2001fff0, 0x54, 0x01, $sensor" \
    -ex "set {unsigned char}(\$_ - \$o + (long)&((config_store_ns::CurrentStore *)0)->$1 + ${3:-0}) = $2" > "$D/gdb.log"
}

# boot <name> <memories> [file] [emulator arguments]: the printer at the home screen, the file on the USB stick
boot() {
  D=$R/$1 port=$((3333 + $(printf %s "$1" | cksum | cut -d' ' -f1) % 500))
  # two scenarios at once must not share the port: the stop of one would kill the other
  while pgrep -f -- "-gdb tcp::$port " > /dev/null; do port=$((port + 7)); done; local memories=$2 file=$3; shift 3
  stop 2> /dev/null; rm -rf "$D"; mkdir -p "$D/usb"; cp "$FW/firmware.bbf" "$D/usb/"
  t=${NAME:-t}.${file##*.}; [ -n "$file" ] && { cp "$file" "$D/usb/$t" || die "no file $file"; }
  local network=""; if [ "$scenario" = network ] || [ "$scenario" = abort ]; then
    printf '[service::connect]\r\nhostname = 10.0.2.2\r\nport = %s\r\ntls = false\r\ntoken = 12345678901234567890\r\n' $((port + 1000)) > "$D/usb/prusa_printer_settings.ini"
    setsid python3 "$here/net/fake_connect.py" $((port + 1000)) "$D" > "$D/connect.err" 2>&1 &
    network="-netdev user,id=mini-eth,hostfwd=tcp:127.0.0.1:$((port + 2000))-:80 -global stm32f4xx-ethernet.connected=true"
  fi
  mode=$memories; [ "$mode" = single ] && memories=on
  case $memories in on | power*) sensor=0 ;; *) sensor=165 ;; esac
  [ -n "$memories" ] && { cp "$R/memories/$memories"/* "$D/" || die "run 'scenarios.sh memories' first"; }
  python3 "$E/mkimg.py" "$BOOT" "$FW/firmware.bbf" "$D/fw.bin" || die "no firmware or no bootloader"
  SIM_ARGS="-gdb tcp::$port $network" setsid "$E/simrun.sh" "$D" fw.bin 20000 --sensor-to-gears $sensor "$@" > /dev/null 2>&1 &
  sleep 5; [ -n "$memories" ] || ctl "expect SELECT LANGUAGE" "select English" "expect Hi, this" push "wait 2" "select Done" "expect No network" "button OK"
  [ -z "$memories" ] || ctl "expect Hi, this" push
  ctl "wait 1.5" "expect selftest" "wait 0.7" "twist -1" "wait 1" push "expect Please complete" "wait 0.7" push "expect Preheat"
  [ "$memories" = off ] || [ -z "$memories" ] || until_file "R22 A" uart.log
  [ "$mode" = single ] && gcode "M709 S0"
}

# speak_czech: switch the language in the menu
speak_czech() { ctl "twist -4" "wait 1" push "wait 2" "select Language" "wait 2" "select Language" "wait 2" "select tina" "wait 3"; }

# connect <JSON> | answer <button> | state <what>: a command from Prusa Connect | an answer to the dialog on the display | wait until the printer says it is there
connect() { echo "{\"command\": $1}" >> "$D/connect.cmd"; }
answer() { connect '"DIALOG_ACTION", "kwargs": {"dialog_id": '"$(grep -o '"dialog_id":[0-9]*' "$D/connect.log" | tail -1 | cut -d: -f2)"', "button": "'"$1"'"}'; }
state() { until_file "\"state\":\"$1\"" connect.log $(($(grep -c "\"state\":\"$1\"" "$D/connect.log") + 1)); say "Prusa Connect sees $1"; }

# online: load the settings of our stand-in for Prusa Connect from the USB stick
online() {
  ctl "twist -4" "wait 1" push "wait 2" "select Network" "wait 2" "select Prusa Connect" "wait 2" "select Load" "expect success" push "wait 2" "select Enabled"
  until_file '"event":"INFO"' connect.log; password=$(grep -o '"api_key":"[^"]*' "$D/connect.log" | head -1 | cut -d'"' -f4)
}

# begin_remotely: the same as begin, from Prusa Connect
begin_remotely() { connect '"START_PRINT", "kwargs": {"path": "/usb/T~1.GCO"}'; state ATTENTION; answer Ignore; heat 215 10; }

# jump <gdb command>...: break something in the task of Marlin
jump() { local a=() c; for c in "$@"; do a+=(-ex "$c"); done; debug -ex "tbreak *'manage_inactivity()'" -ex c "${a[@]}" > "$D/gdb.log"; }

# begin: print the file from the USB stick
begin() {
  local first=215; case $mode in off | single) first=250 ;; esac # for a load with nothing known about the previous filament
  gcode "M32 /usb/$t"; ctl "expect Please complete" "wait 1" push
  # our own files have 215 °C everywhere, a real one from the slicer changes the temperature all the time
  case $t in *.bgcode) setsid python3 "$E/simctl.py" "$D" follow > "$D/nozzle.log" 2>&1 & ;; *) heat $first 10 ;; esac
  if [ $first = 250 ] && grep -q "^G1.* E" "$D/usb/$t"; then
    ctl "expect not loaded" "button PRINT" "expect not detected" "button YES" "expect through the sensor"; by_hand; ctl "thermistor::Set(215)"
  fi
  say "printing"
}

# by_hand: load a filament as with no MMU. Only a sensor at the gears sees them catch it, otherwise the hand has to press the button.
by_hand() { ctl "mmu tip 0 $(($(place gears) + 2))" "expect correct|CONTINUE"; shot by-hand; [ $sensor = 0 ] || ctl push "expect correct"; ctl push; }

# reserve: bytes of the stacks and of the heap nobody has used so far
reserve() {
  local address size heap; read -r address size _ <<< "$(arm-none-eabi-nm -S "$FW/firmware" | grep 10task_stack)"
  heap=$(arm-none-eabi-nm "$FW/firmware" | sed -n 's/ .*current_heap_endvE3val.*//p')
  debug -ex "ptype /o task_stack" -ex "dump binary memory $D/stacks.bin 0x$address 0x$address+0x$size" -ex "tbreak *'manage_inactivity()'" -ex c \
    -ex "printf \"unused heap: %d\\n\", ((unsigned(*)())'heap_end()')() - *(unsigned*)0x$heap" > "$D/gdb.log"; grep "^unused heap" "$D/gdb.log"
  python3 - "$D" <<'PY'
import re, sys
data = open(sys.argv[1] + '/stacks.bin', 'rb').read()
parts = re.findall(r'(\d+) +\| +(\d+) \*/ +.* (\w+)\[\d+\];', open(sys.argv[1] + '/gdb.log').read())
print('unused stack:', ', '.join(f'{name} {len(s) - len(s.lstrip(bytes([0xa5])))} of {size}' for offset, size, name in parts for s in [data[int(offset):int(offset) + int(size)]]))
PY
}

# finish: wait for the end of the print
finish() {
  local i; for i in $(seq 5000); do python3 "$E/simctl.py" "$D" "expect_now FINISHED" 2> /dev/null && break; sleep 3; done
  shot end; say "errors of the MMU: $(grep "progress 12 error 0x8" "$D/mmu.log" | grep -vc 0x800c)"; reserve; python3 "$E/tips.py" "$D"
}

main() {
local scenario=$1 g tips; shift
case $scenario in
memories)
  save() { mkdir -p "$R/memories/$1"; cp "$D"/Prusa_Mini_*.bin "$R/memories/$1/"; say "memories '$1' saved"; }
  boot prepare "" ""; save off
  ctl "twist -4" "wait 1" push "wait 2" "select MMU Unit" "expect watch the extruder"; shot question; ctl push; until_file "R22 A" uart.log
  gcode 'M865 S"PLA" L0' 'M865 S"PLA" L1' 'M865 S"PLA" L2' 'M865 S"PLA" L3' 'M865 S"PLA" L4'; ctl "wait 3"; save on
  ctl "twist 20" "wait 1" "select Hardware" "wait 2" "select MMU" "wait 2" "twist -2" "wait 1" push "twist -165" push "wait 3"; shot settings; save tube ;;
question)
  boot question off ""; ctl "twist -4" "wait 1" push "wait 2" "select MMU Unit" "expect watch the extruder" "button NO"; until_file "R22 A" uart.log
  ctl "wait 4" push "wait 4" push; until_file "W14 A" uart.log 2; ctl "wait 3"; shot no-question
  ctl "select Hardware" "wait 2" "select MMU" "wait 2" "expect Sensor-Gears.*165"; shot settings
  ctl "select Return" "wait 2" "select Return" "wait 2" "select ament Senso" "wait 3"; shot sensor-off; ctl "select MMU Unit" "expect enable MMU"; shot needs-sensor ;;
print)
  boot "print-$(basename "$1" .gcode)-${2:-on}" "${2:-on}" "$1"; begin; finish ;;
runout)
  mode=${1:-on} g=runout; case $mode in off | single) g=plain-mini ;; esac
  boot "runout-$mode${2:+-$2}" $mode "$G/$g.gcode"; begin; until_tip 0 $(($(place nozzle) - 2))
  if [ $g = runout ]; then
    ctl "mmu left 0 40"; say "the spool is empty"; ctl "expect EJECTED"; shot ejected; ctl "mmu tip 0 -20" push "expect push filament" push "expect correct"; shot color; ctl push
  else # nobody watches the spool, only the sensor. 30 mm of filament are left in front of it.
    [ $mode = off ] || gcode "M86 S60" # heaters off after a minute without a move, not after half an hour
    [ -z "$2" ] || ctl "mmu gears 2"
    ctl "wait 20" "mmu left 0 -$(($(place sensor) - 30))"; say "the spool is empty"; until_file "fsensor 0" mmu.log
    ctl "expect unload successful"; shot question
    if [ -n "$2" ]; then ctl "button NO" "expect CONTINUE"; shot manual; ctl "mmu tip 0 20" "mmu gears 0" "button CONTINUE"
    elif [ $mode = off ]; then ctl push "expect remove filament" "mmu tip 0 20"
    else # the rest is behind the gears, there is nothing to remove. They turn for a minute and a half, then the nozzle has to cool down.
      ctl push "expect through the sensor"; shot turning; ctl "expect unload successful" "expect inactivity"; shot cold; ctl push "expect unload successful" push
    fi
    ctl "expect through the sensor"; shot empty; by_hand
  fi
  finish ;;
change)
  boot change on "$G/runout.gcode"; begin; until_tip 0 $(($(place nozzle) - 2)); ctl "twist 3" push "wait 2" "select Filament Change" "expect Change filament" push
  ctl "expect EJECTED"; shot ejected; ctl "mmu tip 0 -20" push "expect push filament" push "expect correct"; shot color; ctl push; finish ;;
load)
  boot load single ""; heat 215 0; ctl "twist -2" "wait 1" push "wait 2" "select Load Fil" "expect for load" "select PLA" "expect through the sensor"; shot turning
  ctl "expect Load Filament"; shot end; tail -1 "$D/trace.csv" | cut -d, -f1,12 ;; # at once: the menu closes itself 30 s later
material)
  { cat "$G/t0-t1-t4.gcode"; printf '; filament used [g] = 1, 1, 0, 0, 1\n; filament_type = PLA;PETG;PLA;PLA;PLA\n'; } > "$R/material.gcode"
  boot "material${1:+-$1}" on "$R/material.gcode"; gcode "M32 /usb/$t"; ctl "expect Please complete" "wait 1" push "expect incompat"; shot warning
  ctl "button ABORT" "expect Preheat"; if [ "$1" = none ]; then setting loaded_filament_type 0 1; else gcode 'M865 S"PETG" L1'; fi
  ctl "wait 2"; gcode "M32 /usb/$t"; ctl "expect Please complete" "wait 1" push "expect Waiting for"; shot printing ;;
cable)
  boot "cable-${1:-on}${2:+-$2}" "${1:-on}" "$G/t0-t1-t4.gcode"; begin; until_file "> T1" uart.log; [ -z "$2" ] || until_file "left the extruder" mmu.log
  ctl "wait 2" "mmu mute 1" "expect NOT RESPONDING"; shot dead
  ctl "button DISABLE" "expect unload successful"; shot question; ctl "mmu tip 1 28" push "expect inserted"; by_hand; finish ;;
miss)
  boot miss on "$G/t0-t1-t4.gcode"; begin; until_file "> T1" uart.log; ctl "mmu gears 1"; until_file "> T1\|> U0" uart.log 2; ctl "mmu gears 0"; finish ;;
hold)
  boot hold on "$G/t0-t1-t4.gcode"; begin; until_file "> T1" uart.log; until_tip 1 $(($(place nozzle) - 2)); ctl "mmu gears 2"
  until_file "0x8004" mmu.log; shot stuck; ctl "mmu gears 0"; finish ;;
stuck)
  boot stuck on "$G/t0-t1-t4.gcode"; begin; until_file "> T1" uart.log; ctl "mmu block 150" "expect LOAD TO EXTR"; shot stuck; ctl "mmu block 0" push; finish ;;
broken)
  boot broken on "$G/t0-t1-t4.gcode"; ctl "mmu sensor 1"; begin; ctl "expect FIL. STUCK"; shot stuck; ctl "mmu sensor -1" push; finish ;;
cutter)
  boot cutter on "$G/t0-t1-t4.gcode"; setting mmu2_cutter 1; begin; until_file "> T1" uart.log; ctl "mmu gears 1"; until_file "> K1" uart.log; ctl "mmu gears 0"; finish ;;
menu)
  boot menu on ""; heat 215 0; ctl "twist -2" "wait 1" push "wait 2" "expect FILAMENT MMU" "select Load To Nozzle" "wait 2"
  ctl "select Filament 1" "expect correct"; shot loaded-1; ctl push "wait 5" "select Filament 3" "expect correct"; shot loaded-3; ctl push "wait 5" # the first one goes back
  ctl "select Return" "wait 2" "select Unload" "wait 5" "expect FILAMENT MMU"; until_file "< U0 F" uart.log 2
  ctl "select Eject" "wait 2" "select MMU 2" "expect EJECTED"; shot ejected; ctl push "wait 5" "select Return" "wait 2"
  ctl "select Cut" "wait 2" "select Filament 4"; until_file "< K3 F" uart.log; ctl "expect Cut Filament 1" "select Return" "wait 2"
  ctl "select Preload To" "wait 2" "twist -3" "wait 1" push "wait 2" "select to PLA" "wait 2" "select None" "wait 2" "select Out the"; until_file "< L1 F" uart.log
  ctl "expect FILAMENT MMU" "select Return" "expect Preheat" "wait 1" "twist -1" "wait 1" push "wait 2" "select Loading Test" "wait 2" "select Filament 2"; until_file "< T1 F" uart.log
  until_file "< U0 F" uart.log 3; ctl "expect Test Filament 1"; shot tested; tail -1 "$D/trace.csv" | cut -d, -f2-6 ;;
home) boot home on "$G/t0-t1-t4.gcode"; ctl "wait 3"; shot home; ctl "twist 1" "wait 1"; shot home-2 ;;
names) NAME="Držák žárovky, šňůra" boot names "${1:-on}" "$G/t0-t1-t4.gcode"; ctl "twist 20" "wait 1" push "wait 3"; shot files; ctl push "wait 5"; shot preview ;;
czech)
  boot czech-menu off ""; speak_czech; shot time; ctl "twist 20" "wait 1" push "wait 2"; ctl "select MMU jednotka" "expect Hl.d. senzor"; shot question; ctl push; until_file "R22 A" uart.log
  ctl "wait 3"; shot menu; ctl "select Hardware" "wait 2" "select MMU" "wait 2"; shot settings; stop
  boot czech on "$G/t0-t1-t4.gcode"; speak_czech; gcode "M32 /usb/t.gcode"; ctl "expect kalibrac" "wait 1" push; heat 215 10; until_file "> T0" uart.log; ctl "wait 2"; shot loading
  python3 "$E/errors.py" "$D" "$D/errors" "$@" ;;
network)
  link() { local path=$1; shift; echo "PrusaLink $path $(curl -s -m 60 --digest -u "maker:$password" -o "$D/link.out" -w "%{http_code} %{size_download} B" "$@" "http://127.0.0.1:$((port + 2000))$path")"; }
  boot network on "$G/t0-t1-t4.gcode"; online; shot connect
  link /api/version -u maker:wrong
  for path in / /api/version /api/v1/info /api/v1/status /api/v1/storage /api/v1/job; do link $path; done
  seq -f "G1 X%.0f E.1 ; something to upload" 9000 > "$D/part.gcode"; link /api/v1/files/usb/part.gcode -T "$D/part.gcode"; link "/usb/PART~1.GCO"; cmp "$D/part.gcode" "$D/link.out" && say "the uploaded file came back the same"
  connect '"START_PRINT", "kwargs": {"path": "/usb/T~1.GCO", "tool_mapping": {"1": [2]}}'; until_file "mapping not supported" connect.log; say "a print with swapped slots refused"
  begin_remotely; until_file "> T0" uart.log; connect '"PAUSE_PRINT"'; state PAUSED; ctl "mmu tip 1 -1000"
  connect '"RESUME_PRINT"'; state PRINTING; state ATTENTION; shot error; ctl "mmu tip 1 20"; answer Retry; state PRINTING; finish; state FINISHED
  link "/api/v1/files/usb/PART~1.GCO" -X DELETE; link "/usb/PART~1.GCO" ;; # busy for a while after the upload
noise)
  boot noise on "$G/t0-t1-t4.gcode"; begin; until_file "> T0" uart.log; ctl "mmu mute 1" "expect NOT RESPONDING" "mmu mute 0"; until_file "> T1" uart.log; say "went on by itself"
  ctl "mmu noise 7" "expect COMMUNICATION ERROR"; shot noise; ctl "mmu noise 0" "wait 3" push; finish ;;
abort)
  boot abort on "$G/t0-t1-t4.gcode"; online; begin_remotely; until_file "fsensor 1" mmu.log; connect '"STOP_PRINT"'; state STOPPED; shot end
  [ "$(tail -1 "$D/trace.csv" | awk -F, '{print ($2 < 60)}')" = 1 ] || die "the filament is not back in the MMU"; say "everything is back in the MMU" ;;
crash)
  restart() { debug -ex "set \$pc = (long)&'sys_reset()'" > "$D/gdb.log"; ctl "wait 20"; }
  boot "crash${1:+-$1}" off ""; [ -z "$1" ] || speak_czech
  jump "set {short}0x1000ff80 = 0xde00" 'set $pc = 0x1000ff80'; ctl "expect at 0x"; shot instruction; restart
  jump 'set {char[24]}0x1000ff80 = "Something is wrong"' 'set {char[24]}0x1000ffa0 = "file.cpp"' 'set $r0 = 0x1000ff80' 'set $r1 = 0x1000ffa0' 'set $r2 = 123' "set \$pc = (long)&'_bsod(char const*, char const*, int, ...)'"
  ctl "expect file.cpp"; shot mistake; restart; ctl "thermistor::Set(330)" "expect MAXTEMP"; shot thermistor ;;
errors) boot errors on "$G/t0-t1-t4.gcode"; begin; until_file "> T0" uart.log; python3 "$E/errors.py" "$D" "$D/errors" "$@" ;;
calibration)
  boot "calibration${1:+-$1}" on ""; [ -z "$1" ] || { heat 215 0; gcode "M701 W0 P1"; ctl "expect Preheating" "wait 1" push "wait 4" push "expect correct" push "wait 5"; }
  setting selftest_result 0xAA; setting selftest_result 0xAA 3 # all the previous tests passed
  ctl "twist -3" "wait 1" push "wait 2" "select brations" "wait 2" "select First L|yer Cal" "wait 4"; shot offer; if [ -n "$1" ]; then ctl "button UNLOAD"; else ctl push; fi
  ctl "expect for load" "wait 2" push "expect COLOR" "wait 2" push; [ -n "$1" ] || heat 215 1
  ctl "expect correct"; shot loaded; ctl push "expect NEXT" push "wait 4" push "wait 5"; heat 170 0; until_file "." trace.csv
  for i in $(seq 40); do python3 "$E/simctl.py" "$D" "expect_now nozzle height" 2> /dev/null && break; sleep 3; done; heat 215 0
  for i in $(seq 200); do python3 "$E/simctl.py" "$D" "expect_now repeat the last" 2> /dev/null && break; sleep 3; done; shot printed; ctl push "wait 5"; shot end ;;
sensor)
  mode=${1:-on}; boot "sensor-$mode" $mode ""; gcode "M1981 T0"; ctl "expect sensor installed" "button YES" "expect Make sure" "button CONTINUE" "expect Is filament in" "button NO"
  ctl "expect Push the|Insert the"; shot insert; ctl "wait 5"
  for i in 1 2 3; do ctl "mmu tip 0 $(($(place sensor) + 2))" "wait 3"; [ "$(tail -1 "$D/trace.csv" | cut -d, -f8)" = 1 ] && break; done # every 5 cm the gears turn back for a while
  ctl "expect inserted"; shot inserted
  ctl "wait 2" push "expect Preheat"; say "calibrated" # that message closes by itself in 3 s, a failure stays on the display
  tail -1 "$D/trace.csv" | cut -d, -f1,2,8,12 ;;
power)
  local name=power${2:+-$2}; boot $name on "$G/t0-t1-t4.gcode"; begin; until_tip 0 "${1:-300}"; stop; tips=$(tail -1 "$D/trace.csv" | cut -d, -f2-6 | tr , ' '); say "power cut, tips $tips"
  rm -rf "$R/memories/$name"; mkdir -p "$R/memories/$name"; cp "$D"/*.bin "$R/memories/$name/"; rm "$R/memories/$name/fw.bin"
  MMU_TIPS=$tips boot $name $name "$G/t0-t1-t4.gcode"; begin; ctl "expect Unload|unload"; shot question; ctl "button ${2:-YES}"; finish ;;
*) sed -n '2,/^$/s/^# \?//p' "$0"; exit 1 ;;
esac
say "$scenario done"; stop
}

main "$@"; exit # the script may be edited while it runs
