#!/usr/bin/env python3
"""What a change did to a board of SH, and where a signal lacks its ground.

usage: board_diff.py <before.kicad_pcb> <after.kicad_pcb>     (Python of KiCad 9 or 10, it needs pcbnew)

First part: which parts moved, by how much, which are new, which tracks and vias stayed. Whatever stands there and was not asked for is a mistake.
Second part, of the new board: signal vias without a ground via next to them and stretches of signal tracks far from any ground via.
"""
import collections
import math
import sys

import pcbnew

NEAR_VIA, NEAR_TRACK, SIGNAL = 2.0, 5.0, 0.31     # mm: ground next to a signal via, ground along a track, the widest track that counts as a signal


def mm(v):
    return round(pcbnew.ToMM(v), 2)


def xy(p):
    return mm(p.x), mm(p.y)


def is_via(t):
    return t.GetClass() == 'PCB_VIA'


def parts(board):
    return {f.GetReference(): (*xy(f.GetPosition()), round(f.GetOrientationDegrees()) % 360, f.GetValue()) for f in board.GetFootprints()}


def tracks(board):
    return collections.Counter((is_via(t), 0 if is_via(t) else t.GetLayer(), frozenset((xy(t.GetStart()), xy(t.GetEnd())))) for t in board.GetTracks())


def moved(old, new):
    a, b, groups = parts(old), parts(new), collections.defaultdict(list)
    for ref in a.keys() & b.keys():
        (x, y, turn, value), (x1, y1, turn1, value1) = a[ref], b[ref]
        what = (round(x1 - x, 2), round(y1 - y, 2), (turn1 - turn) % 360, f' {value} -> {value1}' if value != value1 else '')
        groups[what].append(ref)
    print('parts that stayed:', len(groups.pop((0, 0, 0, ''), [])))
    for (dx, dy, turn, value), refs in sorted(groups.items(), key=lambda g: -len(g[1])):
        print(f'  {dx:+.2f} {dy:+.2f} mm, turned {turn}{value}:', *sorted(refs))
    print('new parts:', *sorted(b.keys() - a.keys()), '| gone:', *sorted(a.keys() - b.keys()) or '-')
    s, t = tracks(old), tracks(new)
    kept, shifts = s & t, collections.Counter()
    print(f'tracks and vias: {sum(s.values())} before, {sum(kept.values())} of them in the same place, {sum(t.values())} now')
    for (dx, dy, turn, _), refs in groups.items():
        if not turn and len(refs) > 1:
            shifts[dx, dy] = sum((collections.Counter({(v, l, frozenset((round(x + dx, 2), round(y + dy, 2)) for x, y in e)): n for (v, l, e), n in (s - kept).items()}) & t).values())
    for (dx, dy), n in shifts.items():
        print(f'  {n} went along by {dx:+.2f} {dy:+.2f} mm')


def ground(board):
    gnd = [xy(t.GetPosition()) for t in board.GetTracks() if is_via(t) and t.GetNetname() == 'GND']
    gnd += [xy(p.GetPosition()) for p in board.GetPads() if p.GetNetname() == 'GND' and p.GetDrillSize().x]
    pads = [xy(p.GetPosition()) for p in board.GetPads() if p.GetDrillSize().x]
    wide = {t.GetNetname() for t in board.GetTracks() if not is_via(t) and mm(t.GetWidth()) > SIGNAL} | {z.GetNetname() for z in board.Zones()}

    def gap(p):
        return min(math.dist(p, g) for g in gnd)
    print('signal vias and tracks far from the ground:')
    for t in board.GetTracks():
        name = t.GetNetname()
        if name in wide or not name:
            continue
        if is_via(t):
            d = gap(xy(t.GetPosition()))
            if d > NEAR_VIA and min(math.dist(xy(t.GetPosition()), p) for p in pads) > 0.1:
                print(f'  via {name} at {xy(t.GetPosition())}: the nearest ground via is {d:.1f} mm away')
        else:
            (x, y), (x1, y1) = xy(t.GetStart()), xy(t.GetEnd())
            steps = max(1, int(math.dist((x, y), (x1, y1)) / 0.5))
            d, where = max((gap(p), p) for p in ((round(x + (x1 - x) * i / steps, 2), round(y + (y1 - y) * i / steps, 2)) for i in range(steps + 1)))
            if d > NEAR_TRACK:
                print(f'  track {name} at {where}: the nearest ground via is {d:.1f} mm away')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    before, after = (pcbnew.LoadBoard(p) for p in sys.argv[1:])
    moved(before, after)
    ground(after)
