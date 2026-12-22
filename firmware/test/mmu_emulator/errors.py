#!/usr/bin/env python3
"""Show every error the MMU can report on the display of the simulated printer.

usage: errors.py <run dir of simrun.sh> <output dir> [error code...]
The printer has to be waiting for the MMU, best in the middle of the first load of a print. Fails when an error has no button to press.
"""
import os
import sys
import time

from PIL import Image

from simctl import Sim

MOTORS = {'pulley': 0x40, 'selector': 0x80, 'idler': 0x100}
CODES = [0x8001, 0x8002, 0x8003, 0x8004, 0x804b, 0x8009, 0x800a, 0x802a, 0x8087, 0x808b, 0x8107, 0x810b]  # mechanical
CODES += [error | motor for error in (0xa000, 0xc000, 0x8200, 0x8400, 0x8800, 0x9000, 0xc200) for motor in MOTORS.values()]  # drivers of the motors
CODES += [0x800d, 0x802d, 0x802e, 0x8005, 0x8006, 0x8008, 0x800c, 0x802b, 0x802c, 0x802f, 0x8055]  # the rest, the last one does not exist


def button_width(img):
    """@returns width of the selected button, 0 if there is none"""
    return max(sum(abs(r - 248) < 16 and abs(g - 101) < 16 and b < 48 for r, g, b in (img.getpixel((x, y)) for x in range(240))) for y in range(224, 276, 4))


def show(sim, code, path):
    for _ in range(5):  # the printer solves some of the errors by itself several times
        sim.mmu('answer P6')
        time.sleep(0.8)
        sim.mmu(f'answer E{code:x}')
        time.sleep(1.2)
        for _ in range(4):
            sim.shot(path)
            img = Image.open(path).convert('RGB')
            if button_width(img):
                return img
    return img


def main():
    sim, out = Sim(sys.argv[1]), sys.argv[2]
    codes = [int(c, 16) for c in sys.argv[3:]] or CODES
    os.makedirs(out, exist_ok=True)
    pictures, failed = [], 0
    for code in codes:
        img = show(sim, code, os.path.join(out, f'{code:x}.png'))
        ok = button_width(img) > 0
        failed += not ok
        print(f'{code:x} {"ok" if ok else "NO BUTTON"}: {sim.ocr(img.crop((0, 28, 240, 58))).strip()}', flush=True)
        pictures.append(img.crop((0, 24, 240, 290)))
    sim.mmu('answer -')
    columns = 6
    sheet = Image.new('RGB', (columns * 246, (len(pictures) + columns - 1) // columns * 272), (90, 0, 90))
    for i, img in enumerate(pictures):
        sheet.paste(img, (i % columns * 246, i // columns * 272))
    sheet.save(os.path.join(out, 'all.png'))
    print(f'{len(codes)} errors, {failed} without a button')
    return failed > 0


if __name__ == '__main__':
    sys.exit(main())
