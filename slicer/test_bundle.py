#!/usr/bin/env python3
"""Slices a small part made of three materials with the bundle and checks the G-code.

usage: test_bundle.py <bundle.ini> <output.gcode>     (needs prusa-slicer in PATH)
"""
import os
import re
import subprocess
import sys
import tempfile
import zipfile

BED = 180
SLOTS = (1, 2, 5)
HEIGHT = 2


def box(x0, x1):
    """@returns vertices and triangles of a box"""
    v = [(x, y, z) for z in (0, HEIGHT) for y in (0, 20) for x in (x0, x1)]
    t = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
         (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return v, t


def write_project(path, tower_x, tower_y):
    """A project with three boxes side by side, each printed by another slot. PrusaSlicer 2.9 has the place of the tower only here."""
    vertices = triangles = volumes = ''
    for i, slot in enumerate(SLOTS):
        v, t = box(i * 15, i * 15 + 15)
        vertices += ''.join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in v)
        triangles += ''.join('<triangle v1="{}" v2="{}" v3="{}"/>'.format(*(c + i * len(v) for c in corners)) for corners in t)
        volumes += f'<volume firstid="{i * len(t)}" lastid="{(i + 1) * len(t) - 1}"><metadata type="volume" key="extruder" value="{slot}"/></volume>'
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', '<?xml version="1.0"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                   'xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06"><metadata name="slic3rpe:Version3mf">1</metadata>'
                   '<metadata name="Application">PrusaSlicer-2.9.0</metadata><resources><object id="1" type="model"><mesh>'
                   f'<vertices>{vertices}</vertices><triangles>{triangles}</triangles></mesh></object></resources>'
                   '<build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 37.5 50 0" printable="1"/></build></model>')
        z.writestr('Metadata/Slic3r_PE_model.config', f'<?xml version="1.0"?><config><object id="1" instances_count="1">{volumes}</object></config>')
        z.writestr('Metadata/Prusa_Slicer_wipe_tower_information.xml',
                   f'<?xml version="1.0"?><wipe_tower_information bed_idx="0" position_x="{tower_x}" position_y="{tower_y}" rotation_deg="0"/>')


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
        project, config = os.path.join(d, 'project.3mf'), os.path.join(d, 'config.ini')
        flat = flat_config(bundle, os.environ.get('FILAMENT', 'Generic PLA @MINI MMU3'))
        write_project(project, *(re.search(f'^wipe_tower_{axis} = (.*)', flat, re.M)[1] for axis in 'xy'))
        open(config, 'w').write(flat)
        r = subprocess.run(['prusa-slicer', '--load', config, '--dont-arrange', '--export-gcode', '--output', output, project],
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
