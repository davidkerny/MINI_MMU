#!/usr/bin/env python3
"""Checks the schematic and the board of Převaděč spojitosti and makes the files for JLCPCB out of them.

usage: make_fab.py [directory of the KiCad project]     (needs kicad-cli of KiCad 10, not in the PATH: KICAD_CLI=<where it is>)

Both are drawn by hand in KiCad and stay as they are, this works with a copy. Run it after every change.
"""
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

NAME = 'prevadec_spojitosti'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'adapter')
PCB, SCH = (os.path.join(OUT, NAME + end) for end in ('.kicad_pcb', '.kicad_sch'))

# What the pins of the connectors carry, the same as in docs/WIRING.md. "-" goes nowhere, "*" only to a test hole.
# Not ordered although the board has a place for it: the wires of the cable get soldered into J7 instead
LEFT_OUT = {'J23'}

# The worst mistakes hide here: 24 V in a signal wire, or something on pins 5 and 6 of J23, the memory with the settings of the printer
PINS = {
    'J23': 'PE0 PB5 PB6_TX PB7_RX - - +3V3 +3V3 GND GND',
    'J7': 'PE0 PB5 PB6_TX PB7_RX - - +3V3 +3V3 GND GND',
    'J5': 'MMU_RX * MMU_TX * +5V6 MMU_RESET GND * GND +24V GND +24V',
    'J3': '+5V6 MMU_RX MMU_TX GND MMU_RESET',
    'J4': '+24V GND',
    'J2': '24V_IN GND GND',
    'J6': 'GND 24V_IN',
}

# Parts in the library of JLCPCB, 2026-12-24: LCSC number, then name and place of every pad in mm from the middle of the part, y up. Pad 1 of a diode is
# the cathode, as in KiCad. Many parts lie there differently than in KiCad and KiCad does not show it, so the placement file is computed from this.
JLC_PADS = '''
C2128  1 -1.172,0  2 1.172,0
C2296  1 -1.05,0  2 1.05,0
C2297  1 -1.05,0  2 1.05,0
C17408  1 -1,0  2 1,0
C17414  1 -1,0  2 1,0
C17513  1 -1,0  2 1,0
C17713  1 -1,0  2 1,0
C377773  1 -1,0  2 1,0
C17556  1 -1,0  2 1,0
C17557  1 -1,0  2 1,0
C17633  1 -1,0  2 1,0
C17673  1 -1,0  2 1,0
C17709  1 -1,0  2 1,0
C18359  1 -1,0  2 1,0
C28323  1 -1,0  2 1,0
C34499  1 -1.05,0  2 1.05,0
C46653  1 -1,0  2 1,0
C49678  1 -1,0  2 1,0
C53134  1 -1,0  2 1,0
C74192  1 -1.91,-2.68  2 -0.64,-2.68  3 0.64,-2.68  4 1.91,-2.68  5 1.91,2.68  6 0.64,2.68  7 -0.64,2.68  8 -1.91,2.68
C84256  1 -1.1,0  2 1.1,0
C369101  1 -2.54,0  2 2.54,0
C400315  1 -2.5,0  2 2.5,0
C492404  1 -5.08,0  2 -2.54,0  3 0,0  4 2.54,0  5 5.08,0
C563952  1 3.75,-4.7  2 3.75,4.7  3 2.25,-4.7  4 2.25,4.7  5 0.75,-4.7  6 0.75,4.7  7 -0.75,-4.7  8 -0.75,4.7  9 -2.25,-4.7  10 -2.25,4.7  11 -3.75,-4.7  12 -3.75,4.7  13 -6.28,1.1  14 6.28,1.1
C588362  1 -9,0  2 -7,0  3 -5,0  4 -3,0  5 -1,0  6 1,0  7 3,0  8 5,0  9 7,0  10 9,0
C3010533  1 -2.35,3.15  2 -2.35,-3.15  3 2.35,0.1
C6718396  1 -1.25,0  2 1.25,0
C7420339  1 1,-0.95  2 1,0.95  3 -1,0
C7420349  1 1,-0.95  2 1,0.95  3 -1,0
C7420367  1 2.15,0  2 -2.15,0
C19077516  1 -1.7,0  2 1.7,0
'''


def parse(text):
    """KiCad file -> lists in lists"""
    stack = [[]]
    for opened, closed, quoted, word in re.findall(r'(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+)', text):
        if opened:
            stack.append([])
        elif closed:
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(word or re.sub(r'\\(.)', r'\1', quoted))
    return stack[0][0]


def children(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def kicad(*args):
    subprocess.run([os.environ.get('KICAD_CLI', 'kicad-cli'), *args], check=True, stdout=subprocess.DEVNULL)


def workshop(folder):
    """A copy of the project to work with, and two things in it are different.

    Texts in a font of the computer (Helvetica) become shapes. KiCad stores the shapes in the board, but where the font is missing it takes
    a similar one instead, without a word in the picture. And whatever was put aside next to the board does not go to JLCPCB.
    """
    global PCB
    for name in os.listdir(OUT):
        path = os.path.join(OUT, name)
        if os.path.isdir(path):
            if name.endswith('.pretty'):
                shutil.copytree(path, os.path.join(folder, name))
        elif name.startswith(NAME + '.kicad_') or name == 'fp-lib-table':
            shutil.copy(path, folder)
    PCB = os.path.join(folder, NAME + '.kicad_pcb')
    text = open(PCB, encoding='utf-8').read()

    def places(item):
        return [(float(x), float(y)) for x, y in re.findall(r'\((?:xy|at|start|mid|end|center) ([-\d.]+) ([-\d.]+)', item)]

    drawings = re.compile(r'^\t\(gr_\w+.*?^\t\)\n', re.M | re.S)
    edge = [p for m in drawings.finditer(text) if '"Edge.Cuts"' in m[0] for p in places(m[0])]
    left, right, top, bottom = min(x for x, _ in edge), max(x for x, _ in edge), min(y for _, y in edge), max(y for _, y in edge)
    count = {'shapes': 0, 'aside': 0}

    def convert(m):
        item = m[0]
        if '"Edge.Cuts"' not in item and all(x < left or x > right or y < top or y > bottom for x, y in places(item)):
            count['aside'] += 1
            return ''
        if '(face "' not in item:
            return item
        if '(render_cache' not in item:
            sys.exit('a text in a font of the computer without its shapes, open the board in KiCad and save it: ' + item[:80])
        layer = re.search(r'\(layer "[^"]+"', item)[0] + ')'
        shapes = [re.findall(r'\(xy [-\d.]+ [-\d.]+\)', shape) for shape in item[item.index('(render_cache'):].split('(polygon')[1:]]
        count['shapes'] += 1
        return ''.join(f"\t(gr_poly (pts {' '.join(s)}) (stroke (width 0) (type solid)) (fill yes) {layer})\n" for s in shapes if len(s) > 2)

    text = drawings.sub(convert, text)
    with open(PCB, 'w', encoding='utf-8') as f:
        f.write(text)
    print(f"{count['shapes']} texts turned into shapes, {count['aside']} drawings next to the board left out")


def check(folder):
    """The schematic, the design rules of the board, and the board against the schematic"""
    erc, drc = (os.path.join(folder, name) for name in ('erc.json', 'drc.json'))
    kicad('sch', 'erc', '--severity-all', '--format', 'json', '-o', erc, SCH)
    kicad('pcb', 'drc', '--refill-zones', '--save-board', '--schematic-parity', '--severity-all', '--format', 'json', '-o', drc, PCB)
    erc, drc = (json.load(open(name, encoding='utf-8')) for name in (erc, drc))
    found = [v for sheet in erc['sheets'] for v in sheet['violations']] + [v for kind in ('violations', 'unconnected_items', 'schematic_parity') for v in drc[kind]]
    # a library that is not on this computer is no mistake
    found = [v for v in found if not v['type'].startswith(('lib_', 'footprint_link'))]
    looks = [v for v in found if v['type'].startswith(('silk_', 'text_'))]
    print(f'schematic and board: {len(found) - len(looks)} mistakes, {len(looks)} remarks about the silkscreen')
    for v in (v for v in found if v['type'] != 'text_height'):  # letters under 1 mm come out blurred, nothing worse
        print(f"  {v['type']}: {v['description']}:", '; '.join(f"{i['description']} at {i['pos']['x']:.2f}, {i['pos']['y']:.2f}" for i in v['items']))
    if len(found) > len(looks):
        sys.exit(1)


def check_pins(board):
    """The connectors against the table PINS"""
    nets = {}
    for f in children(board, 'footprint'):
        ref = next(p[2] for p in children(f, 'property') if p[1] == 'Reference')
        nets[ref] = {p[1]: children(p, 'net')[0][1] if children(p, 'net') else '-' for p in children(f, 'pad')}
    wrong = []
    for ref, pins in PINS.items():
        for n, want in enumerate(pins.split(), 1):
            net = nets[ref][str(n)]
            net = '-' if net.startswith('unconnected-') else '*' if net.startswith('Net-(') else net.lstrip('/')
            if net != want:
                wrong.append(f'{ref} pin {n}: {net} instead of {want}')
    if wrong:
        sys.exit('\n'.join(wrong))
    print('pins of the connectors: as in docs/WIRING.md')


def number(ref):
    return ref.rstrip('0123456789'), int('0' + ref.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))


def read_parts(board):
    """Every part with an LCSC number: its fields and its pads, y up"""
    parts = {}
    for f in children(board, 'footprint'):
        fields = {p[1]: p[2] for p in children(f, 'property')}
        if 'LCSC' not in fields:
            continue
        x, y, turn = (*map(float, children(f, 'at')[0][1:]), 0)[:3]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        pads = []
        for p in children(f, 'pad'):
            px, py = map(float, children(p, 'at')[0][1:3])
            pads.append((p[1], x + px * c + py * s, -(y - px * s + py * c)))
        fields.update(footprint=f[1].split(':')[1], turn=turn, pads=pads, fitted='dnp' not in children(f, 'attr')[0] and fields['Reference'] not in LEFT_OUT, side='Top' if children(f, 'layer')[0][1] == 'F.Cu' else 'Bottom')
        parts[fields['Reference']] = fields
    return dict(sorted(parts.items(), key=lambda p: number(p[0])))


def gerbers(path):
    """Settings from the JLCPCB guide for KiCad: Protel names, no silkscreen on the pads, covered vias, slots as alternate drill"""
    with tempfile.TemporaryDirectory() as d:
        kicad('pcb', 'export', 'gerbers', '-o', d, '--subtract-soldermask', '-l', 'F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts', PCB)
        kicad('pcb', 'export', 'drill', '-o', d + '/', '--excellon-separate-th', PCB)
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            for name in sorted(os.listdir(d)):
                if name.endswith('.gbrjob'):
                    continue
                text = open(os.path.join(d, name), encoding='utf-8').read()
                text = re.sub(r'(CreationDate,|date )[^*%\n]*', r'\g<1>2026-01-01', text)  # the same board gives the same file
                z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), text, zipfile.ZIP_DEFLATED)


def drawing(path):
    """The schematic as a PDF, the same schematic gives the same file"""
    kicad('sch', 'export', 'pdf', '-o', path, SCH)
    with open(path, 'rb') as f:
        data = f.read()
    with open(path, 'wb') as f:
        f.write(re.sub(rb'(?<=CreationDate \(D:)\d{4}:\d\d:\d\d:\d\d:\d\d:\d\d', b'2026:01:01:00:00:00', data))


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
        make(d, jlc)


def make(folder, jlc):
    workshop(folder)
    check(folder)
    board = parse(open(PCB, encoding='utf-8').read())
    check_pins(board)
    parts = read_parts(board)
    fitted = {ref: p for ref, p in parts.items() if p['fitted']}
    gerbers(os.path.join(jlc, 'gerbers.zip'))
    for name, some in (('all', fitted), ('smd', {ref: p for ref, p in fitted.items() if ref[0] in 'RQDU' or p['footprint'].startswith('C_0805')})):
        bom(os.path.join(jlc, f'bom_{name}.csv'), some)
        positions(os.path.join(jlc, f'cpl_{name}.csv'), some)
        print(f'{name}: {len(some)} parts')
    bom(os.path.join(jlc, 'bom_options.csv'), {ref: p for ref, p in parts.items() if not p['fitted']})
    drawing(os.path.join(OUT, NAME + '.pdf'))


if __name__ == '__main__':
    main()
