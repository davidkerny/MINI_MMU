#!/usr/bin/env python3
"""Convert a KiCad (5.x) .net netlist into JSON for pinout questions.

Usage: kicad_net_to_json.py BOARD.net OUT.json

OUT.json = {"comps": {ref: [value, footprint]},
            "nets": {net: [[ref, pin], ...]},
            "pin2net": {"REF.PIN": net}}
Then use conn_pins.py to print connector pinouts traced to MCU pins.
Prusa boards: Buddy-board-MINI-PCB (BUDDY_v1.0.0.net), MM-control-2.0 (MMU).
"""
import collections
import json
import re
import sys


def main():
    txt = open(sys.argv[1], encoding='utf-8', errors='replace').read()
    comps = {}
    for m in re.finditer(r'\(comp \(ref ([^)]+)\)\s*\(value ([^)]*)\)(.*?)\(tstamp', txt, re.S):
        footprint = re.search(r'\(footprint ([^)]*)\)', m.group(3))
        comps[m.group(1)] = (m.group(2).strip('"'), footprint.group(1) if footprint else '')
    nets = collections.defaultdict(list)
    pin2net = {}
    for m in re.finditer(r'\(net \(code \d+\) \(name ("?)(.*?)\1\)(.*?)(?=\n    \(net |\n  \)\n\)|\Z)',
                         txt, re.S):
        for node in re.finditer(r'\(node \(ref ([^)]+)\) \(pin ([^)]+)\)', m.group(3)):
            nets[m.group(2)].append((node.group(1), node.group(2)))
            pin2net[f'{node.group(1)}.{node.group(2)}'] = m.group(2)
    with open(sys.argv[2], 'w') as f:
        json.dump({'comps': comps, 'nets': nets, 'pin2net': pin2net}, f, indent=0)
    print(len(comps), 'components,', len(nets), 'nets')
    for ref in sorted(comps):
        if re.match(r'(J|P|X|SW|JP)\d', ref):
            print(f'  {ref:6} {comps[ref][0]:28} {comps[ref][1]}')


if __name__ == '__main__':
    main()
