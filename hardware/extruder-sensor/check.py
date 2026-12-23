#!/usr/bin/env python3
"""Puts the flag and the bracket on the original MINI extruder and looks for collisions and for the light.

    git clone --depth 1 https://github.com/prusa3d/Original-Prusa-MINI
    pip install trimesh manifold3d scipy networkx shapely    (and OpenSCAD)
    ./check.py Original-Prusa-MINI/STL
"""
import math, pathlib, subprocess, sys, tempfile
import numpy as np, trimesh

HERE = pathlib.Path(__file__).parent
STL = pathlib.Path(sys.argv[1])


def move(rot, shift):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = rot, shift
    return m


def turn(point, axis, angle):
    return trimesh.transformations.rotation_matrix(angle, axis, point)


def original(name, *matrices):
    m = trimesh.load(STL / f'MINI-extruder-{name}.stl')
    for matrix in matrices:
        m.apply_transform(matrix)
    return m


def ours(name):
    with tempfile.TemporaryDirectory() as d:
        out = pathlib.Path(d) / 'p.stl'
        subprocess.run(['openscad', '-q', '-o', out, '-D', f'part="{name}"', HERE / 'extruder-sensor.scad'], check=True, stderr=subprocess.DEVNULL)
        return trimesh.load(out)


def rod(d, a, b):
    return trimesh.creation.cylinder(d / 2, segment=[a, b], sections=48)


def box(lo, hi):
    return trimesh.creation.box(bounds=[lo, hi])


# --- the original extruder in the axes of extruder-sensor.scad
rear = original('rear', move([[1, 0, 0], [0, 0, -1], [0, 1, 0]], [-125, 0, -103.07]))
front = original('front', move([[1, 0, 0], [0, 0, 1], [0, -1, 0]], [-518.3, -31, 38.07]))
idler = original('idler', move([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], [26.5, 114.5, -111.75]))
PIVOT, GEAR = np.array([20.0, 17.0]), np.array([-2.0, 16.4])
motor = box([-21.15, -71, -21.15], [21.15, -31, 21.15])
motor.apply_transform(move(trimesh.transformations.rotation_matrix(math.pi / 4, [0, 1, 0])[:3, :3], [-2, 0, 0]))
tube = rod(4, [-6.7, -10.75, 5.34], [-46, -10.75, -33.96])


def idler_angle(gap):
    """The gears open by gap: angle of the idler. The bearing sits 12.96 left of and 9.59 under the pivot."""
    r, d = math.hypot(12.96, 9.59), np.linalg.norm(PIVOT - GEAR)
    to_gear = math.atan2(*(GEAR - PIVOT)[::-1]) % (2 * math.pi)
    return to_gear + math.acos((d * d + r * r - (12.5 + gap) ** 2) / (2 * d * r)) - math.atan2(-9.59, -12.96) % (2 * math.pi)


def nut(gap):
    a = idler_angle(gap)
    c, s = math.cos(a), math.sin(a)
    return PIVOT + np.array([-3.4 * c + 43 * s, -3.4 * s - 43 * c])


# --- our parts
flag, carrier, fixed = ours('flag'), ours('carrier'), ours('fixed')
GX, GZ, PCB, HINGE = -33.0, -27.9, -22.8, np.array([-34.3, -35.3])
REACH = PCB + 3.8 - HINGE[1]
gate_lower = box([GX - 2, PCB, GZ - 2.5], [GX + 2, PCB + 5.2, GZ - 0.95])
gate_upper = box([GX - 2, PCB, GZ + 0.95], [GX + 2, PCB + 5.2, GZ + 2.5])
gate_bottom = box([GX - 2, PCB, GZ - 2.5], [GX + 2, PCB + 2.4, GZ + 2.5])
board = trimesh.util.concatenate([box([GX - 4, PCB - 1.6, GZ - 7], [GX + 4, PCB, GZ + 13.5]),
                                  box([GX - 1.5, PCB - 3.0, GZ - 2.6], [GX + 1.5, PCB - 1.6, GZ + 2.6])])   # with the pins of the gate
plug = box([GX - 4, PCB - 1.2, GZ + 13.5], [GX + 4, PCB + 4.3, GZ + 28])
FIXED = {'rear part': rear, 'front part': front, 'motor': motor, 'tube': tube}
m3x50 = trimesh.boolean.union([rod(5.5, [-32.2, -10.75, -26], [-29.2, -10.75, -26]), rod(3, [-29.3, -10.75, -26], [20.8, -10.75, -26])])
m3x40 = trimesh.boolean.union([rod(5.5, [-17, -39.2, -20], [-17, -36.2, -20]), rod(3, [-17, -36.3, -20], [-17, 3.8, -20])])


def swing(mesh, d):
    m = mesh.copy()
    m.apply_transform(turn([HINGE[0], HINGE[1], 0], [0, 0, 1], -math.asin(d / REACH)))
    return m


def cal_screw(d):
    x = -42.8 + d * (-27.3 - HINGE[1]) / REACH
    return trimesh.boolean.union([rod(5.5, [x - 3, -27.3, -33], [x, -27.3, -33]), rod(3, [x - .1, -27.3, -33], [x + 25, -27.3, -33])])


def common(a, b):
    v = trimesh.boolean.intersection([a, b])
    return 0 if v.is_empty else v.volume


bad = 0


def want_free(what, a, others):
    global bad
    for name, m in others.items():
        v = common(a, m)
        if v > 0.02:
            bad += 1
            print(f'  COLLISION {what} / {name}: {v:.2f} mm3')


def aperture(d):
    """Corners of the 0.4 x 1.2 mm window of the gate, 3.1 to 4.3 mm above the board"""
    p = np.array([[GX + x, PCB + y, 0] for x in (-.2, .2) for y in (3.1, 4.3)])
    return trimesh.transform_points(p, turn([*HINGE, 0], [0, 0, 1], -math.asin(d / REACH)))


print('bracket on the extruder')
want_free('bracket', fixed, {**FIXED, 'idler': idler})
want_free('M3x40', m3x40, {'motor': motor, 'front part': front})
edge, tip = [flag.vertices[flag.vertices[:, 1] < -18][:, i] for i in (0, 1)]
edge, tip = edge.max(), tip.min()
for d in (-2.2, -1.5, -.75, 0, .75, 1.5):
    parts = {'carrier': swing(carrier, d), 'board': swing(board, d), 'plug': swing(plug, d),
             'gate lower': swing(gate_lower, d), 'gate upper': swing(gate_upper, d), 'gate bottom': swing(gate_bottom, d)}
    for n, m in parts.items():
        want_free(f'gate {d:+.2f}: {n}', m, {**FIXED, 'bracket': fixed})
    if d > -2:
        want_free(f'gate {d:+.2f}: calibration screw', cal_screw(d), {'carrier': parts['carrier'], 'board': parts['board'], **FIXED})
    lean = 0
    for travel in np.arange(0, 4.5, .4):
        f, s = flag.copy(), m3x50.copy()
        f.apply_translation([travel, lean, 0])
        while lean < 1 and any(common(f, parts[n]) > .005 for n in ('carrier', 'gate bottom')):
            lean += .05
            f.apply_translation([0, .05, 0])
        s.apply_translation([travel, lean, 0])
        want_free(f'gate {d:+.2f}, flag {travel:.1f}', f, {**FIXED, 'bracket': fixed, **parts})
        want_free(f'gate {d:+.2f}, M3x50 {travel:.1f}', s, {'rear part': rear, 'front part': front, 'carrier': parts['carrier'], 'flag': f})
    window = aperture(d)
    deep = window[:, 1].min() - (tip + lean)
    print(f'gate {d:+.2f}: flag pushed back by {lean:.2f}, shades the light after {window[:, 0].min() - edge:.2f} to '
          f'{window[:, 0].max() - edge:.2f} mm, reaches {deep:.2f} mm under the window')
print('filament opens the gears, the flag moves by ' + ', '.join(f'{nut(g)[0] - nut(0)[0]:.1f}' for g in (.98, 1.18, 1.38)) + ' mm (1.65 mm, 1.75 mm soft and hard)')
print('collisions:', bad)
sys.exit(bad > 0)
