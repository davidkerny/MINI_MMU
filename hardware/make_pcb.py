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
    # top edge: the printer
    'J1': ((12.5, 4.6, 0), None), 'J11': ((12.32, 16.4, 90), None), 'J7': ((40.9, 4.6, 90), None), 'J8': ((40.9, 16.4, 90), None),
    'JP3': ((49.7, 16.4, 0), None), 'J10': ((69.5, 5.5, 180), None),
    # right edge: the 24 V adapter, then the fuse and the protection
    'J2': ((70.5, 21, 180), None), 'F1': ((65.5, 18, 270), None), 'TP4': ((63.4, 27, 0), None), 'D1': ((69.5, 28.7, 270), (72, 28.1, 90)),
    'Q4': ((65.5, 30.2, 90), (68.2, 32.8, 0)), 'Q7': ((61.3, 30.2, 90), (58.9, 29.4, 0)),
    'R10': ((65.6, 33.6, 180), (66.5, 35.5, 0)), 'R11': ((59.4, 33.6, 180), (56.4, 33.6, 0)),
    'R7': ((69.4, 35.4, 270), (70.95, 35.4, 90)), 'D2': ((69.4, 39.6, 90), None),
    # bottom edge: the MMU
    'J3': ((21.16, 49.5, 270), None), 'J5': ((33.5, 44, 0), None), 'J4': ((50.5, 48.5, 0), None),
    'TP1': ((15.2, 52.6, 0), None), 'TP2': ((25.4, 52.6, 0), None), 'TP3': ((36.6, 52.6, 0), None),
    # level shifter: one column for every signal
    'R1': ((12.55, 20.9, 270), (14.2, 20.9, 90)), 'Q1': ((13.5, 25.84, 270), (15.3, 27.3, 0)), 'R4': ((13.5, 30.3, 90), (15.1, 30.3, 90)),
    'R2': ((17.55, 20.9, 270), (19.2, 20.9, 90)), 'Q2': ((18.5, 25.84, 270), (20.3, 27.3, 0)), 'R6': ((18.5, 30.3, 270), (16.9, 30.3, 90)),
    'R5': ((20.9, 30.3, 90), (22.5, 30.3, 90)),
    'R3': ((22.55, 20.9, 270), (24.2, 20.9, 90)), 'Q3': ((23.5, 25.84, 270), (25.3, 27.9, 0)), 'JP2': ((28.5, 26.65, 90), None), 'R16': ((28.5, 23.1, 90), (30.1, 23.1, 90)),
    # 5 V: the source and the light, then the place for the converter
    'R17': ((36.4, 20.2, 0), (32.9, 20.2, 0)), 'R18': ((36.4, 22.9, 180), (32.9, 22.9, 0)), 'R8': ((29.9, 30.6, 180), (26.7, 30.6, 0)), 'D3': ((29.9, 32.9, 180), (26.7, 32.9, 0)),
    'U1': ((51, 32, 270), None), 'L1': ((47.3, 24, 180), (44.8, 24, 0)), 'D5': ((51.9, 24.4, 90), (51.9, 20.3, 0)),
    'C1': ((59.2, 25.25, 90), (59.2, 19.9, 0)), 'C2': ((37.6, 28.35, 270), (41.8, 31.4, 0)), 'C3': ((54.7, 27.6, 90), (54.6, 24.9, 0)),
    # extras on PB5
    'J6': ((3.4, 22, 0), (3.4, 19.8, 0)), 'R12': ((7.55, 20.9, 270), (9.2, 20.9, 90)), 'Q5': ((8.5, 25.84, 270), (10.3, 27.3, 0)),
    'R13': ((8.5, 30.3, 90), (10.05, 30.3, 90)),
    'J12': ((80.4, 33, 0), (82.8, 34.3, 90)), 'D4': ((76.8, 33.6, 270), (74.4, 33.6, 90)), 'Q6': ((75, 39.2, 0), (78, 40.4, 0)),
    'R14': ((71.6, 40, 270), (71.6, 42.6, 0)), 'R15': ((75, 42.9, 0), (75, 44.6, 0)),
    'H1': ((4, 4, 0), None), 'H2': ((W - 4, 4, 0), None), 'H3': ((4, H - 4, 0), None), 'H4': ((W - 4, H - 4, 0), None),
}
# net, layer (F = top, B = bottom), width, points: pad or x,y; * = via. A slanted stretch goes straight first, then at 45 degrees.
ROUTES = '''
/PE0 F .3 J1.1 J11.1
/PE0 B .3 J11.1 12.55,23.33*
/PE0 F .3 R1.2 Q1.2
/PB6_TX F .3 J1.3 J11.3
/PB6_TX B .3 J11.3 17.55,23.33*
/PB6_TX F .3 R2.2 Q2.2
/PB7_RX F .3 J1.4 J11.4
/PB7_RX B .3 J11.4 22.55,23.33*
/PB7_RX F .3 R3.2 Q3.2
/PB5 B .3 J1.2 J11.2
/PB5 B .3 14.86,10.4 8.4,10.4 7.55,11.25 7.55,23.33*
/PB5 F .3 R12.2 Q5.2
/PB5 B .3 14.86,11.8 78,11.8 79.5,13.3 79.5,27.2 71.6,35.1 71.6,37*
/PB5 F .3 71.6,37 R14.1
/+3V3 F .5 J1.7 J11.7 J11.8 J1.8
/+3V3 B .5 J11.7 27.56,19.9*
/+3V3 F .5 27.56,19.9 R12.1
/+3V3 F .3 9.45,19.9 Q5.1
/+3V3 F .3 14.45,19.9 Q1.1
/+3V3 F .3 19.45,19.9 Q2.1
/+3V3 F .3 24.45,19.9 Q3.1
/+3V3 F .5 27.56,19.9 R16.2
/VIO F .3 R16.1 JP2.2 26.9,26 26.9,27.2*
/VIO B .3 26.9,27.2 21.1,33 20.9,33* 13.5,33* 8.5,33*
/VIO F .3 20.9,33 R5.1
/VIO F .3 13.5,33 R4.1
/VIO F .3 8.5,33 R13.1
/MMU_RESET F .3 Q1.3 R4.2 11,31.8 J3.5
/MMU_RESET B .3 J3.5 12.4,50.9 32.75,50.9*
/MMU_RESET F .3 32.75,50.9 J5.6
Q2.3 F .3 Q2.3 R6.1 R5.2
/MMU_RX F .3 R6.2 J3.2
/MMU_RX F .3 18.5,37 28.6,37 29.75,38.15 J5.1
/MMU_TX F .3 Q3.3 23.5,32.5* 23.5,33.8 24.7,35 29.9,35 31.25,36.35 J5.3
/MMU_TX B .3 23.5,32.5 16.08,39.92 J3.3
J5.2 F .3 J5.2 24.9,48.7 22.4,51.2 16.6,51.2 TP1.1
J5.4 F .3 J5.4 31.25,50.8 29.45,52.6 TP2.1
J5.8 F .3 J5.8 34.25,50.9 35.95,52.6 TP3.1
/+5V_BUDDY F .8 J7.1 J8.1 R17.2
U1.2 F 1 L1.1 D5.1
/+5V_OWN F 1 L1.2 38,24 R18.1
/+5V_OWN F 1 38,24 C2.1
/+5V_OWN F .3 U1.3 50.365,32 43,32 39.35,28.35 C2.1
+5V F .6 R17.1 R18.2
+5V F .6 35.4,21.5 32.75,21.5 32.75,34.4* J5.5
+5V F .6 32.75,27.3 JP2.1
+5V F .6 32.75,30.6 R8.1
+5V F .6 32.75,21.5 32.75,20.3 30.45,18 4.4,18 3.4,19 J6.1
+5V B .6 32.75,34.4 21.16,45.99 J3.1
R8.2 F .3 R8.2 D3.2
/IO_5V F .3 R13.2 Q5.3 5.638,26.778 J6.2
/SENSOR F .3 J7.2 J8.2
/SENSOR_GND F .6 J7.3 J8.3 JP3.1
Q4.1 F .3 Q4.1 R10.2 64.6,35.4*
Q4.1 B .3 64.6,35.4 60.4,35.4*
Q4.1 F .3 60.4,35.4 R11.1 Q7.1
GND F .6 R11.2 58.4,35.4*
R7.2 F .3 R7.2 D2.2
Q6.1 F .3 Q6.1 72.9,38.25 72.9,41 R14.2
Q6.1 F .3 72.9,41 74,42.1 R15.1
/OUT F 1 Q6.3 D4.2
/OUT F 1 D4.2 J12.2
'''
# Copper areas on the top: net, corners. GND fills the rest of both sides.
AREAS = '''
/24V_IN 64.3,1 75,1 75,11.5 73,14.4 73,17.8 73,24.4 67.8,24.4 67.8,20.8 66.6,19.6 63.9,19.6 63.9,15.8 64.3,14
F1.2 63.9,21.4 67.2,21.4 67.2,25.2 71.2,25.2 71.2,28 67.4,28 66.7,28.7 66.7,30.1 60.1,30.1 60.1,29.3 61,28.4 62.1,28.4 62.1,25.6 63.9,25.6
+24V 52.45,28.1 57.8,28.1 57.8,24.3 60.4,24.3 60.4,27.9 59.7,28.6 59.7,30.45 68.4,30.45 68.8,30.8 72.2,30.8 72.8,30.2 82.6,30.2 82.6,34.2 75.7,34.2 75.2,33.7 70.9,33.7 70.9,35.2 69.8,35.2 57.6,47.4 57.6,53.4 44.9,53.4 44.9,51.3 34.9,51.3 34.9,46.4 44.2,46.4 44.2,38.6 45.2,37.6 53.6,37.6 54.3,36.9 54.3,31 52.45,31
U1.2 45.9,22.6 48.4,22.6 50.7,24.9 52.95,24.9 52.95,27.6 52.1,27.75 52.1,30.4 51.1,30.4 51.1,28.6 48,25.5 45.9,25.5
'''
GND_VIAS = '52,17.6 34.2,32.6 30.9,34.6 71.2,30 72.2,30 77.4,42.9 77.8,39.2 69.4,42.2 34.25,41.4 35.75,41.4 37.25,41.4 39.8,40.4 24,41.4 49.2,9.6 53.6,19.2 54.4,21.6 56.2,20.4 26.3,29 6,14 81.5,14 78,46 6,42 21,52.9 43.4,52.6 47.4,29.6 49.1,36.5 50.4,36.5 51.6,36.5 52.9,36.5 41.6,36.6 73,51 59,52.6'
FULL_PADS = 'Q4.2 Q4.3 Q7.2 Q7.3 D1.1 D1.2 U1.1 U1.2'  # the pulse and the whole current go through them: no thermal relief

# Texts on the board: side, x, y, angle, size, side of the text where x,y is (l, c, r), text
TEXTS = '''
F 12 1.25 0 1 l J1  TO J23 OF THE BUDDY BOARD
F 12.41 14.7 90 1 l PE0 RST
F 14.93 14.7 90 1 l PB5
F 17.45 14.7 90 1 l PB6 TX
F 19.97 14.7 90 1 l PB7 RX
F 22.49 14.7 90 1 l NC
F 25.01 14.7 90 1 l NC
F 27.53 14.7 90 1 l 3V3
F 30.05 14.7 90 1 l 3V3
F 32.57 14.7 90 1 l GND
F 35.09 14.7 90 1 l GND
F 11 18.6 0 1 l J11  SAME PINS
F 43.44 7.2 0 1 c J7 BUDDY J9
F 40.9 10.3 90 1 c +5V
F 43.44 10.3 90 1 c SIG
F 45.98 10.3 90 1 c GND
F 42.8 13.6 0 1 c J8 SENSOR
F 51.9 13.6 0 1 c JP3 GND
F 69.5 12 0 1.2 c +24V
F 55.5 12 0 1.2 c GND
F 62.5 4.8 0 1 c J10
F 62.5 6.4 0 1 c M4
F 64 13.8 0 1 c 2A FUSE AT PRINTER
F 57.6 16.2 0 1 c J2 OR J10
F 57.6 17.6 0 1 c NEVER BOTH
F 78.5 10.4 0 1.2 c J2 24V
F 78.5 12.2 0 1 c CENTER +
F 68.2 20.6 90 1 c F1 1.35A
F 36.4 18.65 0 1 c J7 5V
F 36.4 24.7 0 1 c U1 5V
F 48.4 34.2 0 1 r U1 5V BUCK
F 64.8 27 0 1 l TP4
F 30 26 0 1 l JP2
F 30 27.4 0 1 l 5V IO
F 26.7 34.3 0 1 c 5V
F 67.5 40.2 90 1 c D2 24V
F 4.7 21.6 0 1 l 5V
F 4.7 24.54 0 1 l IO
F 4.7 28 0 1 l GND
F 80.9 30.4 0 1 c +24V
F 80.4 38.2 0 1 c OUT
F 14 36 0 1.5 c Převaděč spojitosti
F 14 38.4 0 1 c MMU3 FOR PRUSA MINI  rev D
F 16 40.6 0 1 c J3 MMU, MK3 CABLE
F 11 47.7 90 1 l RESET
F 13.54 47.7 90 1 l GND
F 16.08 47.7 90 1 l MMU TX
F 18.62 47.7 90 1 l MMU RX
F 21.16 47.7 90 1 l +5V
F 29.75 37.6 90 1 l RX
F 31.25 37.6 90 1 l TX
F 32.75 37.6 90 1 l 5V
F 34.25 37.6 90 1 l GND
F 35.75 37.6 90 1 l GND
F 37.25 37.6 90 1 l GND
F 42.2 46.4 90 1 c J5 MK4 CABLE
F 32.75 50.9 0 1 c RST
F 36.5 50.9 0 1 c 24V
F 16.4 52.6 0 1 l TP1 485-
F 26.6 52.6 0 1 l TP2 485+
F 37.8 52.6 0 1 l TP3 FLT
F 50.5 42.2 0 1.2 c +24V
F 64.5 42.2 0 1.2 c GND
F 57.5 40.4 0 1 c J4 MMU, MK3 CABLE
F 57.5 48.5 0 1 c M4
B 36.2 20.5 0 1.5 l Převaděč spojitosti  rev D
B 36.2 22.6 0 1 l github.com/davidkerny/MINI_MMU
B 36.2 24.8 0 1 l J1 J11  1 PE0 RST  2 PB5  3 PB6 TX
B 36.2 26.4 0 1 l 4 PB7 RX  7,8 3.3V 50mA  9,10 GND
B 36.2 28 0 1 l 5,6 EMPTY: EEPROM OF THE PRINTER
B 36.2 30 0 1 l J3  1 +5V  2 MMU RX  3 MMU TX
B 36.2 31.6 0 1 l 4 GND  5 RESET
B 36.2 33.8 0 1 l J5  1 MMU RX  3 MMU TX  5 +5V
B 36.2 35.4 0 1 l 6 RESET  7,9,11 GND  10,12 +24V
B 36.2 37 0 1 l 2 RS485-  4 RS485+  8 AC FAULT
B 36.2 39 0 1 l 5V FROM  R17 J7  OR  R18 U1
B 36.2 40.6 0 1 l JP2 IO 5V  3.3V: CUT IT, FIT R16
B 36.2 42.2 0 1 l JP3 JOINS GND OF THE SENSOR
B 36.2 44.6 0 1.2 l ONE 24V SOURCE ONLY: J2 OR J10
B 36.2 46.4 0 1 l J10: 2A FUSE AT THE PRINTER END
B 69.5 12.2 0 1.2 c +24V
B 55.5 12.2 0 1.2 c GND
B 62.5 13.9 0 1 c J10: NO REVERSE PROTECTION
B 50.5 42.2 0 1.2 c +24V
B 64.5 42.2 0 1.2 c GND
B 76 28.7 0 1 l OWN 5V: U1 L1 D5 C1 C2 C3,
B 76 31 0 1 l R18 AND NOT R17
B 76 32.9 0 1 l FOR LATER, ON PB5:
B 76 34.4 0 1 l J6 Q5 R12 R13: 5V IO
B 76 36.3 0 1 l J12 Q6 R14 R15 D4:
B 76 37.9 0 1 l 0.5A SWITCH
B 76 39.4 0 1 l J6 OR J12, NOT BOTH
'''

# Parts in the library of JLCPCB, 2026-12-24: LCSC number, then name and place of every pad in mm from the middle of the part, y up. Pad 1 of a diode is
# the cathode, as in KiCad. Many parts lie there differently than in KiCad and KiCad does not show it, so the placement file is computed from this.
JLC_PADS = '''
C2297  1 -1.05,0  2 1.05,0
C8885  1 -11.25,0  2 -8.75,0  3 -6.25,0  4 -3.75,0  5 -1.25,0  6 1.25,0  7 3.75,0  8 6.25,0  9 8.75,0  10 11.25,0
C17414  1 -1,0  2 1,0
C17477  1 -1,0  2 1,0
C17513  1 -1,0  2 1,0
C17633  1 -1,0  2 1,0
C17673  1 -1,0  2 1,0
C49257  1 -2.54,0  2 0,0  3 2.54,0
C28323  1 -1,0  2 1,0
C61063  1 -1.91,-2.71  2 -0.64,-2.71  3 0.64,-2.71  4 1.91,-2.71  5 1.91,2.71  6 0.64,2.71  7 -0.64,2.71  8 -1.91,2.71
C84256  1 -1.1,0  2 1.1,0
C369101  1 -2.54,0  2 2.54,0
C400315  1 -2.5,0  2 2.5,0
C492404  1 -5.08,0  2 -2.54,0  3 0,0  4 2.54,0  5 5.08,0
C563952  1 3.75,-4.7  2 3.75,4.7  3 2.25,-4.7  4 2.25,4.7  5 0.75,-4.7  6 0.75,4.7  7 -0.75,-4.7  8 -0.75,4.7  9 -2.25,-4.7  10 -2.25,4.7  11 -3.75,-4.7  12 -3.75,4.7  13 -6.28,1.1  14 6.28,1.1
C3010533  1 -2.35,3.15  2 -2.35,-3.15  3 2.35,0.1
C6718396  1 -1.25,0  2 1.25,0
C7420339  1 1,-0.95  2 1,0.95  3 -1,0
C7420367  1 2.15,0  2 -2.15,0
C7420348  1 1,-0.95  2 1,0.95  3 -1,0
C7420349  1 1,-0.95  2 1,0.95  3 -1,0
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
        if dnp:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        for p in fp.Pads():
            net = self.of_pad.get((ref, p.GetNumber()))
            if net:
                p.SetNet(net)
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                p.SetLocalClearance(mm(1.95))  # no copper under the head of the screw
            if name.startswith('Terminal_2xM4'):
                p.SetLocalClearance(mm(1)), p.SetThermalGap(mm(0.5)), p.SetThermalSpokeWidth(mm(2))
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
        net, last = self.net(name), None
        for p in points:
            x, y = here = self.point(p.rstrip('*'))
            if last:
                dx, dy = x - last[0], y - last[1]
                k = min(abs(dx), abs(dy))
                if k > 0.0005 and abs(abs(dx) - abs(dy)) > 0.0005:
                    knee = (round(x - (k if dx > 0 else -k), 3), round(y - (k if dy > 0 else -k), 3))
                    self.track(net, F if layer == 'F' else B, float(width), last, knee)
                    last = knee
                self.track(net, F if layer == 'F' else B, float(width), last, here)
            if p[-1] == '*':
                self.via(net, x, y)
            last = here

    def area(self, net, layer, corners, priority, clearance):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer), z.SetNet(net), z.SetAssignedPriority(priority), z.SetLocalClearance(mm(clearance)), z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL), z.SetThermalReliefGap(mm(0.3)), z.SetThermalReliefSpokeWidth(mm(0.6))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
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
            side, x, y, angle, size, align, text = line.split(maxsplit=6)
            t = pcbnew.PCB_TEXT(self.b)
            t.SetText(text), t.SetPosition(at(float(x), float(y))), t.SetTextAngleDegrees(float(angle))
            t.SetLayer(pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS), t.SetMirrored(side == 'B')
            t.SetTextSize(pcbnew.VECTOR2I(mm(float(size)), mm(float(size)))), t.SetTextThickness(mm(max(0.15, float(size) * 0.16)))
            t.SetHorizJustify({'l': pcbnew.GR_TEXT_H_ALIGN_LEFT, 'c': pcbnew.GR_TEXT_H_ALIGN_CENTER, 'r': pcbnew.GR_TEXT_H_ALIGN_RIGHT}[align])
            self.b.Add(t)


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
