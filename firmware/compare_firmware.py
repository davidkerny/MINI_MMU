#!/usr/bin/env python3
"""Compares two builds of the firmware, tells real changes from shifted source line numbers.

usage: compare_firmware.py <original firmware ELF> <new firmware ELF>
Error reports contain the number of the source line, so any added line shows up in the binary as a different constant.
Exit code 0: identical, or only line numbers, the date and the identification of the sources differ.
"""
import re
import subprocess
import sys

TOOL = 'arm-none-eabi-'
# Different in every build: the date and two items of BuildIdentification (version.hpp), hash of the commit and the flag "built from changed sources"
VOLATILE = re.compile(rb'Compiled: \w{3} [ \d]\d \d{4}|#BUILDID#\0[0-9a-f]{40}(\0.{51})[\0\1]', re.S)


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, errors='replace').stdout


def sections(elf):
    result = {}
    for line in run(TOOL + 'objdump', '-h', elf).replace('\n                  ', ' ').splitlines():
        m = re.match(r'\s*\d+\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)', line)
        if m and int(m[2], 16) and 'ALLOC' in line:
            offset = int(m[5], 16) if 'CONTENTS' in line else None
            result[m[1]] = (int(m[2], 16), int(m[3], 16), offset)
    return result


def mask(match):
    return b'?' * 50 + match[1] + b'?' if match[1] else b'?' * len(match[0])


def main():
    old, new = sys.argv[1:3]
    old_sections, new_sections = sections(old), sections(new)
    if {k: v[:2] for k, v in old_sections.items()} != {k: v[:2] for k, v in new_sections.items()}:
        for k in sorted(set(old_sections) | set(new_sections)):
            if old_sections.get(k, (0, 0))[:2] != new_sections.get(k, (0, 0))[:2]:
                print(f'section {k}: {old_sections.get(k)} -> {new_sections.get(k)}')
        sys.exit('DIFFERENT: the layout has changed')

    a, b = open(old, 'rb').read(), open(new, 'rb').read()
    lines = other = 0
    for name, (size, address, old_offset) in old_sections.items():
        if old_offset is None:
            continue
        x, y = (VOLATILE.sub(mask, d[o:o + size]) for d, o in ((a, old_offset), (b, new_sections[name][2])))
        # .text contains also constants, instructions are 2 or 4 bytes long
        i = 0
        while i < size:
            if x[i] == y[i]:
                i += 1
                continue
            h = i & ~1
            values = [constant(d, h) for d in (x, y)]
            if None in values:
                h -= 2
                values = [constant(d, h) for d in (x, y)]
            if None not in values and values[0][0] == values[1][0] and abs(values[0][1] - values[1][1]) < 1000:
                lines += 1
            else:
                other += 1
                print(f'{name} {address + i:#x}: {x[max(i - 16, 0):i + 16]!r}\n{"":>12} -> {y[max(i - 16, 0):i + 16]!r}')
                i += 15
            i = max(i + 1, h + 4 if None not in values and values[0][2] == 4 else i + 1)
    print(f'{lines} shifted source line numbers, {other} other differences')
    sys.exit(1 if other else 0)


def constant(data, i):
    """@returns (register, value, length) of mov rX, #value or None"""
    h, = [int.from_bytes(data[i:i + 2], 'little')]
    if h >> 11 == 0b00100:  # movs rd, #imm8
        return (h >> 8) & 7, h & 0xff, 2
    w = int.from_bytes(data[i + 2:i + 4], 'little')
    if h & 0xfbf0 == 0xf240 and not w & 0x8000:  # movw rd, #imm16
        return (w >> 8) & 15, (h & 15) << 12 | (h >> 10 & 1) << 11 | (w >> 12 & 7) << 8 | w & 0xff, 4
    if h & 0xfbff == 0xf04f and not w & 0x8000:  # mov.w rd, #modified immediate
        imm = (h >> 10 & 1) << 11 | (w >> 12 & 7) << 8 | w & 0xff
        if imm >> 10:
            value, rot = 0x80 | imm & 0x7f, imm >> 7
            return (w >> 8) & 15, (value >> rot | value << (32 - rot)) & 0xffffffff, 4
    return None


if __name__ == '__main__':
    main()
