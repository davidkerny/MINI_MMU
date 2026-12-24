#!/usr/bin/env python3
"""Lays out the board of Převaděč spojitosti (KiCad 7), checks it and writes the files for JLCPCB.

usage: make_pcb.py [output directory]     (after make_schematic.py, needs the Python module pcbnew of KiCad 7)

The board can also be edited by hand in KiCad, but then do not run this script again, it would throw the changes away.
"""
import csv
import math
import os
import re
import subprocess
import sys
import tempfile
import uuid
import zipfile

import pcbnew

import make_schematic as sch
from kisch import NAMESPACE, children, parse

W, H = 84.0, 54.0  # mm, x to the right, y down, 0,0 is the top left corner
ORIGIN = (100.0, 80.0)  # of the board on the drawing sheet
LIBRARY = os.environ.get('KICAD7_FOOTPRINT_DIR', '/usr/share/kicad/footprints')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'adapter')
F, B = pcbnew.F_Cu, pcbnew.B_Cu

# Parts: x, y, angle of the footprint | x, y, angle of its name on the board, None = the name is in TEXTS or nowhere
PLACE = {
    # left: the printer at the top edge, the level shifter with one column for every signal, the MMU at the bottom edge
    'J23': ((12.5, 4.6, 0), None), 'J7': ((12.5, 16.4, 90), None),
    'R1': ((14.4, 21.3, 90), (16.1, 21.3, 90)), 'Q1': ((13.45, 27.1, 270), (15.4, 28.7, 0)), 'R4': ((10.83, 31.4, 90), (9.1, 31.4, 90)),
    'R2': ((19.4, 21.3, 90), (21.1, 21.3, 90)), 'Q2': ((18.45, 27.1, 270), (20.4, 28.7, 0)), 'R6': ((18.45, 31.4, 270), (20.1, 31.4, 90)),
    'R5': ((15.91, 31.4, 90), (14.35, 31.4, 90)),
    'R3': ((24.4, 21.3, 90), (26.1, 21.3, 90)), 'Q3': ((23.45, 27.1, 270), (25.4, 28.7, 0)),
    'J3': ((20.99, 46.5, 270), None), 'J5': ((33.5, 43.5, 0), None),
    'TP1': ((29.75, 50.5, 0), None), 'TP2': ((31.25, 50.5, 0), None), 'TP3': ((34.25, 50.5, 0), None),
    # middle: the option at the top edge, two lights, the converter from the right to the left
    'J8': ((40.3, 4.6, 90), None), 'R17': ((42.2, 10.6, 0), (42.75, 12.12, 0)), 'D9': ((39.9, 13.95, 270), (39.9, 16.75, 0)),
    'D8': ((47.92, 13, 270), (45.4, 13, 90)), 'Q6': ((45.38, 18.5, 90), (48.2, 18.5, 0)),
    'R15': ((42.2, 14.55, 270), (43.95, 15.75, 90)), 'R16': ((42.2, 18.3, 270), (40.4, 18.85, 90)),
    'R7': ((28.74, 20.6, 0), (28.74, 18.9, 0)), 'D3': ((32.6, 20.6, 180), (31.6, 18.9, 0)), 'R10': ((28.74, 23, 0), (28.74, 24.8, 0)), 'D4': ((32.6, 23, 180), (31.6, 24.8, 0)),
    'C3': ((56.6, 25.4, 90), (55.36, 22.6, 90)), 'U1': ((53.6, 31, 270), (57.2, 34.3, 0)), 'D2': ((52.9, 23.6, 90), (52.9, 19.3, 0)),
    'R14': ((49.65, 29.6, 90), (48.1, 30.1, 90)), 'R13': ((49.65, 33.3, 90), (48.1, 33.4, 90)),
    'L1': ((45.6, 26, 180), (43.1, 32.05, 0)), 'C2': ((34.6, 29.25, 90), (37.4, 31.6, 0)), 'C1': ((56, 40.1, 90), (51.4, 38.85, 0)),
    # right: 24 V from the top and from the right edge, the fuse, the protection, down to the MMU
    'J6': ((69.5, 5.5, 180), None), 'J2': ((70.5, 21, 180), None), 'F1': ((63.5, 14, 270), None), 'D1': ((59.5, 19.4, 90), (57.7, 19.8, 90)),
    'Q4': ((60.3, 26.5, 90), (62.8, 26.5, 90)), 'Q5': ((65.3, 26.5, 90), (67.7, 26.5, 90)), 'R9': ((59.35, 31.6, 270), (61.05, 31.6, 90)), 'R8': ((64.35, 31.6, 90), (66.05, 31.6, 90)),
    'R11': ((70.2, 28.2, 0), (70.2, 26.5, 0)), 'D5': ((74, 28.2, 180), (74, 26.5, 0)), 'D6': ((74, 30.5, 0), (70.8, 30.5, 0)),
    'R12': ((70.2, 32.8, 0), (70.2, 34.55, 0)), 'D7': ((74, 32.8, 180), (74, 34.55, 0)),
    'J4': ((50.5, 48.5, 0), None),
    'H1': ((4, 4, 0), None), 'H2': ((W - 4, 4, 0), None), 'H3': ((4, H - 4, 0), None), 'H4': ((W - 4, H - 4, 0), None),
}
# net, layer (F = top, B = bottom), width, points: pad or x,y; * = via. A slanted stretch goes straight first, then at 45 degrees. Corners are cut.
ROUTES = '''
/PE0 F .3 J23.1 12.5,16.4 Q1.2
/PE0 F .3 12.5,20.3 R1.2
/PB6_TX F .3 J23.3 17.5,16.4 Q2.2
/PB6_TX F .3 17.5,20.3 R2.2
/PB7_RX F .3 J23.4 20,16.4 22.5,18.9 Q3.2
/PB7_RX F .3 22.5,20.3 R3.2
/PB5 F .3 J23.2 15,16.4
/PB5 B .3 J23.2 15,7.6 36.5,7.6 42.51,13.61 43.75,13.61
/PB5 F .3 43.75,13.61* R15.1
/+3V3 F .5 J23.7 27.5,16.4
/+3V3 F .5 J23.8 30,16.4
/+3V3 F .5 J7.7 J7.8
/+3V3 B .5 J7.7 27.74,24.1 14.4,24.1
/+3V3 F .3 R1.1 14.4,24.1* Q1.1
/+3V3 F .3 R2.1 19.4,24.1* Q2.1
/+3V3 F .3 R3.1 24.4,24.1* Q3.1
/+3V3 F .3 J7.7 R7.1
R7.2 F .3 R7.2 D3.2
/MMU_RESET F .3 Q1.3 13.45,34 10.83,36.62 J3.5
/MMU_RESET F .3 13.45,30.4 R4.2
/MMU_RESET B .3 J3.5 12.23,47.9 30.15,47.9 32.75,50.5
/MMU_RESET F .3 32.75,50.5* J5.6
Q2.3 F .3 Q2.3 R6.1 R5.2
/MMU_RX F .3 R6.2 J3.2
/MMU_RX F .3 18.45,37 29.75,37 J5.1
/MMU_TX F .3 Q3.3 23.45,35.45*
/MMU_TX F .3 23.45,31.4 31.25,31.4 J5.3
/MMU_TX B .3 23.45,35.45 15.91,35.45
/MMU_TX F .3 15.91,35.45* J3.3
J5.2 F .3 J5.2 TP1.1
J5.4 F .3 J5.4 TP2.1
J5.8 F .3 J5.8 TP3.1
+5V6 F 1.2 L1.2 37.35,29.25 C2.1
+5V6 F .8 C2.1 32.75,31.1 32.75,38
+5V6 F .8 J5.5 32.75,41.05 20.99,41.05 J3.1
+5V6 F .5 L1.2 39.9,25.3 D9.2
+5V6 F .3 C2.1 37.8,32.45 47.6,32.45 R13.1
+5V6 F .3 R10.1 27.74,25.505 33.045,30.805
+5V6 B .3 32.75,33.9* 15.91,33.9* 10.83,33.9*
+5V6 F .3 R4.1 10.83,33.9
+5V6 F .3 R5.1 15.91,33.9
R10.2 F .3 R10.2 D4.2
/FB F .3 R14.1 R13.2
/FB F .3 49.65,31.45 52.965,31.45 U1.3
J8.1 F .5 J8.1 40.3,12 D9.1
J8.1 F .5 40.3,10.6 R17.1
/OUT F 1 J8.3 Q6.3
/OUT F .5 R17.2 45.38,10.6
/OUT F 1 45.38,15 D8.2
R15.2 F .3 R15.2 R16.1
R15.2 F .3 R16.1 44.43,17.3 Q6.1
+24V F .8 57.3,27 58,26.3 58,19.6 55.2,16.8 55.2,12 47.92,12
+24V F 1 D8.1 J8.4
+24V F .3 66.5,32.8 R12.1
R12.2 F .3 R12.2 D7.2
/24V_IN F .3 69.2,24 R11.1
R11.2 F .3 R11.2 D5.2 D6.1
Q4.1 F .3 Q4.1 59.35,29.3* R9.1
Q4.1 F .3 Q5.1 64.35,29.3* R8.2
Q4.1 B .3 59.35,29.3 64.35,29.3
GND F .5 R9.2 59.35,34.5*
GND F .8 D1.2 57.7,17.75*
GND F .5 Q6.2 47.5,19.75*
'''
# Copper areas on the top: net, corners. GND fills the rest of both sides.
AREAS = '''
/24V_IN 49.9,0.6 61.1,0.6 61.1,11.8 69.7,11.8 69.7,18.9 73.7,18.9 73.7,24.6 67.4,24.6 67.4,16.2 57.6,16.2 57.6,11.1 49.9,11.1
F1.2 61.6,17.2 66.3,17.2 66.3,26.2 58.6,26.2 58.6,20 61.6,20
+24V 60.35,26.8 67.3,26.8 67.3,42.4 56.4,42.4 56.4,53.4 43.4,53.4 43.4,50.6 35.1,50.6 35.1,47.4 43.4,47.4 43.4,38.85 57.1,38.85 57.1,37.2 56.2,36.3 56.2,29.9 55,29.9 55,25.9 57.9,25.9 57.9,36.2 60.35,36.2
U1.2 44.3,24.8 51.4,24.8 51.9,24.3 53.9,24.3 53.9,26.9 54.6,27.6 54.6,29.3 53.87,29.3 53.87,27.83 53.24,27.2 44.3,27.2
'''
# Vias between the two sides of the ground: along the edges, and where a part or a piece of copper needs one
GND_VIAS = '''
1.5,10 1.5,18.5 1.5,27 1.5,35.5 1.5,44 40.4,52.6 71.5,52.5 76,52.5 82.9,44.4 82.5,35.4 82.5,14 76.5,1.5 9.5,1.5
34.65,40.9 34.65,42.5 34.65,44.1 21.6,33.05 24.4,39 24.5,45 17.18,37.8 7,22.7 7,18.5 24.3,10.5 60.5,44.5 51.56,17.5 66,10.2
51.2,21 51.2,22.2 56.8,22.9 56.8,21.6 51.2,30.2 54,31.1 55,31.1 51.7,35.2 53.6,35.2 55.3,35.2
'''
FULL_PADS = 'Q4.2 Q4.3 Q5.2 Q5.3 D1.1 D1.2 J4.1 J6.2 J5.10 J5.12 U1.1 U1.2 U1.5 U1.6 U1.7 U1.8 D2.1 D2.2 C3.1 C3.2 L1.1'  # the pulse and the whole current go through them: no thermal relief
# Frames around the options and around the text for an AI: side, x0, y0, x1, y1
FRAMES = (('F', 38.3, 0.9, 49.85, 20.4), ('B', 3.2, 25.1, 32.9, 32.45))
# The mark of the maker, a diode: polygons
MARK = (((70.7, 47.05), (70.7, 48.45), (72, 47.75)), ((72, 47.05), (72, 48.45), (72.25, 48.45), (72.25, 47.05)), ((70.1, 47.68), (70.1, 47.82), (72.85, 47.82), (72.85, 47.68)))

# Texts on the board: side (F front, B back, A both), x, y, angle, size, side of the text where x,y is (l, c, r), text
TEXTS = '''
A 23.75 1.25 0 1 c J23  MINI BUDDY BOARD
A 12.5 14.7 90 1 l PE0 RST
A 15.04 14.7 90 1 l PB5
A 17.58 14.7 90 1 l PB6 TX
A 20.12 14.7 90 1 l PB7 RX
A 22.66 14.7 90 1 l NC
A 25.2 14.7 90 1 l NC
A 27.74 14.7 90 1 l 3V3
A 30.28 14.7 90 1 l 3V3
A 32.82 14.7 90 1 l GND
A 35.36 14.7 90 1 l GND
A 44.1 2.1 0 1 c J8 OPTION
A 40.3 9.2 90 1 l 5V
A 42.84 9.2 90 1 l GND
A 45.38 9.2 90 1 l OUT
A 47.92 9.2 90 1 l 24V
F 34.7 20.6 0 1 l 3V3
F 34.7 23 0 1 l 5V6
F 76.1 28.2 0 1 l 24V IN
F 76.1 30.5 0 1 l WRONG
F 76.1 32.8 0 1 l 24V OUT
A 55.5 12.2 0 1.2 c +24V
A 69.5 12.2 0 1.2 c GND
A 62.5 10 90 1 l J6 24V IN
F 56 14.6 0 1 c J6: 2A FUSE
F 56 16.2 0 1 c AT PRINTER
F 66.4 16.5 90 1 c F1 1.35A
A 78.5 10.4 0 1.2 c J2 24V
A 78.5 12.4 0 1 c CENTER +
F 76.3 36.6 0 1 c J2 OR J6
F 76.3 38.2 0 1 c NEVER BOTH
B 76.5 27.4 0 1 c J2 OR J6
B 76.5 29 0 1 c NEVER BOTH
A 15.9 52.6 0 1 c MMU MK3S CABLE
A 7.6 46.5 0 1 c J3
A 10.83 44.3 90 1 l RESET
A 13.37 44.3 90 1 l GND
A 15.91 44.3 90 1 l MMU TX
A 18.45 44.3 90 1 l MMU RX
A 20.99 44.3 90 1 l 5V6
A 10.83 48.4 90 1 r BRN
A 17.18 48.4 90 1 r WHT
A 19.72 48.4 90 1 r BLU
F 29.75 37.3 90 1 l MMU RX
F 31.25 37.3 90 1 l MMU TX
F 32.75 37.3 90 1 l 5V6
F 35.75 36.8 0 1 c GND
F 33.5 52.6 0 1 c MMU MK4 CABLE
F 42.35 43.5 0 1 c J5
A 50.5 42.05 0 1.2 c +24V
A 64.5 42.05 0 1.2 c GND
A 57.5 53 90 1 l J4 MMU 24V
F 76 40.6 0 1.8 c Převaděč
F 76 43.2 0 1.8 c spojitosti
F 76 45.7 0 1 c KATODA OLOMÓC
F 73.2 47.75 0 1 l rev F
B 82 32 0 1.8 l Převaděč spojitosti
B 82 34.4 0 1.2 l KATODA OLOMÓC, rev F
B 18.05 26.4 0 1.2 c SCAN WITH AI TO WIRE IT UP
B 18.05 28.25 0 1 c How do I connect this board?
B 18.05 29.8 0 1 c Read the manual first:
B 18.05 31.3 0 1 c github.com/davidkerny/MINI_MMU
B 46.5 18.8 0 1 l J23: PINS 5, 6
B 46.5 20.4 0 1 l STAY EMPTY (EEPROM)
B 43.4 36.3 0 1.2 l J5 MMU MK4 CABLE
B 43.4 38.2 0 1 l 1 MMU RX
B 43.4 40 0 1 l 3 MMU TX
B 43.4 41.8 0 1 l 5 5V6
B 43.4 43.6 0 1 l 7 GND
B 43.4 45.4 0 1 l 9 GND
B 43.4 47.2 0 1 l 11 GND
B 33.8 38.2 0 1 l 2 RS485-
B 33.8 40 0 1 l 4 RS485+
B 33.8 41.8 0 1 l 6 RESET
B 33.8 43.6 0 1 l 8 AC FAULT
B 33.8 45.4 0 1 l 10 +24V
B 33.8 47.2 0 1 l 12 +24V
'''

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


def mm(value):
    return pcbnew.FromMM(value)


def at(x, y):
    return pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] + y))


def where(position):
    return round(pcbnew.ToMM(position.x) - ORIGIN[0], 3), round(pcbnew.ToMM(position.y) - ORIGIN[1], 3)


class Board:
    def __init__(self, netlist):
        self.b = pcbnew.BOARD()
        self.nets, self.pads, self.of_pad = {}, {}, {}
        tree = parse(open(netlist, encoding='utf-8').read())
        for n in children(children(tree, 'nets')[0], 'net'):
            name = str(children(n, 'name')[0][1])
            net = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(net)
            self.nets[name] = net
            for p in children(n, 'node'):
                self.of_pad[str(children(p, 'ref')[0][1]), str(children(p, 'pin')[0][1])] = net
        self.path = {str(children(c, 'ref')[0][1]): str(children(c, 'tstamps')[0][1]) for c in children(children(tree, 'components')[0], 'comp')}

    def rules(self):
        """Limits of JLCPCB for two layers and 1 oz of copper, with a reserve"""
        s = self.b.GetDesignSettings()
        s.m_MinClearance, s.m_TrackMinWidth, s.m_ViasMinSize, s.m_MinThroughDrill = mm(0.2), mm(0.25), mm(0.8), mm(0.4)
        s.m_ViasMinAnnularWidth, s.m_HoleClearance, s.m_HoleToHoleMin, s.m_CopperEdgeClearance = mm(0.2), mm(0.28), mm(0.45), mm(0.4)
        s.m_SilkClearance, s.m_MinSilkTextHeight, s.m_MinSilkTextThickness = mm(0.1), mm(1), mm(0.15)

    def part(self, ref, place, name_place):
        value, footprint, fields, dnp = sch.s.parts[ref]
        lib, name = footprint.split(':')
        fp = pcbnew.FootprintLoad(os.path.join(HERE, 'adapter', lib + '.pretty') if lib == 'MINI_MMU' else f'{LIBRARY}/{lib}.pretty', name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPath(pcbnew.KIID_PATH('/' + self.path[ref]))
        for field in fields.items():
            fp.SetProperty(*field)
        self.b.Add(fp)
        fp.SetPosition(at(*place[:2]))
        fp.SetOrientationDegrees(place[2])
        fp.Value().SetVisible(False)
        fp.Reference().SetVisible(bool(name_place))
        if name_place:
            fp.Reference().SetPosition(at(*name_place[:2]))
            fp.Reference().SetTextAngleDegrees(name_place[2] - place[2])
            fp.Reference().SetKeepUpright(False)
        if ref == 'C1':  # its plus sign goes to the other side, left of it stands +24V of J4
            for g in fp.GraphicalItems():
                if g.GetLayer() == pcbnew.F_SilkS and isinstance(g, pcbnew.FP_SHAPE) and g.GetEnd0().x < -mm(1.5):
                    g.Move(pcbnew.VECTOR2I(0, mm(3.678)))
        if dnp:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        for p in fp.Pads():
            net = self.of_pad.get((ref, p.GetNumber()))
            if net:
                p.SetNet(net)
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                p.SetLocalClearance(mm(1.95))  # no copper under the head of the screw
            if name.startswith('Terminal_2xM4'):
                p.SetLocalClearance(mm(0.9)), p.SetThermalGap(mm(0.5)), p.SetThermalSpokeWidth(mm(2))
            self.pads.setdefault(f'{ref}.{p.GetNumber()}', []).append(p)

    def outline(self):
        r = 2.0
        k = r * (1 - 2 ** -0.5)
        for points in (((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r)), ((0, r), (k, k), (r, 0)),
                       ((W - r, 0), (W - k, k), (W, r)), ((W, H - r), (W - k, H - k), (W - r, H)), ((r, H), (k, H - k), (0, H - r))):
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_ARC if len(points) == 3 else pcbnew.SHAPE_T_SEGMENT)
            if len(points) == 3:
                s.SetArcGeometry(*[at(*p) for p in points])
            else:
                s.SetStart(at(*points[0])), s.SetEnd(at(*points[1]))
            s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(mm(0.1))
            self.b.Add(s)

    def point(self, text):
        return where(self.pads[text][0].GetPosition()) if text in self.pads else tuple(float(v) for v in text.split(','))

    def net(self, text):
        """A net by its name or, when it has only an automatic one, by one of its pads"""
        return self.nets[text] if text in self.nets else self.pads[text][0].GetNet()

    def via(self, net, x, y):
        via = pcbnew.PCB_VIA(self.b)
        via.SetPosition(at(x, y)), via.SetDrill(mm(0.4)), via.SetWidth(mm(0.8)), via.SetNet(net)
        self.b.Add(via)

    def track(self, net, layer, width, a, b):
        t = pcbnew.PCB_TRACK(self.b)
        t.SetStart(at(*a)), t.SetEnd(at(*b)), t.SetLayer(layer), t.SetWidth(mm(width)), t.SetNet(net)
        self.b.Add(t)

    def route(self, name, layer, width, *points):
        net, width, line = self.net(name), float(width), []  # x, y, the corner may be cut
        for p in points:
            x, y = self.point(p.rstrip('*'))
            if line:
                dx, dy = x - line[-1][0], y - line[-1][1]
                k = min(abs(dx), abs(dy))
                if k > 0.0005 and abs(abs(dx) - abs(dy)) > 0.0005:
                    line.append((round(x - (k if dx > 0 else -k), 3), round(y - (k if dy > 0 else -k), 3), False))
            line.append((x, y, p not in self.pads and p[-1] != '*'))
            if p[-1] == '*':
                self.via(net, x, y)
        done = [line[0][:2]]
        for a, (x, y, cut), c in zip(line, line[1:], line[2:]):
            la, lc = math.dist(a[:2], (x, y)), math.dist(c[:2], (x, y))
            if cut and min(la, lc) > 0.8 and abs((a[0] - x) * (c[0] - x) + (a[1] - y) * (c[1] - y)) < 0.001:  # a right angle
                k = min(1.0 + width / 2, la / 2, lc / 2)
                done += [(round(x + (q[0] - x) * k / l, 3), round(y + (q[1] - y) * k / l, 3)) for q, l in ((a, la), (c, lc))]
            else:
                done.append((x, y))
        done.append(line[-1][:2])
        for a, b in zip(done, done[1:]):
            self.track(net, F if layer == 'F' else B, width, a, b)

    def area(self, net, layer, corners, priority, clearance):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer), z.SetNet(net), z.SetAssignedPriority(priority), z.SetLocalClearance(mm(clearance)), z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL), z.SetThermalReliefGap(mm(0.3)), z.SetThermalReliefSpokeWidth(mm(0.6))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.SMOOTHING_FILLET), z.SetCornerRadius(mm(0.8))
        z.Outline().NewOutline()
        for corner in corners:
            z.Outline().Append(at(*corner))
        self.b.Add(z)

    def copper(self):
        for line in ROUTES.strip().splitlines():
            self.route(*line.split())
        for line in AREAS.strip().splitlines():
            name, *corners = line.split()
            self.area(self.net(name), F, [self.point(c) for c in corners], 1, 0.3)
        for layer in (F, B):
            self.area(self.nets['GND'], layer, [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)], 0, 0.25)
        for p in GND_VIAS.split():
            self.via(self.nets['GND'], *self.point(p))
        for p in FULL_PADS.split():
            self.pads[p][0].SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    def texts(self):
        for line in TEXTS.strip().splitlines():
            sides, x, y, angle, size, align, text = line.split(maxsplit=6)
            for side in {'A': 'FB'}.get(sides, sides):
                self.write(side, float(x), float(y), float(angle), float(size), align, text)
        for side, x0, y0, x1, y1 in FRAMES:
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_RECT)
            s.SetStart(at(x0, y0)), s.SetEnd(at(x1, y1)), s.SetLayer(pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS), s.SetWidth(mm(0.15))
            self.b.Add(s)
        for corners in MARK:
            area = pcbnew.SHAPE_POLY_SET()
            area.NewOutline()
            for corner in corners:
                area.Append(at(*corner))
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_POLY)
            s.SetPolyShape(area), s.SetFilled(True), s.SetLayer(pcbnew.F_SilkS), s.SetWidth(mm(0.1))
            self.b.Add(s)

    def write(self, side, x, y, angle, size, align, text):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(text), t.SetPosition(at(x, y)), t.SetTextAngleDegrees(angle if side == 'F' else -angle)
        t.SetLayer(pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS), t.SetMirrored(side == 'B')
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))), t.SetTextThickness(mm(max(0.15, size * 0.16)))
        t.SetHorizJustify({'l': pcbnew.GR_TEXT_H_ALIGN_LEFT, 'c': pcbnew.GR_TEXT_H_ALIGN_CENTER, 'r': pcbnew.GR_TEXT_H_ALIGN_RIGHT}[align])
        self.b.Add(t)

    def written(self):
        """Everything printed on the board that can be read, and its box"""
        names = [fp.Reference() for fp in self.b.GetFootprints() if fp.Reference().IsVisible()]
        for t in [d for d in self.b.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT)] + names + [i for i in self.printed() if isinstance(i, pcbnew.FP_TEXT)]:
            yield t, t.GetBoundingBox()

    def printed(self):
        """The pictures of the parts on the board"""
        return [i for fp in self.b.GetFootprints() for i in fp.GraphicalItems() if i.GetLayer() == pcbnew.F_SilkS]

    def unreadable(self):
        """Texts with a via or a hole in them"""
        for t, box in self.written():
            back = t.GetLayer() == pcbnew.B_SilkS
            for i in [*[v for v in self.b.GetTracks() if isinstance(v, pcbnew.PCB_VIA)], *[p for p in self.b.GetPads() if p.GetDrillSize().x]]:
                hit = pcbnew.BOX2I(box.GetPosition(), box.GetSize())
                hit.Inflate(i.GetBoundingBox().GetWidth() // 2 - mm(0.1))
                if hit.Contains(i.GetPosition()):
                    yield f'text "{t.GetShownText()}" on the {"back" if back else "front"} has a hole in it at {where(i.GetPosition())}'


def steady(pcb):
    """The same input gives the same file, good for git: KiCad orders the items by their random numbers"""
    stamp = re.compile(r'\(tstamp [0-9a-f-]+\)')

    def ordered(text, indent, kinds):
        items = [item.rstrip() for item in re.split(rf'\n(?={indent}\()', text)]
        for kind in kinds:
            which = [n for n, item in enumerate(items) if re.match(rf'{indent}\(({kind})', item)]
            for n, item in zip(which, sorted((items[n] for n in which), key=lambda item: stamp.sub('', item))):
                items[n] = item
        return '\n'.join(items)

    text = open(pcb, encoding='utf-8').read().rstrip()[:-1].rstrip()  # without the last bracket
    text = re.sub(r'(?ms)^  \(footprint .*?^  \)$', lambda m: ordered(m[0], '    ', ['fp_text user']), text)
    text = ordered(text, '  ', ['footprint', 'gr_', 'segment|via|arc', 'zone'])
    count = iter(range(10 ** 6))
    text = stamp.sub(lambda m: f'(tstamp {uuid.uuid5(NAMESPACE, f"{sch.NAME}.pcb{next(count)}")})', text)
    open(pcb, 'w', encoding='utf-8').write(text + '\n)\n')


def gerbers(pcb, path):
    """Settings from the JLCPCB guide for KiCad: Protel names, no silkscreen on the pads, covered vias, slots as alternate drill"""
    with tempfile.TemporaryDirectory() as d:
        run = lambda *a: subprocess.run(['kicad-cli', 'pcb', 'export', *a, pcb], check=True, stdout=subprocess.DEVNULL)
        run('gerbers', '-o', d, '--subtract-soldermask', '-l', 'F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts')
        run('drill', '-o', d + '/', '--excellon-separate-th')
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            for name in sorted(os.listdir(d)):
                if name.endswith('.gbrjob'):
                    continue
                text = open(os.path.join(d, name), encoding='utf-8').read()
                text = re.sub(r'(CreationDate,|date )[^*%\n]*', lambda m: m[1] + sch.DATE, text)  # the same board gives the same file
                z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), text, zipfile.ZIP_DEFLATED)


def lay(part, ours, angle):
    """Turns a part by the angle and moves it over the pads of the same names. Gives the worst distance of two pads, the angle and the middle"""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    turned = [(name, x * c - y * s, x * s + y * c) for name, x, y in part]
    names = {p[0] for p in ours}
    pairs = [(a, b) for a in turned for b in ours if a[0] == b[0]]
    x, y = (sum(b[i] - a[i] for a, b in pairs) / len(pairs) for i in (1, 2))
    worst = max(min(math.hypot(a[1] + x - b[1], a[2] + y - b[2]) for b in ours if b[0] == a[0] or a[0] not in names) for a in turned)
    return worst, angle, x, y


def positions(board, path, refs):
    """The middle and the angle of every part the way JLCPCB wants them"""
    library = {}
    for line in JLC_PADS.strip().splitlines():
        number, *pads = line.split()
        library[number] = [(name, *map(float, place.split(','))) for name, place in zip(pads[::2], pads[1::2])]
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
        for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
            ref = fp.GetReference()
            if ref in refs:
                number = sch.s.parts[ref][2]['LCSC']
                ours = [(p.GetNumber(), pcbnew.ToMM(p.GetPosition().x), -pcbnew.ToMM(p.GetPosition().y)) for p in fp.Pads()]
                worst, angle, x, y = min(lay(library[number], ours, angle) for angle in (0, 90, 180, 270))
                if worst > 0.4:
                    sys.exit(f'{ref}: the pads of {number} are {worst:.2f} mm from ours')
                w.writerow([ref, f'{x:.3f}', f'{y:.3f}', angle, 'Top'])


def main():
    board = Board(os.path.join(OUT, sch.NAME + '.net'))
    odd = {r for r in sch.s.parts if r[0] != '#'} ^ set(PLACE)
    if odd:
        sys.exit(f'without a place or without a part: {sorted(odd)}')
    board.rules()
    for ref, places in PLACE.items():
        board.part(ref, *places)
    board.outline()
    board.copper()
    board.texts()
    print(*board.unreadable(), sep='\n')
    pcb = os.path.join(OUT, sch.NAME + '.kicad_pcb')
    pcbnew.SaveBoard(pcb, board.b)
    steady(pcb)  # the filler rounds differently in a different order
    filled = pcbnew.LoadBoard(pcb)  # and crashes on a board that has never been loaded
    pcbnew.ZONE_FILLER(filled).Fill(filled.Zones())
    pcbnew.SaveBoard(pcb, filled)
    steady(pcb)
    done = pcbnew.LoadBoard(pcb)
    with tempfile.TemporaryDirectory() as d:
        pcbnew.WriteDRCReport(done, os.path.join(d, 'drc.txt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
        text = open(os.path.join(d, 'drc.txt'), encoding='utf-8').read()
    found = [line for line in text.splitlines() if line[:1] == '[' and not line.startswith('[lib_footprint')]
    unconnected = int(re.search(r'(\d+) unconnected pads', text)[1])
    print(f'DRC: {len(found)} violations, {unconnected} unconnected pads', *found, sep='\n')
    if found or unconnected:
        sys.exit(1)
    jlc = os.path.join(OUT, 'jlc')
    os.makedirs(jlc, exist_ok=True)
    gerbers(pcb, os.path.join(jlc, 'gerbers.zip'))
    for name, refs in sch.ORDERS.items():
        positions(done, os.path.join(jlc, f'cpl_{name}.csv'), refs)


if __name__ == '__main__':
    main()
