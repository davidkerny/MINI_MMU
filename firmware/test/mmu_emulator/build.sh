#!/bin/bash
# Build the genuine MMU3 firmware as a Linux program.
# usage: build.sh <path to Prusa-Firmware-MMU v3.0.4> <output binary>
set -e
mmu=$1
out=$2
here=$(dirname "$(realpath "$0")")
src=$mmu/src
version=(-DPROJECT_VERSION_MAJOR=3 -DPROJECT_VERSION_MINOR=0 -DPROJECT_VERSION_REV=4 -DPROJECT_BUILD_NUMBER=1081
  '-DFW_VERSION_STR="3.0.4"' '-DFW_VERSION_FULL_STR="3.0.4+1081"' '-DFW_VERSION_SUFFIX_STR=""' '-DFW_VERSION_SUFFIX_SHORT_STR=""')
g++ -std=c++17 -O1 -g -Wno-packed-bitfield-compat -DUNITTEST -DUNITTEST_MOTION -DF_CPU=16000000 \
  -I"$src" -I"$src/modules" -I"$src/hal" -I"$src/logic" -I"$mmu/lib" "${version[@]}" \
  "$here/mmu_emulator.cpp" "$src/application.cpp" "$src/registers.cpp" \
  $(ls "$src"/logic/*.cpp | grep -v hw_sanity) \
  $(ls "$src"/modules/*.cpp | grep -v "timebase\|usb_cdc\|serial\|voltage") \
  "$src/modules/voltage.cpp" -o "$out"
