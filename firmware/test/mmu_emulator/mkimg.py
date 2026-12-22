#!/usr/bin/env python3
"""Make a flash image for the simulator: genuine bootloader + firmware from a BBF.

The bootloader gets skipped, it would refuse an unsigned firmware and the simulator cannot simulate the broken
appendix. A tiny loader at the end of the flash tells the firmware what the bootloader would tell it.

usage: mkimg.py <bootloader.bin> <firmware.bbf> <out.bin>
"""
import sys

BBF_HEADER = 64
FIRMWARE_OFFSET = 0x20000
FLASH_BASE = 0x08000000
FLASH_SIZE = 1024 * 1024

# Set DataExchange: no update requested, broken appendix, unsigned firmware, valid bootloader; jump to the firmware
#   ldr r0, =0x20000000; ldr r1, =0x01000000; str r1, [r0]
#   ldr r0, =0x08020200; ldr sp, [r0]; ldr pc, [r0, #4]
LOADER = bytes.fromhex('4ff000504ff0807101600248d0f800d0d0f804f000020208')
LOADER_OFFSET = FLASH_SIZE - 64

boot = open(sys.argv[1], 'rb').read()
bbf = open(sys.argv[2], 'rb').read()[BBF_HEADER:]
flash = bytearray(boot.ljust(FIRMWARE_OFFSET, b'\xff') + bbf)[:FLASH_SIZE]
flash[LOADER_OFFSET:LOADER_OFFSET + len(LOADER)] = LOADER
flash[4:8] = (FLASH_BASE + LOADER_OFFSET + 1).to_bytes(4, 'little')
open(sys.argv[3], 'wb').write(flash)
