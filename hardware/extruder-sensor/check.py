#!/usr/bin/env python3
"""Puts the sensor on the original MINI extruder: collisions, light, calibration, springs.

    git clone --depth 1 https://github.com/prusa3d/Original-Prusa-MINI
    pip install trimesh manifold3d scipy networkx shapely    (and OpenSCAD)
    ./check.py Original-Prusa-MINI/STL
"""
import math, pathlib, re, subprocess, sys, tempfile
import numpy as np, trimesh
from shapely import affinity
from shapely.geometry import Polygon

HERE = pathlib.Path(__file__).parent
STL = pathlib.Path(sys.argv[1])


def move(rot, shift):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = rot, shift
    return m


def original(name, rot, shift):
    m = trimesh.load(STL / f'MINI-extruder-{name}.stl')
    m.apply_transform(move(rot, shift))
    return m


def openscad(out, *args):
    subprocess.run(['openscad', '-o', out, *args, HERE / 'extruder-sensor.scad'], check=True, stderr=subprocess.DEVNULL)


def rod(d, a, b):
    return trimesh.creation.cylinder(d / 2, segment=[a, b], sections=48)


def box(lo, hi):
    return trimesh.creation.box(bounds=[lo, hi])


def join(*parts):
    return trimesh.boolean.union(parts)


# --- the original extruder in the axes of extruder-sensor.scad
rear = original('rear', [[1, 0, 0], [0, 0, -1], [0, 1, 0]], [-125, 0, -103.07])
front = original('front', [[1, 0, 0], [0, 0, 1], [0, -1, 0]], [-518.3, -31, 38.07])
idler = original('idler', [[0, 0, -1], [-1, 0, 0], [0, 1, 0]], [26.5, 114.5, -111.75])
PIVOT, GEAR = np.array([20.0, 17.0]), np.array([-2.0, 16.4])
motor = box([-21.15, -71, -21.15], [21.15, -31, 21.15])
motor.apply_transform(move(trimesh.transformations.rotation_matrix(math.pi / 4, [0, 1, 0])[:3, :3], [-2, 0, 0]))
tube = rod(4, [-6.7, -10.75, 5.34], [-46, -10.75, -33.96])
PRINTER = {'rear part': rear, 'front part': front, 'motor': motor, 'tube': tube}


def nut(gap):
    """Where the idler takes the nut of the tension screw when the gears open by gap. The bearing sits 12.96 left of and 9.59 under the pivot."""
    r, d = math.hypot(12.96, 9.59), np.linalg.norm(PIVOT - GEAR)
    to_gear = math.atan2(*(GEAR - PIVOT)[::-1]) % (2 * math.pi)
    a = to_gear + math.acos((d * d + r * r - (12.5 + gap) ** 2) / (2 * d * r)) - math.atan2(-9.59, -12.96) % (2 * math.pi)
    return PIVOT[0] - 3.4 * math.cos(a) + 43 * math.sin(a)


WAYS = [nut(g) - nut(0) for g in (.98, 1.18, 1.38)]     # 1.65 mm, 1.75 mm soft and hard

# --- our part and its numbers
part = {}
with tempfile.TemporaryDirectory() as d:
    for name in ('sensor', 'finger', 'seat', 'frame', 'wedge screw'):
        openscad(pathlib.Path(d, 'p.stl'), '-D', f'part="{name}"')
        part[name] = trimesh.load(pathlib.Path(d, 'p.stl'))
    openscad(pathlib.Path(d, 'p.echo'))
    N = {k: np.array(eval(v)) for k, v in re.findall(r'(\w+) = ([-\d.e]+|\[[-\d., e]+\])', pathlib.Path(d, 'p.echo').read_text())}
F, S, PCB, HEAD = N['f_pin'], N['s_pin'], float(N['pcb']), N['head']
(GY, GZ), (CY, CZ) = N['gate'], N['screw']
board = {
    'board': join(box([PCB - 1.6, GY - 4, GZ - 7], [PCB, GY + 4, GZ + 13.5]), box([PCB - 3, GY - 1.5, GZ - 2.6], [PCB, GY + 1.5, GZ + 2.6]),
                  box([PCB - 3.1, GY - 3.2, GZ + 8.7], [PCB, GY + 3.2, GZ + 10.3])),     # with the legs of the gate and of the connector
    'gate': join(box([PCB, GY - 2, GZ - 2.5], [PCB + 5.2, GY + 2, GZ - .95]), box([PCB, GY - 2, GZ + .95], [PCB + 5.2, GY + 2, GZ + 2.5])),
    'bottom of the gate': box([PCB, GY - 2, GZ - 2.5], [PCB + 2.4, GY + 2, GZ + 2.5]),
    'plug': box([PCB - 1.2, GY - 4, GZ + 13.5], [PCB + 4.3, GY + 4, GZ + 28]),
    'M2x8': rod(3.8, [PCB, GY, GZ + 6], [PCB + 2, GY, GZ + 6])}
WINDOW = Polygon([(PCB + 3.1, GY - .2), (PCB + 4.3, GY - .2), (PCB + 4.3, GY + .2), (PCB + 3.1, GY + .2)])
BLADE = part['finger'].section([0, 0, 1], [0, 0, GZ]).to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -GZ], [0, 0, 0, 1.]]))[0].polygons_full[0]


def turned(mesh, pin, a):
    m = mesh.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1], [*pin, 0]))
    return m


def seat_angle(cal):
    return math.asin(cal / (CY - S[1]))


def finger_angle(deep):
    """The edge of the foot touches the head of the tension screw that sits this deep"""
    a = 0
    for _ in range(20):
        y = HEAD[1] - math.copysign(2.6, a) - F[1]
        a = math.asin((F[0] + (HEAD[0] + N['way'] / 2 - F[0]) * math.cos(a) - HEAD[0] - deep) / y)
    return a


def shade(deep, cal):
    """Part of the light window covered by the blade"""
    blade = affinity.rotate(BLADE, finger_angle(deep), origin=tuple(F), use_radians=True)
    return blade.intersection(affinity.rotate(WINDOW, seat_angle(cal), origin=tuple(S), use_radians=True)).area / WINDOW.area


def spring(pin, end, a_print, a, t, top):
    """Bent spring as a row of blocks: straight the way it was printed, bent by the force of the screw"""
    l, arm = end - N['root'], (HEAD[1] if pin is F else CY) - end
    turn = lambda p, q: np.array([pin[0] - (p - pin[1]) * math.sin(q), pin[1] + (p - pin[1]) * math.cos(q)])
    s = np.linspace(0, 1, 27)
    line = np.array([turn(N['root'] + l * u, a_print) for u in s])
    side = np.array([math.cos(a_print), math.sin(a_print)])
    push = lambda u: (l * u) ** 2 / 2 * (l + arm) - (l * u) ** 3 / 6
    k = (turn(end, a) - turn(end, a_print)) @ side / push(1)
    line = line + side * (k * push(s))[:, None]
    return trimesh.util.concatenate([trimesh.creation.extrude_polygon(Polygon(np.vstack([p - side * t / 2, p + side * t / 2, q + side * t / 2, q - side * t / 2])),
                                     top - N['bot'], transform=trimesh.transformations.translation_matrix([0, 0, N['bot']])) for p, q in zip(line, line[1:])])


bad = 0


def want_free(what, a, others, allowed=.02):
    global bad
    for name, m in others.items():
        v = trimesh.boolean.intersection([a, m])
        # the blade may push the bottom of the gate by a hair, the seat gives way
        if not v.is_empty and v.volume > (.8 if name == 'bottom of the gate' else allowed):
            bad += 1
            print(f'  COLLISION {what} / {name}: {v.volume:.2f} mm3 around {v.bounds.mean(0).round(1)}')


for name in ('sensor', 'finger', 'seat', 'frame'):
    if not part[name].is_watertight:
        bad += 1
        print('  NOT WATERTIGHT', name)
frame, wedge = part['frame'], part['wedge screw']
a, b = N['wedge_a'], N['wedge_b']
out = (a - b) / np.linalg.norm(a - b)
want_free('frame', frame, {**PRINTER, 'idler': idler})
want_free('wedge screw', wedge, {'motor': motor, 'rear part': rear, 'mounting screw': rod(5.5, [-17, -24.5, -20], [-17, -21.5, -20])})
want_free('key for the wedge screw', rod(3, a + 3 * out, a + 60 * out), {'motor': motor, 'frame': frame})
bite = trimesh.boolean.intersection([wedge, front])
print(f'wedge screw bites into the wall of the hole down to {31 + bite.bounds[1][1]:.1f} mm under the face, {bite.volume:.1f} mm3')

LOW, HIGH = -float(N['push']), float(N['block'][0] - N['side'] + 12)      # range of the calibration screw
LEVER = (GY - S[1]) / (CY - S[1])       # the gate moves this much more than the screw
RATIO = (GY - F[1]) / (HEAD[1] - F[1])  # the blade moves this much less than the tension screw
f_print, s_print = finger_angle(float(N['bent'])), seat_angle(LOW)
want_free('finger as printed', turned(part['finger'], F, f_print), {'frame': frame, 'seat': turned(part['seat'], S, s_print)})


def test(what, cal, rest):
    """Seat at one calibration, tension screw from its rest position to 4 mm deeper"""
    a = seat_angle(cal)
    seat = {'seat': turned(part['seat'], S, a), 'spring of the seat': spring(S, float(N['s_end']), s_print, a, float(N['s_t']), float(N['s_top'])),
            **{n: turned(m, S, a) for n, m in board.items()}}
    x = N['side'] - 12.03
    m3 = join(rod(5.5, [x - 3, CY, CZ], [x, CY, CZ]), rod(3, [x - .1, CY, CZ], [x + 12, CY, CZ]))
    for n, m in seat.items():
        want_free(f'{what}: {n}', m, {**PRINTER, 'frame': frame, 'wedge screw': wedge}, .1)
    want_free(f'{what}: calibration screw and its key', join(m3, rod(3, [x - 30, CY, CZ], [x, CY, CZ])), {**PRINTER, **{n: seat[n] for n in board}})
    for deep in np.arange(rest, 4, .5):     # deeper the foot may stop on the wall of the hole, the light is on for a long time by then
        b = finger_angle(deep)
        others = {**PRINTER, 'frame': frame, 'wedge screw': wedge, 'calibration screw': m3, **seat}
        if deep == rest:
            others['key'] = rod(2.9, [HEAD[0] + deep, HEAD[1], HEAD[2]], [-37, HEAD[1], HEAD[2]])
        for n, m in {'finger': turned(part['finger'], F, b), 'its spring': spring(F, float(N['f_end']), f_print, b, float(N['f_t']), float(N['f_top']))}.items():
            want_free(f'{what}, tension screw {deep:.1f} deep: {n}', m, others)


print('filament lets the tension screw in by ' + ', '.join(f'{w:.2f}' for w in WAYS) + ' mm (1.65 mm, 1.75 mm soft and hard)')
print(f'one turn of the calibration screw = {.5 * LEVER:.2f} mm of the gate = {.5 * LEVER / RATIO:.2f} mm of the tension screw')

TURNS = 1.5
print(f'calibrated without filament: clockwise until the light passes, back by {TURNS} turns')
for rest in (-.8, -.4, 0, .4, .8):
    for level in (.9, .5, .1):          # nobody knows how much light the sensor needs
        c = np.arange(LOW, HIGH + .001, .01)
        light = [v for v in c if shade(rest, v) <= level]
        if not light:
            print(f'  head {rest:+.1f} mm from flush, switches at {100 * level:.0f} % shade: the calibration screw is too short')
            bad += 1
            continue
        cal = light[0] - .5 * TURNS
        deep = np.arange(rest, rest + 4, .01)
        on = next(v for v in deep if shade(v, cal) <= level) - rest
        print(f'  head {rest:+.1f} mm from flush, switches at {100 * level:.0f} % shade: calibration {cal:+.2f}, then the filament is seen {on:.2f} mm deep')
        if on > WAYS[0] - .5:
            bad += 1
            print('  TOO LATE')
        test(f'head {rest:+.1f}, {100 * level:.0f} %', cal, rest)
E = 1900
for n, (l, arm, t, h, bend) in {'finger': (N['f_end'] - N['root'], HEAD[1] - N['f_end'], N['f_t'], N['f_top'] - N['bot'], (N['bent'], N['bent'] - WAYS[2])),
                                'seat': (N['s_end'] - N['root'], CY - N['s_end'], N['s_t'], N['s_top'] - N['bot'], (N['push'] + HIGH, N['push']))}.items():
    c = l ** 3 / 3 + arm * l ** 2 + arm ** 2 * l
    print(f'spring of the {n}: ' + ', '.join(f'bent by {b:.1f} mm = {E * h * t ** 3 / 12 / c * b:.2f} N, strain {100 * t / 2 * (l + arm) / c * b:.2f} %' for b in bend))
print('collisions and other troubles:', bad)
sys.exit(bad > 0)
