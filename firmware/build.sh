#!/bin/bash
# Builds the firmware of the MINI with the MMU3 support.
#
# usage: build.sh [source directory]        default: ./src, cloned and patched when it does not exist
#   RELEASE=<n>           another version than the one in the file VERSION, 9.2.0+17496.MMU3.<n>
#   STOCK=YES             the same sources without the MMU, for check_stock_identical.sh
#   TOOLCHAIN_FILE=...    another compiler than the official one (cmake/AnyGccArmNoneEabi.cmake = the one in PATH)
#   ESP_NIC_PREBUILT_DIR  directory with the images for the Wi-Fi module, when dl.espressif.com is not reachable
#                         (tools/bbf_tool.py takes them out of the official .bbf)
#   BUILD_ARGS=...        more arguments for utils/build.py
# The result is <source directory>/build/products/*.bbf
set -e
here=$(dirname "$(realpath "$0")")
src=$(realpath -m "${1:-$here/src}")
{ read -r url; read -r tag; read -r build_number; } < "$here/UPSTREAM"
read -r version < "$here/VERSION"

if [ ! -d "$src" ]; then
  git clone --depth 1 --branch "$tag" "$url" "$src"
  git -C "$src" -c user.name=build -c user.email=build@localhost am -q "$here"/patches/*.patch
fi

# The development items are on by default, official releases do not have them. They cost 31 KB and the MMU would not fit
args=(-D "BUILD_NUMBER:STRING=$build_number" -D DEVELOPMENT_ITEMS_ENABLED:BOOL=NO)
if [ "${STOCK:-NO}" = YES ]; then
  suffix=+$build_number
else
  suffix=+$build_number.MMU3.${RELEASE:-$version}
  args+=(-D HAS_MMU2:BOOL=YES -D TILE_ICONS:BOOL=YES)  # dark grey / orange tiles, pixels only (patch 0033)
fi
[ -n "$ESP_NIC_PREBUILT_DIR" ] && args+=(-D "ESP_NIC_PREBUILT_DIR:PATH=$ESP_NIC_PREBUILT_DIR")
[ -n "$TOOLCHAIN_FILE" ] && args+=(--toolchain "$TOOLCHAIN_FILE")

cd "$src"
python3 utils/build.py --preset mini-en-cs --build-type release --bootloader yes \
  --version-suffix "$suffix" --version-suffix-short "$suffix" "${args[@]}" $BUILD_ARGS
ls -l build/products/*.bbf
