#!/bin/bash
# Proves that a MINI without the MMU gets the same firmware as from Prusa: builds the stock configuration from the
# original and from the patched sources with the same compiler and compares them. Allowed to differ: numbers of source
# lines in the error reports, the date of the build and the hash of the commit.
# usage: check_stock_identical.sh [work directory]      environment variables: see build.sh
set -e
here=$(dirname "$(realpath "$0")")
work=$(realpath -m "${1:-$here/stock}")
{ read -r url; read -r tag; read -r _; } < "$here/UPSTREAM"
mkdir -p "$work"

# Both builds use the same directory, the order of the packed files and the paths would differ otherwise
src=$work/src
[ -d "$src" ] || git clone --depth 1 --branch "$tag" "$url" "$src"
elf() { find "$src/build" -name firmware -type f -path '*release_boot*'; }
for variant in original patched; do
  git -C "$src" checkout -q -f "$tag" && git -C "$src" clean -q -fd -e build -e .dependencies -e .venv
  git -C "$src" -c user.name=build -c user.email=build@localhost am -q "$here"/patches/$([ $variant = original ] && echo '0001' || echo '')*.patch
  STOCK=YES "$here/build.sh" "$src"
  cp "$(elf)" "$work/firmware-$variant"
done
python3 "$here/compare_firmware.py" "$work/firmware-original" "$work/firmware-patched"
