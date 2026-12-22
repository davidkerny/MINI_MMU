#!/usr/bin/env python3
"""tips.py <run dir>: where the tip of the filament is at the end of each toolchange (the extruder goes on slower than 60 mm/s)"""
import csv, sys
rows = [[float(x) for x in r] for r in list(csv.reader(open(sys.argv[1] + '/trace.csv')))[1:] if len(r) == 14]
log = open(sys.argv[1] + '/mmu.log').read()
nozzle = float(log.split('nozzle at ')[1].split()[0])
def v(i, k): return (rows[i][11] - rows[i - k][11]) / (rows[i][0] - rows[i - k][0])
fast = False
for i in range(3, len(rows)):
    s = v(i, 2)
    if s > 55: fast = True
    elif fast and s < 55:
        # go back to the last fast sample, the rest of the interval is shared by both speeds
        fast = False
        t = max(range(5), key=lambda k: rows[i][1 + k])
        print(f"{rows[i][0]:.1f} s slot {t}: tip {nozzle - rows[i-1][1+t]:.1f} to {nozzle - rows[i][1+t]:.1f} mm from the nozzle")
