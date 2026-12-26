#!/usr/bin/env python3
"""Simulates the level shifter of Převaděč spojitosti with both cables, both MMUs and with the noise of a stepper motor.

usage: simulate_link.py [directory of the KiCad project]     (needs ngspice, takes a minute)

The parts and their values are read from the board, so run it after every change of them. The rest is the worst case of the datasheets: a transistor with the highest threshold, weak pins of
both processors, cables of 0.3 m and 0.8 m without a shield. The noise is one wire of a motor tied to the cable, 24 V in 50 ns.
A computer says this, not an oscilloscope.
"""
import bisect
import math
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from make_fab import PCB, children, parse

BIT = 1 / 115200
# BSS138, C7420339: highest and lowest threshold of the datasheet, the lowest one with a strong transistor
FET = {'weak': 'Vto=1.6 Kp=0.45 Rd=1.2 Rs=1.0', 'strong': 'Vto=0.8 Kp=1.9 Rd=0.6 Rs=0.4'}
MODELS = ['.model BSS VDMOS({} Rg=30 Rb=0.5 Is=1e-12 N=1.2 Cjo=45p Vj=0.75 M=0.5 Cgdmax=45p Cgdmin=5p Cgs=54p tt=10n ksubthres=0.1)',
          '.model CLAMP D(Is=1e-14 N=1.1 Rs=10 Cjo=2p)', '.model BAS16 D(Is=3e-9 N=1.75 Rs=1 Cjo=2p)',
          # the lights MINI DATA and MMU DATA: 1N4148WS, HL3401A, yellow KT-0805Y
          '.model SW D(Is=2.5e-9 N=1.75 Rs=0.6 Cjo=4p tt=6n)', '.model YEL D(Is=1e-18 N=2.1 Rs=8 Cjo=30p)',
          '.model PFET VDMOS(pchan Vto=-0.9 Kp=20 Rd=0.03 Rs=0.02 Cgdmax=300p Cgdmin=60p Cgs=900p Rg=5 Is=1e-12 Cjo=200p)']
# What the inputs must see (V, V): MMU = ATmega32U4 at 5 V, printer = STM32F407, the original printer = ATmega2560
MMU, PRINTER, EINSY = (0.9, 1.9), (0.99, 2.31), (1.5, 3.0)
# 5 V input of the MMU board: supply (V), fuse F1 (ohm, MF-MSMF014: 0.4 new to 6.5 tripped once), diode D1 (V against the typical SK310), current (A). The board gets 5.41 to 5.92 V out of its parts,
# the current is the processor, three TMC2130 with 15 to 22 mA each, the FINDA and the lights
LOW, TYPICAL, HIGH = (5.41, 6.5, 0.08, 0.12), (5.66, 2, 0, 0.1), (5.92, 0.4, -0.06, 0.07)
EINSY_LOW, EINSY_TYPICAL = (4.9, 6.5, 0.08, 0.12), (5.0, 2, 0, 0.1)
SCHOTTKY = '.model SK310 D(Is=6.3e-5 N=2.1 Rs=0.1 Cjo=700p)'


def vcc(supply):
    """What is left of the supply for the processor of the MMU"""
    volts, fuse, shift, amps = supply
    return volts - amps * (fuse + 0.13 + 0.1) - shift - 2.1 * 0.02585 * math.log(amps / 6.3e-5)


def limits(supply):
    return (0.9, 1.9) if supply is None else (0.2 * vcc(supply) - 0.1, 0.2 * vcc(supply) + 0.9)


def power(supply, own):
    """5 V input of the MMU board: from the wire 5V6 of the cable (MMU2S) or from its own power board (MMU3)"""
    if supply is None:
        return ['Vmcc mcc 0 5']
    volts, fuse, shift, amps = supply
    return ([f'Vpd m_5v 0 {volts}'] if own else []) + [f'Rfuse m_5v fused {fuse}', f'Vshift fused fused2 {shift}', 'Dsk fused2 mcc SK310', f'Rload mcc 0 {vcc(supply) / amps:.4g}',
                                                      'C59 mcc c59 100u', 'R59 c59 0 0.3', 'C1m mcc 0 300n', SCHOTTKY]


def node(net):
    return '0' if net == 'GND' else re.sub(r'\W+', '_', net).strip('_').lower()


def value(text):
    a, unit, b = re.match(r'(\d+)([MkRnup]?)(\d*)', text).groups()
    return float(f'{a}.{b or 0}') * {'M': 1e6, 'k': 1e3, 'R': 1, '': 1, 'u': 1e-6, 'n': 1e-9, 'p': 1e-12}[unit]


def shifter():
    """Everything that hangs on the lines of the signals, straight from the board: Q1 to Q3 with their parts and the lights MINI DATA and MMU DATA"""
    lines, parts = {'/PE0', '/PB6_TX', '/PB7_RX', '/MMU_RESET', '/MMU_RX', '/MMU_TX'}, {}
    with open(PCB, encoding='utf-8') as f:
        board = parse(f.read())
    for part in children(board, 'footprint'):
        fields = {p[1]: p[2] for p in children(part, 'property')}
        pins = {p[1]: children(p, 'net')[0][1] for p in children(part, 'pad') if p[1] and children(p, 'net')}
        if fields['Reference'][0] in 'QRCD' and '/PB5' not in pins.values():
            parts[fields['Reference']] = [pins[k] for k in sorted(pins)], fields['Value']
    out = {}
    while more := [ref for ref, (nets, _) in parts.items() if ref not in out and lines & set(nets)]:
        for ref in more:
            nets, text = parts[ref]
            lines |= set(nets) - {'GND', '+5V6', '/+3V3', '+24V'}
            n = [node(net) for net in nets]
            if ref[0] == 'Q':
                out[ref] = f"M{ref} {n[2]} {n[0]} {n[1]} {'PFET' if '3401' in text else 'BSS'}"
            elif ref[0] == 'D':
                out[ref] = f"{ref} {n[1]} {n[0]} {'SW' if '4148' in text else 'YEL'}"
            else:
                out[ref] = f'{ref} {n[0]} {n[1]} {value(text):g}'
    return list(out.values())


def cable(name, ends, length, sections, tied):
    """Tight bundle of wires with the losses of a real wire; the last one is the wire of the motor, <tied> metres of it lie along the others"""
    unit = 2e-7 * math.log(1.6 / 0.25)          # H/m, wires 1.6 mm apart, copper 0.5 mm, insulation with a permittivity of 3
    mutual, dx, share, out = 3.0 / 9e16 / unit / (len(ends) + 1), length / sections, tied / length, []
    for s in range(sections):
        here = [a if s == 0 else f'{name}{i}_{s}' for i, (a, b) in enumerate(ends)]
        there = [b if s == sections - 1 else f'{name}{i}_{s + 1}' for i, (a, b) in enumerate(ends)]
        for i, (a, b) in enumerate(zip(here, there)):
            out += [f'L{name}{i}_{s} {a} {name}{i}m{s} {2 * unit * dx:.4g}', f'Rp{name}{i}_{s} {a} {name}{i}m{s} {2 * unit * dx * 2 * math.pi * 40e6 * 15:.4g}',
                    f'R{name}{i}_{s} {name}{i}m{s} {b} {dx:.4g}', f'C{name}{i}g{s} {b} 0 {mutual * dx:.4g}']
            for j in range(i if i < len(ends) - 1 or share else 0):
                f = share if i == len(ends) - 1 else 1
                out += [f'C{name}{i}x{j}_{s} {b} {there[j]} {mutual * dx * f:.4g}', f'K{name}{i}x{j}_{s} L{name}{i}_{s} L{name}{j}_{s} {0.5 * f:.4g}']
    return out


def bits(data):
    out = [1, 1]
    for byte in data:
        out += [0] + [byte >> i & 1 for i in range(8)] + [1]
    return out + [1, 1, 1]


def source(name, pin, levels, start, bit, volts):
    points, last = [f'0 {levels[0] * volts}'], levels[0]
    for i, v in enumerate(levels):
        if v != last:
            points.append(f'{start + i * bit:.9g} {last * volts} {start + i * bit + 5e-9:.9g} {v * volts}')
        last = v
    return f'V{name} {pin} 0 PWL({" ".join(points)})'


def link(sent=b'', answer=b'', idle=1, tied=(0, 0), chop=0, stop=11e-6, einsy=False, supply=None, own=False):
    """Printer, cable, adapter, cable, MMU. tied = metres of the motor wire along the cable of J23 and along the cable of the MMU, chop = period of the motor (0: a single edge),
    supply = the 5 V input of the MMU (None: exactly 5 V inside), own = it comes from the power board of the MMU3"""
    up, down = (bits(d) if d else [idle] for d in (sent, answer))
    out = ['* link', source('m', 's_mtx', down, 0.37 * BIT, BIT / 1.0212, vcc(supply) if supply else 5), 'Rm s_mtx mtxd 70'] + power(supply, own)
    for i, metres in enumerate(tied):
        out += [f'Vn{i} n{i}s 0 PULSE(0 {24 if metres else 0} {1 + i}u 50n 50n {chop * 0.3 or 5e-6:.4g} {chop * (1 + i * 0.0871) or 1e-4:.6g})' if metres else f'Vn{i} n{i}s 0 0',
                f'Rn{i} n{i}s n{i} 2', f'Cn{i} n{i}e n{i}f 300p', f'Rf{i} n{i}f 0 30']
    if einsy:                                   # the original printer: 5 V pins of its processor straight to the cable
        out += [source('p', 's_ptx', up, 0, BIT, 5), 'Rp s_ptx mmu_rx 70', 'Vr s_rst 0 5', 'Rr s_rst mmu_reset 70', 'Cp mmu_tx 0 10p', 'Rx mmu_tx pb7 1', 'Rj n0 n0e 1']
    else:
        out += [source('p', 's_ptx', up, 0, BIT, 3.3), 'Rp s_ptx b_pb6 50', 'V33 b_3v3 0 3.3', 'Rr b_3v3 b_pe0 50', 'Rpu b_3v3 pb7 50k', 'Cp1 b_pe0 0 8p', 'Cp2 b_pb6 0 8p', 'Cp3 pb7 0 8p',
                f'V56 5v6 0 {supply[0] if supply else 5.66}'] + shifter() + [MODELS[0].format(FET['weak'])]
        out += cable('J', [('b_pe0', 'pe0'), ('b_pb6', 'pb6_tx'), ('pb7', 'pb7_rx'), ('b_3v3', '3v3'), ('n0', 'n0e')], 0.3, 4, tied[0])
    out += cable('M', [('mmu_rx', 'm_rx'), ('mmu_tx', 'm_tx'), ('mmu_reset', 'm_rst')] + ([('5v6', 'm_5v')] if supply and not own else []) + [('n1', 'n1e')], 0.8, 8, tied[1])
    # MMU board rev. 0.3: 22 ohm at both pins of the processor, the reset through 100 nF
    out += ['R14 m_rx rxd 22', 'Crx rxd 0 10p', 'Dr1 rxd mcc CLAMP', 'Dr2 0 rxd CLAMP', 'R13 mtxd m_tx 22', 'C4m m_rst res 100n', 'R15m res mcc 8.2k', 'D6m res mcc BAS16', 'Dr3 0 res CLAMP', 'Cres res 0 10p']
    return out + MODELS[1:] + [f'.tran {"5n" if chop or sent else "1n"} {stop:.6g} 0 {"5n" if chop or sent else "1n"}', '.options reltol=1e-3', 'wrdata OUT v(rxd) v(pb7) v(res)']


def edges():
    """Peak currents of the two sending pins at their own edges, both of them as strong as they get (25 ohm)"""
    deck = [x.replace('b_pb6 50', 'b_pb6 25').replace('mtxd 70', 'mtxd 25').replace(FET['weak'], FET['strong']) for x in link(b'T', b'T', stop=130e-6)]
    deck[-3:] = [deck[-3].replace('5n', '2n'), deck[-2], '.save @Rp[i] @Rm[i]', 'wrdata OUT @Rp[i] @Rm[i]']
    t, printer, mmu = (c[10:] for c in run(deck))
    return ', '.join(f'{name} {max(map(abs, i)) * 1e3:.0f} mA, over {limit} mA for {longest(t, i, lambda x: abs(x) > limit / 1e3):.0f} ns' for name, i, limit in (('printer', printer, 25), ('MMU', mmu, 40)))


def reset_pulse(fet, ohm, supply=None, own=False):
    """PE0 of the printer pulls the reset for 5 ms; ohm = its transistor, 50 is guaranteed and 25 is usual"""
    k = 1 / (ohm * 2.6)
    return ['* reset', 'V33 b_3v3 0 3.3', 'Vg g 0 PULSE(0 3.3 20u 20n 20n 5m 1)', f'.model NP NMOS(LEVEL=1 VTO=0.7 KP={k:.5g})', f'.model PP PMOS(LEVEL=1 VTO=-0.7 KP={k:.5g})', 'Mn x g 0 0 NP L=1u W=1u',
            'Mp x g b_3v3 b_3v3 PP L=1u W=1u', 'Vi b_pe0 x 0', 'L1w b_pe0 pe0 0.2u', 'L2w b_3v3 3v3 0.2u', f'V56 5v6 0 {supply[0] if supply else 5.66}', 'Vtx pb6_tx 0 3.3', 'Rmtx mmu_tx 0 10k', 'Rmrx mmu_rx 0 100k', 'L3w mmu_reset m_rst 0.6u',
            'C4m m_rst res 100n'] + power(supply, own) + (['Rblue 5v6 m_5v 0.13'] if supply and not own else []) + ['R15m res mcc 8.2k', 'D6m res mcc BAS16', 'Dr3 0 res CLAMP', 'Cres res 0 10p'] + shifter() + [MODELS[0].format(FET[fet])] + MODELS[1:] + [
            '.tran 0.2u 3m 0 0.5u', '.options reltol=1e-3 method=gear', 'wrdata OUT i(Vi) v(res)']


def run(deck):
    with tempfile.TemporaryDirectory() as d:
        control = ['.control', 'set wr_singlescale', 'set numdgt=6', 'run', deck[-1].replace('OUT', d + '/out'), 'quit', '.endc', '.end']
        with open(d + '/deck.cir', 'w') as f:
            f.write('\n'.join(deck[:-1] + control) + '\n')
        r = subprocess.run(['ngspice', '-b', d + '/deck.cir'], capture_output=True, text=True)
        try:
            with open(d + '/out') as f:
                return list(zip(*([float(x) for x in line.split()] for line in f)))
        except FileNotFoundError:
            sys.exit(r.stdout[-1500:] + r.stderr[-1500:])


def longest(t, v, bad):
    """ns for which the voltage stays in the forbidden zone without a break"""
    worst = now = 0.0
    for i in range(1, len(t)):
        now = now + t[i] - t[i - 1] if bad(v[i]) else 0.0
        worst = max(worst, now)
    return worst * 1e9


def spike(tied, einsy=False, supply=None, own=False):
    """One edge of the motor into resting lines, all high and all low: how deep and for how long"""
    high, low = (run(link(idle=i, tied=tied, einsy=einsy, supply=supply, own=own)) for i in (1, 0))
    skip = bisect.bisect(high[0], 0.9e-6), bisect.bisect(low[0], 0.9e-6)
    high, low = [c[skip[0]:] for c in high], [c[skip[1]:] for c in low]
    text = ''
    for column, (vil, vih) in ((1, limits(supply)), (2, EINSY if einsy else PRINTER)):
        text += f' {min(high[column]):6.2f} V {longest(high[0], high[column], lambda x: x < vih):3.0f} ns {max(low[column]):6.2f} V {longest(low[0], low[column], lambda x: x > vil):3.0f} ns |'
    return text + f' {min(high[3]):6.2f} V {longest(high[0], high[3], lambda x: x < 0.85 * (vcc(supply) if supply else 5)):3.0f} ns'


def read(t, v, baud, over, votes, level, start):
    """What a UART with <over> samples in a bit reads when it lets the three samples <votes> vote"""
    def high(x):
        return v[min(bisect.bisect(t, x), len(t) - 1)] > level
    dt, now, last, out = 1 / (baud * over), start, True, []

    def bit(n):
        return sum(high(now + (n * over + k) * dt) for k in votes) >= 2
    while now + 10 * over * dt < t[-1]:
        level_now = high(now)
        if last and not level_now and not bit(0):
            out.append(sum(bit(i + 1) << i for i in range(8)) if bit(9) else -1)
            now += (9 * over + votes[-1]) * dt
            level_now = high(now)
        last, now = level_now, now + dt
    return bytes(b if b >= 0 else 63 for b in out)


def message(tied, supply=None, own=False):
    """A command and its answer at the same time; wrong readings over the whole range of thresholds and four phases of the clock"""
    sent, answer = b'T3*\x00\xff\n', b'T3 A\x00\xff'
    t, rxd, pb7, _ = run(link(sent, answer, tied=tied, chop=27e-6 if any(tied) else 0, stop=(len(bits(sent)) + 1) * BIT, supply=supply, own=own))
    (low, high), wrong = limits(supply), [0, 0]
    for phase in range(4):
        for i in range(3):
            wrong[0] += read(t, rxd, 16e6 / 136, 8, (3, 4, 5), low + i * (high - low) / 2, 2e-6 + phase * BIT / 32) != sent
            wrong[1] += read(t, pb7, 115226, 16, (7, 8, 9), PRINTER[0] + i * 0.66, 2e-6 + phase * BIT / 64) != answer
    return f'{wrong[0]:2} of 12 wrong at the MMU, {wrong[1]:2} of 12 wrong at the printer'


def lights(printer=True, mmu='answers', fet='weak'):
    """MINI DATA and MMU DATA while the printer asks ten times a second; mmu = answers, silent, unpowered or gone"""
    def train(name, pin, levels, first, volts):
        points, last = [f'0 {levels[0] * volts}'], levels[0]
        for k in range(3):
            for i, v in enumerate(levels):
                if v != last:
                    points.append(f'{first + k * 0.1 + i * BIT:.8g} {last * volts} {first + k * 0.1 + i * BIT + 1e-7:.8g} {v * volts}')
                last = v
        return f'V{name} {pin} 0 PWL({" ".join(points)})'
    deck = ['* lights', f'V33 3v3 0 {3.3 if printer else 0}', 'V56 5v6 0 5.66', f'Vrst pe0 0 {3.3 if printer else 0}', train('p', 's_ptx', bits(b'Q0*ea\n') if printer else [0], 0.25, 3.3), 'Rp s_ptx pb6_tx 50', 'Rpu 3v3 pb7_rx 50k']
    if mmu in ('answers', 'silent'):
        deck += [train('m', 's_mtx', bits(b'X0 F0*d5\n') if mmu == 'answers' else [1], 0.2515, 4.1 if fet == 'weak' else 5.2), 'Rm s_mtx mmu_tx 92']
    elif mmu == 'unpowered':
        deck += ['Dm mmu_tx s_mtx CLAMP', 'Rm s_mtx 0 200']
    leds = [x.split() for x in shifter() if x.endswith(' YEL')]
    deck += shifter() + [MODELS[0].format(FET[fet])] + MODELS[1:] + ['.tran 50u 560m 0 50u', '.options reltol=2e-3 method=gear', '.save ' + ' '.join(f'@{x[0]}[id]' for x in leds), 'wrdata OUT ' + ' '.join(f'@{x[0]}[id]' for x in leds)]
    t, *currents = run(deck)
    text = []
    for (name, *_), amps in sorted(zip(leds, currents)):
        amps = [a for x, a in zip(t, amps) if x > 0.2]
        top, dark = max(amps), longest([x for x in t if x > 0.2], amps, lambda a: a < 0.3 * max(amps)) / 1e6
        text.append(f"{'MINI' if name == 'D10' else 'MMU'} DATA " + ('dark' if top < 1e-4 else f'{top * 1e3:.1f} mA, ' + (f'goes out for {dark:.0f} ms' if dark else 'steady')))
    return '; '.join(text)


def supplied(volts, corner, own):
    """The MMU at one corner of its 5 V input, a motor along the whole cable"""
    supply = (volts,) + corner[1:]
    left = vcc(supply)
    t, _, v = run(reset_pulse('weak', 50, supply, own))
    return f'{volts:.2f} V in, {left:.2f} V for its processor: {message((0, 0.8), supply, own)}, reset {min(v):5.2f} V, under {0.2 * left:.2f} V for {longest(t, v, lambda x: x < 0.2 * left) / 1e3:.0f} us'


def main():
    jobs = [('no noise', message, ((0, 0),)), ('motor along 0.4 m of the MMU cable', message, ((0, 0.4),)), ('motor along all 0.8 m', message, ((0, 0.8),)), ('motor along all 0.3 m of the J23 cable', message, ((0.3, 0),))]
    jobs += [('MMU cable 0.4 m, original printer', spike, ((0, 0.4), True)), ('MMU cable 0.4 m, this board', spike, ((0, 0.4),)), ('MMU cable 0.8 m, original printer', spike, ((0, 0.8), True)),
             ('MMU cable 0.8 m, this board', spike, ((0, 0.8),)), ('J23 cable 0.3 m, this board', spike, ((0.3, 0),))]
    jobs += [('TX pins', edges, ())]
    jobs += [('weak parts', run, (reset_pulse('weak', 50),)), ('strong parts', run, (reset_pulse('strong', 25),))]
    # the MMU3 makes 5.6 V on its own power board, five percent up and down is a guess
    jobs += [(f'{mmu}, {name}', supplied, (volts, corner, mmu == 'MMU3')) for mmu, supply in (('MMU2S', (LOW[0], TYPICAL[0], HIGH[0])), ('MMU3', (5.32, 5.6, 5.88)))
             for name, volts, corner in zip(('everything low', 'typical', 'everything high'), supply, (LOW, TYPICAL, HIGH))]
    jobs += [('everything talks, weak parts', lights, ()), ('everything talks, strong parts', lights, (True, 'answers', 'strong')), ('the MMU does not answer', lights, (True, 'silent')), ('MMU without power', lights, (True, 'unpowered')),
             ('cable of the MMU out', lights, (True, 'gone', 'strong')), ('printer off', lights, (False, 'silent'))]
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        results = list(pool.map(lambda j: j[1](*j[2]), jobs))
    print('Messages, both ways at once')
    for (name, _, _), r in zip(jobs[:4], results[:4]):
        print(f'  {name:40}{r}')
    print(f'\nOne edge of the motor along...{"":12}| RX of the MMU: high (over 1.9), low (under 0.9) | RX of the printer: high, low{"":11}| reset of the MMU (400 ns under 4.25 V)')
    for (name, _, _), r in zip(jobs[4:9], results[4:9]):
        print(f'  {name:40}|{r}')
    print(f'\nTX pins at their own edges: {results[9]}')
    print('\nReset of the MMU')
    for (name, _, _), (t, i, v) in zip(jobs[10:12], results[10:12]):
        print(f'  {name:40}{min(v):.2f} V, under 1.0 V for {longest(t, v, lambda x: x < 1) / 1e3:.0f} us; PE0 takes {max(map(abs, i)) * 1e3:.0f} mA, over 25 mA for {longest(t, i, lambda x: abs(x) > 0.025):.0f} ns')
    print(f'\nThe MMU2S on the 5V6 of this board and the MMU3 on its own power board (its firmware gives up under 4.1 V, the motor drivers take 5.5 V at most)')
    for (name, _, _), r in zip(jobs[12:18], results[12:18]):
        print(f'  {name:24}{r}')
    print(f'  The MMU2S on 5.0 V of its original printer would have {vcc(EINSY_TYPICAL):.2f} V, {vcc(EINSY_LOW):.2f} V with everything low')
    print('\nLights, ten questions a second')
    for (name, _, _), r in zip(jobs[18:], results[18:]):
        print(f'  {name:32}{r}')


if __name__ == '__main__':
    main()
