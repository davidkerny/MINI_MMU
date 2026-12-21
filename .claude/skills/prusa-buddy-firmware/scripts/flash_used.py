#!/usr/bin/env python3
"""Internal-flash usage of Buddy firmware ELFs, the same number the linker prints.

Sums every section loaded into 0x0800_0000..0x0820_0000 from the first load
address to the end of the last one, so it includes the .data initializers and
alignment gaps exactly like the linker's "Memory region  FLASH" line.

Usage: flash_used.py ELF [ELF ...] [--region BYTES]
       --region defaults to 916480 (MINI: 895 KiB after the bootloader).
"""
import argparse
import subprocess


def flash_used(elf):
    out = subprocess.run(['arm-none-eabi-objdump', '-h', elf],
                         capture_output=True, text=True, check=True).stdout
    first = end = None
    for line in out.splitlines():
        p = line.split()
        if len(p) >= 6 and p[0].isdigit():
            size, lma = int(p[2], 16), int(p[4], 16)
            if size and 0x08000000 <= lma < 0x08200000:
                first = lma if first is None else min(first, lma)
                end = max(end or 0, lma + size)
    return first, end


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf', nargs='+')
    ap.add_argument('--region', type=int, default=916480)
    args = ap.parse_args()
    base = None
    for elf in args.elf:
        first, end = flash_used(elf)
        used = end - first
        delta = '' if base is None else f'  delta {used - base:+d} B'
        base = used if base is None else base
        print(f'{elf}: {used} B / {args.region} B = {100 * used / args.region:.2f} %'
              f'  free {args.region - used} B  (0x{first:x}..0x{end:x}){delta}')


if __name__ == '__main__':
    main()
