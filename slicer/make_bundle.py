#!/usr/bin/env python3
"""Makes the PrusaSlicer config bundle for the MINI with the MMU3 out of the official Prusa presets.

usage: make_bundle.py <PrusaResearch.ini> <output.ini>

Nothing is invented here unless it has to be:
  printer    official "MINI & MINI+ Input Shaper" + the MMU3 keys of the MK3.5 MMU3
  prints     official @MINIIS prints + a purge tower which fits on the small bed
  filaments  official @MMU filaments (temperatures, ramming, cooling moves) + pressure advance of the MINI
The presets are written complete, so the bundle does not depend on the installed version of the official ones.
"""
import sys

PRINTER = 'Original Prusa MINI & MINI+ MMU3 0.4 nozzle'
NOTES = ('Do not remove these keywords, they link the print and filament presets to this printer.\\n'
         'PRINTER_VENDOR_PRUSA3D\\nPRINTER_MODEL_MINIMMU3\\nNO_TEMPLATES\\n')
CONDITION = 'printer_notes=~/.*PRINTER_MODEL_MINIMMU3.*/'

PRINTS = ['0.20mm SPEED', '0.20mm STRUCTURAL', '0.15mm SPEED', '0.15mm STRUCTURAL', '0.10mm FAST DETAIL']
# name: (MMU preset, MINI preset)
FILAMENTS = {
    'Generic PLA': ('Generic PLA @MMU', 'Generic PLA @MINIIS'),
    'Prusament PLA': ('Prusament PLA @MMU', 'Prusament PLA @MINIIS'),
    'Generic PETG': ('Generic PETG @MMU', 'Generic PETG @MINIIS'),
    'Prusament PETG': ('Prusament PETG @MMU', 'Prusament PETG @MINIIS'),
}

START_GCODE = r'''
M862.3 P "MINIMMU3" ; printer model check
M862.1 P[nozzle_diameter] ; nozzle check
M862.5 P2 ; g-code level check
M862.6 P"Input shaper" ; FW feature check
M862.6 P"MMU3" ; FW feature check
M708 A0x1e X12 ; MMU pulley current to ~200 mA

G90 ; use absolute coordinates
M83 ; extruder relative mode
M104 S170 ; set extruder temp for bed leveling
M140 S{first_layer_bed_temperature[initial_tool]} ; set bed temp
M109 R170 ; wait for bed leveling temp
M190 S{first_layer_bed_temperature[initial_tool]} ; wait for bed temp
M569 S1 X Y ; set stealthchop for X Y
M204 T1250 ; set travel acceleration
G28 ; home all without mesh bed level
G29 ; mesh bed leveling

; load the first filament
M104 S{first_layer_temperature[initial_tool]} ; set extruder temp
G0 X5 Y-2 Z15 F2400 ; away from the bed, ready for the purge
M109 S{first_layer_temperature[initial_tool]} ; wait for extruder temp
T[initial_tool]
G1 E{parking_pos_retraction + extra_loading_move} F1000 ; load to the nozzle

; purge line, long enough to fill the nozzle
G92 E0
G1 X10 Z0.3 F1000
G1 X20 E7 F500 ; purge
G1 X150 E36 F900 ; purge
G1 X165 E4 F1200 ; purge
G1 X168 Z0.05 F8000 ; wipe, move close to the bed
G1 X171 Z0.2 F8000 ; wipe, move quickly away from the bed
G92 E0

M569 S0 X Y ; set spreadcycle for X Y
M204 T[machine_max_acceleration_travel] ; restore travel acceleration
M572 W0.06 ; set smooth time
M221 S95 ; set flow
'''

END_GCODE = r'''
{if layer_z < max_print_height}G1 Z{z_offset+min(max_layer_z+2, max_print_height)} F720 ; Move print head up{endif}
G1 X170 Y170 F4200 ; park print head
{if layer_z < max_print_height}G1 Z{z_offset+min(max_layer_z+50, max_print_height)} F720 ; Move print head further up{endif}
G4 ; wait
M140 S0 ; turn off heatbed
M107 ; turn off fan
M702 ; unload the filament back to the MMU, the firmware does the ramming
M104 S0 ; turn off temperature
M221 S100 ; reset flow
M572 S0 ; reset PA
M569 S1 X Y ; reset to stealthchop for X Y
M84 ; disable motors
; max_layer_z = [max_layer_z]
'''


def gcode(text):
    return text.strip().replace('\n', '\\n')


class Bundle:
    def __init__(self, path):
        self.presets = {}
        preset = None
        for line in open(path, encoding='utf-8'):
            line = line.rstrip('\n')
            if line.startswith('['):
                preset = self.presets.setdefault(line[1:line.rindex(']')], {})
            elif preset is not None and '=' in line and not line.startswith(('#', ';')):
                key, value = line.split('=', 1)
                preset[key.strip()] = value.strip()

    def get(self, kind, name):
        """@returns the preset with everything inherited"""
        own = self.presets[f'{kind}:{name}']
        result = {}
        for parent in filter(None, (p.strip() for p in own.get('inherits', '').split(';'))):
            result |= self.get(kind, parent)
        result |= own
        for key in ('inherits', 'renamed_from'):
            result.pop(key, None)
        return result


def make_printer(b):
    p = b.get('printer', 'Original Prusa MINI & MINI+ Input Shaper')
    p |= b.get('printer', '*MK3.5MMU3*')
    # The slicer takes the number of extruders from the nozzle diameters
    for key in ('nozzle_diameter', 'min_layer_height', 'max_layer_height', 'retract_length', 'retract_lift',
                'retract_lift_above', 'retract_lift_below', 'retract_speed', 'deretract_speed',
                'retract_before_travel', 'retract_before_wipe', 'retract_layer_change', 'wipe',
                'retract_restart_extra', 'retract_restart_extra_toolchange', 'nozzle_high_flow'):
        if key in p:
            p[key] = ','.join(p[key].split(',')[:1] * 5)
    p |= {
        'extruder_offset': ','.join(['0x0'] * 5),
        'printer_notes': NOTES,
        'start_gcode': gcode(START_GCODE),
        'end_gcode': gcode(END_GCODE),
        'default_print_profile': f'{PRINTS[0]} @MINI MMU3',
        'default_filament_profile': '"Generic PLA @MINI MMU3"',
    }
    return p


def make_print(b, name):
    p = b.get('print', f'{name} @MINIIS 0.4')
    p |= {
        'compatible_printers_condition': f'{CONDITION} and nozzle_diameter[0]==0.4',
        # Default place of the tower is next to a 250 mm bed
        'wipe_tower': '1',
        'wipe_tower_x': '112',
        'wipe_tower_y': '120',
        'single_extruder_multi_material_priming': '0',
    }
    return p


def make_filament(b, mmu, mini):
    p = b.get('filament', mmu)
    mini = b.get('filament', mini)
    p['start_filament_gcode'] = mini['start_filament_gcode']
    p['compatible_printers_condition'] = CONDITION
    # For the remaining time only. Measured in the simulator, the Bowden tube takes longer than the MK3.5
    p['filament_unload_time'], p['filament_load_time'] = '13', '25'
    p['filament_max_volumetric_speed'] = str(min(float(p['filament_max_volumetric_speed']),
                                                 float(mini['filament_max_volumetric_speed'])))
    return p


def main():
    b = Bundle(sys.argv[1])
    out = [('printer', PRINTER, make_printer(b))]
    out += [('print', f'{n} @MINI MMU3', make_print(b, n)) for n in PRINTS]
    out += [('filament', f'{n} @MINI MMU3', make_filament(b, *src)) for n, src in FILAMENTS.items()]
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        f.write('# PrusaSlicer config bundle for the Original Prusa MINI with the MMU3, made by make_bundle.py\n'
                '# File > Import > Import Config Bundle\n')
        for kind, name, values in out:
            f.write(f'\n[{kind}:{name}]\n')
            f.writelines(f'{k} = {v}\n' for k, v in sorted(values.items()))
        f.write(f'\n[presets]\nprint = {PRINTS[0]} @MINI MMU3\nprinter = {PRINTER}\n')
        for i in range(5):
            f.write(f'filament{f"_{i}" if i else ""} = Generic PLA @MINI MMU3\n')


if __name__ == '__main__':
    main()
