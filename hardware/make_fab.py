#!/usr/bin/env python3
"""Checks the board of Převaděč spojitosti and makes the files for JLCPCB out of it.

usage: make_fab.py [directory of the KiCad project]     (needs kicad-cli of KiCad 10, not in the PATH: KICAD_CLI=<where it is>)

The board is drawn by hand in KiCad. Run this after every change of it, with KiCad closed: it also fills the copper areas again and saves the board.
"""
import csv
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import zipfile

from kisch import children, parse

NAME = 'prevadec_spojitosti'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'adapter')
PCB = os.path.join(OUT, NAME + '.kicad_pcb')

# Parts in the library of JLCPCB, 2026-12-24: LCSC number, then name and place of every pad in mm from the middle of the part, y up. Pad 1 of a diode is
# the cathode, as in KiCad. Many parts lie there differently than in KiCad and KiCad does not show it, so the placement file is computed from this.
JLC_PADS = '''
C8885  1 -11.25,0  2 -8.75,0  3 -6.25,0  4 -3.75,0  5 -1.25,0  6 1.25,0  7 3.75,0  8 6.25,0  9 8.75,0  10 11.25,0
C17414  1 -1,0  2 1,0
C17513  1 -1,0  2 1,0
C17633  1 -1,0  2 1,0
C17673  1 -1,0  2 1,0
C18359  1 -1,0  2 1,0
C2297  1 -1.05,0  2 1.05,0
C28323  1 -1,0  2 1,0
C74192  1 -1.91,-2.68  2 -0.64,-2.68  3 0.64,-2.68  4 1.91,-2.68  5 1.91,2.68  6 0.64,2.68  7 -0.64,2.68  8 -1.91,2.68
C84256  1 -1.1,0  2 1.1,0
C369101  1 -2.54,0  2 2.54,0
C400315  1 -2.5,0  2 2.5,0
C492404  1 -5.08,0  2 -2.54,0  3 0,0  4 2.54,0  5 5.08,0
C563952  1 3.75,-4.7  2 3.75,4.7  3 2.25,-4.7  4 2.25,4.7  5 0.75,-4.7  6 0.75,4.7  7 -0.75,-4.7  8 -0.75,4.7  9 -2.25,-4.7  10 -2.25,4.7  11 -3.75,-4.7  12 -3.75,4.7  13 -6.28,1.1  14 6.28,1.1
C3010533  1 -2.35,3.15  2 -2.35,-3.15  3 2.35,0.1
C6718396  1 -1.25,0  2 1.25,0
C7420339  1 1,-0.95  2 1,0.95  3 -1,0
C7420349  1 1,-0.95  2 1,0.95  3 -1,0
C7420367  1 2.15,0  2 -2.15,0
C19077516  1 -1.7,0  2 1.7,0
'''


def kicad(*args):
    subprocess.run([os.environ.get('KICAD_CLI', 'kicad-cli'), 'pcb', *args, PCB], check=True, stdout=subprocess.DEVNULL)


def check(folder):
    """The design rules, and the board against the schematic"""
    report = os.path.join(folder, 'drc.json')
    kicad('drc', '--refill-zones', '--save-board', '--schematic-parity', '--severity-all', '--format', 'json', '-o', report)
    found = json.load(open(report, encoding='utf-8'))
    found = [v for kind in ('violations', 'unconnected_items', 'schematic_parity') for v in found[kind]
             if not v['type'].startswith('lib_footprint')]  # a library that is not on this computer is no mistake of the board
    print(f'DRC: {len(found)} mistakes')
    for v in found:
        print(f"{v['type']}: {v['description']}:", '; '.join(f"{i['description']} at {i['pos']['x']:.2f}, {i['pos']['y']:.2f}" for i in v['items']))
    if found:
        sys.exit(1)


def number(ref):
    return ref.rstrip('0123456789'), int('0' + ref.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))


def read_parts():
    """Every part with an LCSC number: its fields and its pads, y up"""
    parts = {}
    for f in children(parse(open(PCB, encoding='utf-8').read()), 'footprint'):
        fields = {str(p[1]): str(p[2]) for p in children(f, 'property')}
        if 'LCSC' not in fields:
            continue
        x, y, turn = (*map(float, children(f, 'at')[0][1:]), 0)[:3]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        pads = []
        for p in children(f, 'pad'):
            px, py = map(float, children(p, 'at')[0][1:3])
            pads.append((str(p[1]), x + px * c + py * s, -(y - px * s + py * c)))
        fields.update(footprint=f[1].split(':')[1], turn=turn, pads=pads, fitted='dnp' not in children(f, 'attr')[0], side='Top' if children(f, 'layer')[0][1] == 'F.Cu' else 'Bottom')
        parts[fields['Reference']] = fields
    return dict(sorted(parts.items(), key=lambda p: number(p[0])))


def gerbers(path):
    """Settings from the JLCPCB guide for KiCad: Protel names, no silkscreen on the pads, covered vias, slots as alternate drill"""
    with tempfile.TemporaryDirectory() as d:
        kicad('export', 'gerbers', '-o', d, '--subtract-soldermask', '-l', 'F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts')
        kicad('export', 'drill', '-o', d + '/', '--excellon-separate-th')
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            for name in sorted(os.listdir(d)):
                if name.endswith('.gbrjob'):
                    continue
                text = open(os.path.join(d, name), encoding='utf-8').read()
                text = re.sub(r'(CreationDate,|date )[^*%\n]*', r'\g<1>2026-01-01', text)  # the same board gives the same file
                z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), text, zipfile.ZIP_DEFLATED)


def bom(path, parts):
    """Parts list the way JLCPCB wants it: one line for one part number"""
    groups = {}
    for ref, p in parts.items():
        groups.setdefault((p['footprint'], p['LCSC'], p['MPN']), []).append(ref)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN'])
        for (footprint, lcsc, mpn), refs in groups.items():
            values = {parts[ref]['Value'] for ref in refs}
            w.writerow([values.pop() if len(values) == 1 else mpn, ','.join(refs), footprint, lcsc, mpn])


def lay(part, ours, angle):
    """Turns a part by the angle and moves it over the pads of the same names. Gives the worst distance of two pads, the angle and the middle"""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    turned = [(name, x * c - y * s, x * s + y * c) for name, x, y in part]
    names = {p[0] for p in ours}
    pairs = [(a, b) for a in turned for b in ours if a[0] == b[0]]
    x, y = (sum(b[i] - a[i] for a, b in pairs) / len(pairs) for i in (1, 2))
    worst = max(min(math.hypot(a[1] + x - b[1], a[2] + y - b[2]) for b in ours if b[0] == a[0] or a[0] not in names) for a in turned)
    return worst, angle, x, y


def positions(path, parts):
    """The middle and the angle of every part the way JLCPCB wants them"""
    library = {}
    for line in JLC_PADS.strip().splitlines():
        lcsc, *pads = line.split()
        library[lcsc] = [(name, *map(float, place.split(','))) for name, place in zip(pads[::2], pads[1::2])]
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
        for ref, p in parts.items():
            if p['LCSC'] not in library or p['side'] != 'Top':
                sys.exit(f"{ref}: {p['LCSC']} needs its line in JLC_PADS, and only the top side is mounted")
            worst, angle, x, y = min(lay(library[p['LCSC']], p['pads'], (p['turn'] + quarter) % 360) for quarter in (0, 90, 180, 270))
            if worst > 0.4:
                sys.exit(f"{ref}: the pads of {p['LCSC']} are {worst:.2f} mm from ours")
            w.writerow([ref, f'{x:.3f}', f'{y:.3f}', f'{angle:g}', 'Top'])


def main():
    jlc = os.path.join(OUT, 'jlc')
    os.makedirs(jlc, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        check(d)
    parts = read_parts()
    fitted = {ref: p for ref, p in parts.items() if p['fitted']}
    gerbers(os.path.join(jlc, 'gerbers.zip'))
    for name, some in (('all', fitted), ('smd', {ref: p for ref, p in fitted.items() if ref[0] in 'RQDU' or ref == 'C3'})):
        bom(os.path.join(jlc, f'bom_{name}.csv'), some)
        positions(os.path.join(jlc, f'cpl_{name}.csv'), some)
        print(f'{name}: {len(some)} parts')
    bom(os.path.join(jlc, 'bom_options.csv'), {ref: p for ref, p in parts.items() if not p['fitted']})


if __name__ == '__main__':
    main()
