#!/usr/bin/env python3
"""Slices a small part made of three materials with the bundle and checks the G-code.

usage: test_bundle.py <bundle.ini> <output.gcode>     (needs prusa-slicer in PATH)
"""
import os
import re
import subprocess
import sys
import tempfile

BED = 180
SLOTS = (1, 2, 5)
HEIGHT = 2


def box(x0, x1, slot):
    """@returns vertices and an AMF volume of a box printed by the given slot"""
    v = [(x, y, z) for z in (0, HEIGHT) for y in (0, 20) for x in (x0, x1)]
    t = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
         (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return v, t, slot


def amf():
    vertices = volumes = ''
    base = 0
    for i, slot in enumerate(SLOTS):
        v, t, slot = box(i * 15, i * 15 + 15, slot)
        vertices += ''.join(f'<vertex><coordinates><x>{x}</x><y>{y}</y><z>{z}</z></coordinates></vertex>' for x, y, z in v)
        volumes += f'<volume><metadata type="slic3r.extruder">{slot}</metadata>' + ''.join(
            f'<triangle><v1>{a + base}</v1><v2>{b + base}</v2><v3>{c + base}</v3></triangle>' for a, b, c in t) + '</volume>'
        base += len(v)
    return (f'<?xml version="1.0"?><amf unit="millimeter"><object id="0"><mesh><vertices>{vertices}</vertices>'
            f'{volumes}</mesh></object></amf>')


def flat_config(path, filament):
    """The command line slicer cannot pick presets from a bundle, put them together"""
    sections, current = {}, None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('['):
            current = sections.setdefault(line[1:-1], {})
        elif ' = ' in line and current is not None:
            key, value = line.split(' = ', 1)
            current[key] = value
    result = next(v for k, v in sections.items() if k.startswith('printer:'))
    result |= next(v for k, v in sections.items() if k.startswith('print:'))
    strings = ('filament_type', 'filament_ramming_parameters', 'start_filament_gcode', 'end_filament_gcode',
               'filament_colour', 'filament_notes', 'filament_vendor', 'filament_settings_id')
    for key, value in sections[f'filament:{filament}'].items():
        if key.startswith('compatible') or key == 'inherits':
            continue
        result[key] = (';' if key in strings else ',').join([value] * 5)
    result['binary_gcode'] = '0'
    return ''.join(f'{k} = {v}\n' for k, v in result.items() if not k.startswith('compatible'))


def main():
    bundle, output = sys.argv[1:3]
    with tempfile.TemporaryDirectory() as d:
        model, config = os.path.join(d, 'model.amf'), os.path.join(d, 'config.ini')
        open(model, 'w').write(amf())
        open(config, 'w').write(flat_config(bundle, os.environ.get('FILAMENT', 'Generic PLA @MINI MMU3')))
        r = subprocess.run(['prusa-slicer', '--load', config, '--center', '60,60', '--export-gcode', '--output', output, model],
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(f'slicer failed: {r.stdout}{r.stderr}')
        print(*[l for l in (r.stdout + r.stderr).splitlines() if 'rror' in l or 'arning' in l], sep='\n')

    lines = open(output).read().splitlines()
    tools = [int(l[1:].split()[0]) for l in lines if re.match(r'T\d', l)]
    xs = [float(m) for l in lines if l.startswith('G1') for m in re.findall(r' X(-?[\d.]+)', l)]
    ys = [float(m) for l in lines if l.startswith('G1') for m in re.findall(r' Y(-?[\d.]+)', l)]
    assert set(tools) == {s - 1 for s in SLOTS}, tools
    assert 0 <= min(xs) and max(xs) <= BED, (min(xs), max(xs))
    assert -4 <= min(ys) and max(ys) <= BED, (min(ys), max(ys))
    for needed in ('M862.3 P "MINIMMU3"', 'M862.6 P"MMU3"', 'M862.6 P"Input shaper"', 'M702 '):
        assert any(l.startswith(needed) for l in lines), needed
    print(f'OK: {len(tools)} toolchanges, first {tools[:6]}, X {min(xs)}..{max(xs)}, Y {min(ys)}..{max(ys)}')


if __name__ == '__main__':
    main()
