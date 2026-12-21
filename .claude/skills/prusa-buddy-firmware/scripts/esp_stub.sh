#!/bin/bash
# Temporary stand-in for the ESP8266 RTOS SDK, so a Buddy firmware ELF can be
# linked and its INTERNAL flash measured when the real SDK cannot be downloaded.
#
#   esp_stub.sh create <buddy-repo>   # before the measurement build
#   esp_stub.sh remove <buddy-repo>   # right after it - always
#
# The stub writes zero-filled ESP images. They end up in the external-flash
# resources of that build: NEVER flash a firmware built with the stub, and
# never leave the stub in .dependencies (bootstrap would then skip the real SDK).
set -euo pipefail
action=${1:?create|remove}
repo=$(cd "${2:?path to Prusa-Firmware-Buddy}" && pwd)
sdk=$(cd "$repo" && python3 utils/bootstrap.py --print-dependency-directory esp8266-rtos-sdk 2>/dev/null | tail -1)
[ -n "$sdk" ] || sdk="$repo/.dependencies/esp8266-rtos-sdk-$(grep -A1 "'esp8266-rtos-sdk'" "$repo/utils/bootstrap.py" | sed -n "s/.*'version': '\([^']*\)'.*/\1/p")"

case "$action" in
create)
    if [ -e "$sdk" ] && [ ! -f "$sdk/stubbin/idf.py" ]; then
        echo "Real SDK present at $sdk - no stub needed." >&2
        exit 1
    fi
    mkdir -p "$sdk/stubbin"
    : > "$sdk/missing-components.txt"
    cat > "$sdk/export.sh" <<EOF
# TEMPORARY STUB for flash-size measurement only. Remove: esp_stub.sh remove <repo>
export PATH="$sdk/stubbin:\$PATH"
EOF
    cat > "$sdk/stubbin/idf.py" <<'EOF'
#!/bin/bash
# TEMPORARY STUB: placeholder ESP images so the main firmware ELF links.
set -e
out=""
while [ $# -gt 0 ]; do
  if [ "$1" = "-B" ]; then out="$2"; shift; fi
  shift
done
mkdir -p "$out/bootloader" "$out/partition_table"
head -c 4096 /dev/zero > "$out/uart_wifi.bin"
head -c 4096 /dev/zero > "$out/bootloader/bootloader.bin"
head -c 3072 /dev/zero > "$out/partition_table/partition-table.bin"
EOF
    chmod +x "$sdk/stubbin/idf.py"
    echo "Stub created at $sdk"
    ;;
remove)
    if [ -f "$sdk/stubbin/idf.py" ] && grep -q 'TEMPORARY STUB' "$sdk/stubbin/idf.py"; then
        rm -rf "$sdk"
        echo "Stub removed from $sdk"
    else
        echo "No stub at $sdk (nothing removed)." >&2
    fi
    ;;
*)
    echo "usage: $0 create|remove <buddy-repo>" >&2
    exit 2
    ;;
esac
