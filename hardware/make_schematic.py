#!/usr/bin/env python3
"""Writes the schematic of Převaděč spojitosti, the adapter MINI <-> MMU3 (KiCad 7), and checks its netlist.

usage: make_schematic.py [output directory]     (needs KiCad 7 with its symbol libraries)
"""
import csv
import os
import subprocess
import sys

from kisch import Sheet, children, parse

NAME = 'prevadec_spojitosti'
R0805 = 'Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder'
LED0805 = 'LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder'
SOT23, HEADER = 'Package_TO_SOT_SMD:SOT-23', 'Connector_PinHeader_2.54mm:PinHeader_1x{:02}_P2.54mm_Vertical'
TERMINAL = 'MINI_MMU:Terminal_WJ126V-5.0_1x02_P5.00mm'
JUMPER3 = 'Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm'
JUMPER2 = 'Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm'
TESTPOINT = 'TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm'

DATE = '2026-12-24'
s = Sheet(NAME, 'Převaděč spojitosti: Buddy J23 to MMU3', 'B', DATE,
          ('Level shifter and 24 V input for the MMU3 on the Original Prusa MINI',
           'Untested on real hardware. Read hardware/README.md before powering anything up.',
           'https://github.com/davidkerny/MINI_MMU'))

# JLCPCB / LCSC number -> what it is. Value, package and stock checked on 2026-12-24
PARTS = {
    'C17414': 'UNI-ROYAL 0805W8F1002T5E',
    'C17513': 'UNI-ROYAL 0805W8F1001T5E',
    'C17633': 'UNI-ROYAL 0805W8F3302T5E',
    'C17673': 'UNI-ROYAL 0805W8F4701T5E',
    'C2297': 'KENTO KT-0805G',
    'C84256': 'NATIONSTAR NCD0805R1',
    'C7420339': 'R+O BSS138',
    'C7420349': 'R+O HL3401A',
    'C19077516': 'R+O SMF26CA',
    'C369101': 'Jinrui JK30-135',
    'C8885': 'BOOMELE XH-10A',
    'C3010533': 'HCTL HC-DC-005-2.0T',
    'C492404': 'XFCN PZ254V-11-05P',
    'C49257': 'BOOMELE 2.54-1*3P',
    'C8404': 'Kangnex WJ126V-5.0-02P-14-00A',
    'C563952': 'Molex 503154-1290',
    # options
    'C19188491': 'EVISUN K7805-500R3',
    'C2760864': 'KNSCHA 47uF 50V 6.3x11 mm',
    'C5672': 'Samsung CL31A226KPHNNNE',
    'C7420348': 'R+O HL3400A',
    'C8598': 'CJ B5819W SL',
    'C492409': 'XFCN PZ254V-11-10P',
    'C492401': 'XFCN PZ254V-11-02P',
}


def part(lcsc):
    return {'LCSC': lcsc, 'MPN': PARTS[lcsc]}


def resistor(ref, value, x, y, horizontal=False, dnp=False):
    lcsc = {'10k': 'C17414', '1k': 'C17513', '33k': 'C17633', '4k7': 'C17673'}[value]
    s.place('Device:R', ref, value, x, y, 90 if horizontal else 0, footprint=R0805, dnp=dnp, **part(lcsc),
            ref_at=(0, -2.286) if horizontal else (1.778, -1.016), value_at=(0, 2.286) if horizontal else (1.778, 1.016),
            justify='center' if horizontal else 'left')


def header(ref, pins, value, x, y, lcsc, **options):
    s.place(f'Connector_Generic:Conn_01x{pins:02}', ref, value, x, y, footprint=HEADER.format(pins), **part(lcsc),
            **{'ref_at': (2.54, -1.27), 'value_at': (2.54, 1.27), **options})


def led(ref, value, x, y, lcsc):
    """Anode up"""
    s.place('Device:LED', ref, value, x, y, 90, footprint=LED0805, **part(lcsc), ref_at=(2.54, -1.27), value_at=(2.54, 1.27), justify='right')


def testpoint(ref, value, x, y, angle=0):
    s.place('Connector:TestPoint', ref, value, x, y, angle, footprint=TESTPOINT, ref_at=(4.572, 0) if angle else (1.524, -2.54), hide=('value',))


def stub(ref, pin, net, length=5.08, left=False):
    """Short wire with a net name"""
    x, y = s.pin(ref, pin)
    end = (round(x + (-length if left else length), 4), y)
    s.wire((x, y), end)
    s.label(net, end, 180 if left else 0)


def ground(ref, pin, dx=0.0, dy=0.0):
    x, y = s.pin(ref, pin)
    s.wire((x, y), (x + dx, y), (x + dx, y + dy))
    s.power('GND', (x + dx, y + dy))


def shifter(number, x, y, printer_net, r_printer, r_mmu=None, pull_up='4k7', left=17.78, right=15.24, dnp=False):
    """One transistor of the level shifter: gate at 3.3 V of the printer, source to the printer, drain to the MMU. Returns the drain"""
    s.place('Transistor_FET:BSS138', number, 'BSS138', x, y - 2.54, 270, footprint=SOT23, dnp=dnp, **part('C7420339'),
            ref_at=(0, 5.334), value_at=(0, 7.62), justify='center')
    source, drain, gate = s.pin(number, 2), s.pin(number, 3), s.pin(number, 1)
    left, right, top = x - left, x + right, y - 10.16
    resistor(r_printer, '10k', left, y - 6.35, dnp=dnp)
    s.wire((left - 5.08, y), source)
    s.label(printer_net, (left - 5.08, y), 180)
    s.wire((left, y - 2.54), (left, y))
    s.junction((left, y))
    s.wire((left, top), (gate[0], top), gate)
    s.label('+3V3', (left, top), 180)
    if r_mmu:
        resistor(r_mmu, pull_up, right, y - 6.35, dnp=dnp)
        s.label('VIO', (right, top), 0)
        s.wire((right, y - 2.54), (right, y))
        s.junction((right, y))
    return drain


# --- Printer -----------------------------------------------------------------------------------------------------
s.box(12.7, 15.24, 88.9, 113.03)
s.text('1  PRINTER: Buddy board', (14, 16.6), 1.8, True)
s.place('Connector_Generic:Conn_01x10', 'J1', 'BUDDY J23, cable 1:1', 40.64, 40.64, footprint='MINI_MMU:XH-10A_1x10_P2.50mm_Vertical',
        ref_at=(-1.27, -16.51), value_at=(-1.27, -14.224), **part('C8885'))
header('J11', 10, 'the same, 2.54 mm', 78.74, 40.64, 'C492409', dnp=True, ref_at=(-12.7, -16.51), value_at=(-12.7, -14.224))
for ref in ('J1', 'J11'):
    for pin, net in ((1, 'PE0'), (2, 'PB5'), (3, 'PB6_TX'), (4, 'PB7_RX'), (7, '+3V3')):
        stub(ref, pin, net, 7.62, True)
    s.no_connect(s.pin(ref, 5), s.pin(ref, 6))
    x, y = s.pin(ref, 8)
    s.wire((x, y), (x - 2.54, y), (x - 2.54, y - 2.54))
    s.junction((x - 2.54, y - 2.54))
    x, y = s.pin(ref, 10)
    s.wire(s.pin(ref, 9), (x - 2.54, y - 2.54), (x - 2.54, y))
    s.wire((x, y), (x - 2.54, y), (x - 2.54, y + 1.27))
    s.junction((x - 2.54, y))
    s.power('GND', (x - 2.54, y + 1.27))
s.text('J1 is JST XH 2.5 mm, J23 is Molex MicroClasp 2.0 mm (plug 51382-1000).\n'
       'Pins 5 and 6 are the I2C bus of the printer EEPROM. NEVER connect them.\n'
       'Pins 7 and 8 are one 3.3 V output, 50 mA at most. The adapter takes 1 mA.\n'
       'R83 on the Buddy board (between pins 3 and 4) must not be fitted.', (14, 62.23), 1.1)
for ref, value, y in (('J7', '5 V: cable to J9 of the Buddy', 82.55), ('J8', 'filament sensor', 97.79)):
    header(ref, 3, value, 45.72, y, 'C49257')
    for pin, net in ((1, '+5V_BUDDY'), (2, 'SENSOR'), (3, 'SENSOR_GND')):
        stub(ref, pin, net, 7.62, True)
s.place('Jumper:SolderJumper_2_Open', 'JP3', 'join the grounds', 76.2, 90.17, footprint=JUMPER2, ref_at=(0, 2.54), value_at=(-1.27, 4.826), justify='center')
stub('JP3', 1, 'SENSOR_GND', 2.54, True)
ground('JP3', 2, 2.54, 6.35)
s.text('The sensor just goes through the board, only its 5 V is borrowed. 300 mA at most.', (14, 107.95), 1.1)
for i in range(4):
    s.place('Mechanical:MountingHole', f'H{i + 1}', 'M3', 55.88 + 5.08 * i, 102.87, footprint='MountingHole:MountingHole_3.2mm_M3', hide=('value',),
            ref_at=(0, 2.54), justify='center')

# --- Level shifter -----------------------------------------------------------------------------------------------
s.box(91.44, 15.24, 187.96, 113.03)
s.text('2  LEVEL SHIFTER: either side may be without power', (92.74, 16.6), 1.8, True)
for number, y, net, refs, mmu in (('Q1', 38.1, 'PE0', ('R1', 'R4'), 'MMU_RESET'), ('Q2', 63.5, 'PB6_TX', ('R2', 'R5'), 'MMU_RX'), ('Q3', 88.9, 'PB7_RX', ('R3',), 'MMU_TX')):
    drain = shifter(number, 134.62, y, net, *refs)
    if number == 'Q2':
        resistor('R6', '1k', 160.02, y, True)
        s.wire(drain, s.pin('R6', 1))
        s.wire(s.pin('R6', 2), (168.91, y))
    else:
        s.wire(drain, (168.91, y))
    s.label(mmu, (168.91, y), 0)
s.place('Jumper:SolderJumper_3_Bridged12', 'JP2', 'level of the MMU side', 167.64, 74.93, footprint=JUMPER3, ref_at=(0, -2.794), value_at=(1.27, 9.144), justify='center')
x, y = s.pin('JP2', 1)
s.wire((x, y), (x - 2.54, y), (x - 2.54, y - 1.27))
s.power('+5V', (x - 2.54, y - 1.27))
stub('JP2', 3, '+3V3', 2.54)
x, y = s.pin('JP2', 2)
s.wire((x, y), (x, y + 2.54))
s.label('VIO', (x, y + 2.54), 0)
s.text('Printer off: the transistors are closed, no 5 V gets to its processor.\n'
       'MMU off: R6 keeps the current into the dead chip at 2 mA.\n'
       'RESET needs the whole step from 5 V to 0 V, the input of the MMU goes through a capacitor.\n'
       'JP2 at 3.3 V is for other projects, the MMU wants 5 V.', (92.74, 102.87), 1.1)

# --- MMU ---------------------------------------------------------------------------------------------------------
s.box(190.5, 15.24, 284.48, 113.03)
s.text('3  MMU3: use the MK4 cable OR the MK3 cable', (191.8, 16.6), 1.8, True)
s.place('Connector_Generic_MountingPin:Conn_02x06_Odd_Even_MountingPin', 'J5', 'MMU, MK4 cable', 233.68, 36.83, footprint='MINI_MMU:Molex_CLIK-Mate_503154-1290',
        ref_at=(-1.27, -10.16), value_at=(-1.27, -7.874), **part('C563952'))
stub('J5', 1, 'MMU_RX', 7.62, True)
stub('J5', 3, 'MMU_TX', 7.62, True)
for i, pin in enumerate((2, 4, 8)):
    x, y = s.pin('J5', pin)
    s.wire((x, y), (x + 2.54, y))
    testpoint(f'TP{i + 1}', f'J5 pin {pin}', x + 2.54, y, 270)
stub('J5', 6, 'MMU_RESET', 15.24)
x, y = s.pin('J5', 5)
s.wire((x, y), (x - 22.86, y))
s.power('+5V', (x - 22.86, y))
x7, y7 = s.pin('J5', 7)
x11, y11 = s.pin('J5', 11)
s.wire((x7, y7), (x7 - 2.54, y7), (x7 - 2.54, y11), (x7 - 2.54, y11 + 1.27))
s.wire(s.pin('J5', 9), (x7 - 2.54, s.pin('J5', 9)[1]))
s.wire((x11, y11), (x7 - 2.54, y11))
s.junction((x7 - 2.54, s.pin('J5', 9)[1]), (x7 - 2.54, y11))
s.power('GND', (x7 - 2.54, y11 + 1.27))
s.power('GND', s.pin('J5', 'MP'))
x, y = s.pin('J5', 10)
x12, y12 = s.pin('J5', 12)
s.wire((x, y), (x + 33.02, y), (x + 33.02, y - 3.81))
s.wire((x12, y12), (x12 + 33.02, y12), (x12 + 33.02, y))
s.junction((x + 33.02, y))
s.power('+24V', (x + 33.02, y - 3.81))
s.text('Molex CLIK-Mate 503154-1290, the same connector and pinout as J6 (MMU) of the xBuddy.\n'
       'Pins 2, 4 (RS485) and 8 (AC fault) are not used by the MMU3, they end in test points.', (191.8, 57.15), 1.1)
header('J3', 5, 'MMU signals, MK3 cable', 233.68, 73.66, 'C492404')
x, y = s.pin('J3', 1)
s.wire((x, y), (x - 22.86, y))
s.power('+5V', (x - 22.86, y))
stub('J3', 2, 'MMU_RX', 7.62, True)
stub('J3', 3, 'MMU_TX', 7.62, True)
x, y = s.pin('J3', 4)
s.wire((x, y), (x - 22.86, y))
s.power('GND', (x - 22.86, y))
stub('J3', 5, 'MMU_RESET', 7.62, True)
s.text('Dupont 1x5, the same order as on the MMU board (P1) and as the outer row of P3 on the Einsy:\n'
       '+5V, RX of the MMU, TX of the MMU, GND, RESET', (191.8, 83.82), 1.1)
s.place('Connector:Screw_Terminal_01x02', 'J4', 'MMU 24 V, MK3 cable', 233.68, 96.52, footprint=TERMINAL, **part('C8404'), ref_at=(2.54, 0), value_at=(2.54, 2.54))
x, y = s.pin('J4', 1)
s.wire((x, y), (x - 7.62, y))
s.power('+24V', (x - 7.62, y))
ground('J4', 2, -7.62, 2.54)
s.text('The two power wires of the MMU: red to pin 1, black to pin 2', (191.8, 109.22), 1.1)

# --- Power -------------------------------------------------------------------------------------------------------
s.box(12.7, 115.57, 284.48, 163.83)
s.text('4  24 V INPUT: jack 5.5/2.1 mm (plus in the middle) OR two wires from the Buddy board, never both', (14, 116.9), 1.8, True)
RAIL, RAIL5, BOTTOM = 133.35, 128.27, 154.94
s.place('Connector:Barrel_Jack_Switch', 'J2', '24 V 2 A adapter', 25.4, RAIL + 2.54, footprint='MINI_MMU:BarrelJack_DC-005',
        **part('C3010533'), ref_at=(-5.08, -9.652), value_at=(-5.08, -7.366))
s.wire(s.pin('J2', 3), (35.56, s.pin('J2', 3)[1]), (35.56, 140.97))
s.wire(s.pin('J2', 2), (35.56, s.pin('J2', 2)[1]))
s.junction((35.56, s.pin('J2', 2)[1]))
s.power('GND', (35.56, 140.97))
s.place('Connector:Screw_Terminal_01x02', 'J10', 'wires from the Buddy', 25.4, 152.4, 180, dnp=True, footprint=TERMINAL,
        ref_at=(-10.16, -1.27), value_at=(-10.16, 5.08), justify='right', **part('C8404'))
stub('J10', 1, '24V_IN', 2.54)
x, y = s.pin('J10', 2)
s.wire((x, y), (x + 15.24, y), (x + 15.24, y + 2.54))
s.power('GND', (x + 15.24, y + 2.54))
s.place('Device:Polyfuse', 'F1', '1.35A 30V', 48.26, RAIL, 90, footprint='MINI_MMU:PTC_Radial_9.2x3.0mm_P5.10mm', **part('C369101'),
        ref_at=(0, -3.302), value_at=(0, 3.302), justify='center')
s.wire(s.pin('J2', 1), s.pin('F1', 1))
s.label('24V_IN', (35.56, RAIL), 0)
testpoint('TP4', 'behind the fuse', 58.42, RAIL)
s.place('Device:D_TVS', 'D1', 'SMF26CA', 58.42, 143.51, 270, footprint='Diode_SMD:D_SOD-123F', **part('C19077516'), ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
s.wire((58.42, RAIL), s.pin('D1', 1))
s.wire(s.pin('D1', 2), (58.42, BOTTOM))
s.power('GND', (58.42, BOTTOM))
s.place('Transistor_FET:AO3401A', 'Q4', 'HL3401A', 76.2, RAIL + 2.54, 90, footprint=SOT23, **part('C7420349'), ref_at=(0, -7.62), value_at=(0, -5.334), justify='center')
s.wire(s.pin('F1', 2), s.pin('Q4', 3))
s.junction((58.42, RAIL))
gate = s.pin('Q4', 1)
resistor('R10', '10k', 87.63, RAIL + 3.81)
s.wire(gate, (87.63, gate[1]))
resistor('R11', '33k', 81.28, gate[1] + 6.35)
s.wire((81.28, gate[1]), s.pin('R11', 1))
s.junction((81.28, gate[1]))
s.wire(s.pin('R11', 2), (81.28, BOTTOM))
s.power('GND', (81.28, BOTTOM))
s.text('Plus and minus\nswapped: Q4\nstays closed', (62.23, 148.59), 1.1)
s.text('2 A fuse at the printer end!\nWires swapped: only it helps', (14, 160.3), 1.1)
s.wire(s.pin('Q4', 2), (138.43, RAIL))
s.power('+24V', (96.52, RAIL))
s.power('PWR_FLAG', (105.41, RAIL))
resistor('R7', '10k', 114.3, RAIL + 3.81)
led('D2', 'red', 114.3, RAIL + 11.43, 'C84256')
s.wire(s.pin('D2', 1), (114.3, BOTTOM))
s.power('GND', (114.3, BOTTOM))
s.junction((87.63, RAIL), (96.52, RAIL), (105.41, RAIL), (114.3, RAIL))
s.text('5 V: JP1 1-2 from the Buddy board (as it comes), 2-3 own converter U1 with C1 and C2 (not fitted)', (131, 120.396), 1.1, True)
s.place('Device:C_Polarized', 'C1', '47u 50V', 138.43, 142.24, dnp=True, footprint='Capacitor_THT:CP_Radial_D6.3mm_P2.50mm', **part('C2760864'),
        ref_at=(2.794, -1.27), value_at=(2.794, 1.27))
s.wire((138.43, RAIL), s.pin('C1', 1))
s.wire(s.pin('C1', 2), (138.43, BOTTOM))
s.power('GND', (138.43, BOTTOM))
s.place('Regulator_Switching:R-78E5.0-0.5', 'U1', 'K7805-500R3', 160.02, RAIL, dnp=True, footprint='Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT', **part('C19188491'),
        ref_at=(-3.81, -6.35), value_at=(-3.81, -4.064))
s.wire((138.43, RAIL), s.pin('U1', 1))
s.junction((138.43, RAIL))
s.wire(s.pin('U1', 2), (160.02, BOTTOM))
s.power('GND', (160.02, BOTTOM))
s.place('Device:C', 'C2', '22u 10V', 180.34, 142.24, dnp=True, footprint='Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder', **part('C5672'),
        ref_at=(2.794, -1.27), value_at=(2.794, 1.27))
s.wire((180.34, RAIL), s.pin('C2', 1))
s.wire(s.pin('C2', 2), (180.34, BOTTOM))
s.power('GND', (180.34, BOTTOM))
s.place('Jumper:SolderJumper_3_Bridged12', 'JP1', '5 V source', 200.66, RAIL, 180, footprint=JUMPER3, ref_at=(0, 3.302), value_at=(0, 5.588), justify='center')
s.wire(s.pin('U1', 3), s.pin('JP1', 3))
s.label('+5V_OWN', (182.88, RAIL), 0)
s.junction((180.34, RAIL))
stub('JP1', 1, '+5V_BUDDY', 2.54)
s.wire(s.pin('JP1', 2), (200.66, RAIL5), (232.41, RAIL5))
s.power('+5V', (210.82, RAIL5))
s.power('PWR_FLAG', (222.25, RAIL5))
s.junction((210.82, RAIL5), (222.25, RAIL5))
resistor('R8', '1k', 236.22, RAIL5, True)
led('D3', 'green', 247.65, 142.24, 'C2297')
s.wire(s.pin('R8', 2), (247.65, RAIL5), s.pin('D3', 2))
s.wire(s.pin('D3', 1), (247.65, BOTTOM))
s.power('GND', (247.65, BOTTOM))
s.power('GND', (271.78, BOTTOM))
s.wire((271.78, BOTTOM), (271.78, 149.86))
s.power('PWR_FLAG', (271.78, 149.86))

# --- Options -----------------------------------------------------------------------------------------------------
s.box(12.7, 166.37, 170.18, 198.12)
s.text('5  NOT FITTED, places for later. The firmware does not drive PB5 yet', (14, 167.8), 1.8, True)
s.text('5 V input, output or WS2812 light', (14, 171.45), 1.1)
drain = shifter('Q5', 52.07, 187.96, 'PB5', 'R12', 'R13', '1k', left=16.51, right=13.97, dnp=True)
header('J6', 3, '5 V I/O', 81.28, 187.96, 'C49257', dnp=True)
s.wire(drain, s.pin('J6', 2))
s.label('IO_5V', (67.31, 187.96), 0)
x, y = s.pin('J6', 1)
s.wire((x, y), (x, y - 5.08))
s.power('+5V', (x, y - 5.08))
ground('J6', 3, 0, 1.27)
s.text('switch for a load, 0.5 A', (100.33, 171.45), 1.1)
resistor('R14', '1k', 106.68, 184.15, True, dnp=True)
stub('R14', 1, 'PB5', 2.54, True)
resistor('R15', '10k', 113.03, 187.96, dnp=True)
s.place('Transistor_FET:AO3400A', 'Q6', 'HL3400A', 123.19, 184.15, footprint=SOT23, dnp=True, **part('C7420348'), ref_at=(5.08, 0), value_at=(5.08, 2.286))
s.wire(s.pin('R14', 2), s.pin('Q6', 1))
s.junction((113.03, 184.15))
s.power('GND', s.pin('R15', 2))
s.power('GND', s.pin('Q6', 2))
s.place('Device:D_Schottky', 'D4', 'B5819W', 137.16, 175.26, 270, footprint='Diode_SMD:D_SOD-123', dnp=True, **part('C8598'), ref_at=(-2.54, -1.27), value_at=(-2.54, 1.27), justify='right')
header('J12', 2, 'load', 157.48, 171.45, 'C492401', dnp=True)
out = s.pin('D4', 2)
s.wire(s.pin('Q6', 3), out, (147.32, out[1]), (147.32, 173.99), s.pin('J12', 2))
s.junction(out)
s.label('OUT', (139.7, out[1]), 0)
x, y = s.pin('D4', 1)
s.wire((x, y), (x - 5.08, y))
s.power('+24V', (x - 5.08, y), 90)
s.wire(s.pin('D4', 1), s.pin('J12', 1))

NETS = {
    '24V_IN': 'J2.1 J10.1 F1.1', 'fused': 'F1.2 D1.1 Q4.3 TP4.1', 'gate': 'Q4.1 R10.2 R11.1',
    '+24V': 'Q4.2 R10.1 R7.1 J5.10 J5.12 J4.1 C1.1 U1.1 J12.1 D4.1',
    '+5V_BUDDY': 'J7.1 J8.1 JP1.1', '+5V_OWN': 'U1.3 C2.1 JP1.3', '+5V': 'JP1.2 R8.1 J5.5 J3.1 J6.1 JP2.1',
    'VIO': 'JP2.2 R4.1 R5.1 R13.1', 'SENSOR': 'J7.2 J8.2', 'SENSOR_GND': 'J7.3 J8.3 JP3.1',
    '+3V3': 'J1.7 J1.8 J11.7 J11.8 R1.1 R2.1 R3.1 R12.1 Q1.1 Q2.1 Q3.1 Q5.1 JP2.3',
    'GND': 'J1.9 J1.10 J11.9 J11.10 J2.2 J2.3 J3.4 J4.2 J5.7 J5.9 J5.11 J5.MP J6.3 J10.2 D1.2 D2.1 D3.1 R11.2 C1.2 C2.2 U1.2 JP3.2 Q6.2 R15.2',
    'PE0': 'J1.1 J11.1 R1.2 Q1.2', 'PB5': 'J1.2 J11.2 R12.2 Q5.2 R14.1', 'PB6_TX': 'J1.3 J11.3 R2.2 Q2.2', 'PB7_RX': 'J1.4 J11.4 R3.2 Q3.2',
    'MMU_RESET': 'Q1.3 R4.2 J5.6 J3.5', 'tx': 'Q2.3 R5.2 R6.1', 'MMU_RX': 'R6.2 J5.1 J3.2', 'MMU_TX': 'Q3.3 J5.3 J3.3',
    'spare 2': 'J5.2 TP1.1', 'spare 4': 'J5.4 TP2.1', 'spare 8': 'J5.8 TP3.1',
    'IO_5V': 'Q5.3 R13.2 J6.2', 'gate of the switch': 'R14.2 R15.1 Q6.1', 'OUT': 'Q6.3 D4.2 J12.2',
    'led24': 'R7.2 D2.2', 'led5': 'R8.2 D3.2',
}
NOT_CONNECTED = 'J1.5 J1.6 J11.5 J11.6'


def check(schematic, net_file):
    """The netlist KiCad sees has to be exactly the one above"""
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '-o', net_file, schematic], check=True, stdout=subprocess.DEVNULL)
    nets = {}
    for n in children(children(parse(open(net_file, encoding='utf-8').read()), 'nets')[0], 'net'):
        nets[str(children(n, 'name')[0][1])] = {f'{children(p, "ref")[0][1]}.{children(p, "pin")[0][1]}' for p in children(n, 'node')}
    errors = []
    for name, pins in NETS.items():
        pins = set(pins.split())
        if pins not in nets.values():
            near = max(nets.items(), key=lambda n: len(n[1] & pins))
            errors.append(f'{name}: missing {sorted(pins - near[1])}, extra {sorted(near[1] - pins)}')
    known = set(' '.join(NETS.values()).split()) | set(NOT_CONNECTED.split())
    errors += [f'unexpected net {n}: {sorted(p)}' for n, p in nets.items() if not p <= known]
    errors += [f'{p} should not be connected' for p in NOT_CONNECTED.split() if any(p in v and len(v) > 1 for v in nets.values())]
    if errors:
        sys.exit('\n'.join(errors))
    print(f'netlist OK: {len(NETS)} nets, {len(known)} pins')


FITTED = {ref for ref, p in s.parts.items() if not p[3]}


def bom(path, wanted):
    """Parts list the way JLCPCB wants it: one line for one part number"""
    groups, values = {}, {}
    for ref, (value, footprint, fields, _) in s.parts.items():
        if not ref.startswith(('#', 'H', 'TP', 'JP')) and wanted(ref):
            key = footprint.split(':')[1], fields['LCSC'], fields['MPN']
            groups.setdefault(key, []).append(ref)
            values.setdefault(key, set()).add(value)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN'])
        for key, refs in sorted(groups.items(), key=lambda g: g[1][0]):
            footprint, lcsc, mpn = key
            w.writerow([values[key].pop() if len(values[key]) == 1 else mpn, ','.join(sorted(refs, key=lambda r: (r.rstrip('0123456789'), int(r.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))))), footprint, lcsc, mpn])


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'adapter')
    os.makedirs(os.path.join(out, 'jlc'), exist_ok=True)
    sch = os.path.join(out, NAME + '.kicad_sch')
    s.save(sch)
    check(sch, os.path.join(out, NAME + '.net'))
    bom(os.path.join(out, 'jlc', 'bom_smd.csv'), lambda r: r in FITTED and r[0] in 'RQD')
    bom(os.path.join(out, 'jlc', 'bom_all.csv'), lambda r: r in FITTED)
    bom(os.path.join(out, 'jlc', 'bom_options.csv'), lambda r: r not in FITTED)
    subprocess.run(['kicad-cli', 'sch', 'export', 'pdf', '-o', os.path.join(out, NAME + '.pdf'), sch], check=True, stdout=subprocess.DEVNULL)
