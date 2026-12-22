#!/bin/bash
# Run the simulated MINI (MINI404) together with the MMU emulator.
# usage: simrun.sh <run dir> <kernel> <seconds> [extra emulator args]
# <run dir>/usb is the USB stick, <run dir>/ctl the control pipe, see simctl.py
here=$(dirname "$(realpath "$0")")
d=$(realpath "$1"); k=$2; t=$3; shift 3
cd "$d" || exit 1
mkdir -p usb
rm -f script.sock uart.sock cdc.sock ctl
timeout "$t" "${SIM:?path to qemu-system-buddy}" -machine prusa-mini -kernel "$k" \
  -global STM32F4xx-usb.disable_sof_interrupt=true -global p404-scriptcon.no_echo=true \
  -display none -monitor none -serial null \
  -chardev socket,id=p404-scriptcon,path=script.sock,server=on,wait=off \
  -chardev socket,id=stm32uart0,path=uart.sock,server=on,wait=off \
  -chardev socket,id=stm32usbfscdc,path=cdc.sock,server=on,wait=off \
  -drive id=usbstick,format=raw,file=fat:rw:usb -device usb-storage,drive=usbstick $SIM_ARGS \
  > qemu.log 2>&1 < /dev/null &
exec "${MMU_EMULATOR:?path to the MMU emulator}" --script script.sock --uart uart.sock --control ctl \
  --eeprom mmu_eeprom.bin --trace trace.csv "$@" > mmu.log 2>&1 < /dev/null
