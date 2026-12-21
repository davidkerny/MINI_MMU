#!/usr/bin/env python3
"""Print connector pinouts traced to MCU pin names (also through one series resistor).

Usage: conn_pins.py NET.json --mcu U10 --map stm32f407_lqfp100 J23 [J21 ...]
       conn_pins.py MMU.json --mcu U4  --map atmega32u4_tqfp44 P1 P2 P5

Known MCU refs: Buddy (MINI) U10 = STM32F407VGT6 LQFP100; MM-control rev 0.3
U4 = ATmega32U4 TQFP44 (U8 is the alternative QFN footprint).
"""
import argparse
import json
import re

PINMAPS = {
    'stm32f407_lqfp100': {
        1: 'PE2', 2: 'PE3', 3: 'PE4', 4: 'PE5', 5: 'PE6', 6: 'VBAT', 7: 'PC13', 8: 'PC14', 9: 'PC15',
        10: 'VSS', 11: 'VDD', 12: 'PH0', 13: 'PH1', 14: 'NRST', 15: 'PC0', 16: 'PC1', 17: 'PC2',
        18: 'PC3', 19: 'VDD', 20: 'VSSA', 21: 'VREF+', 22: 'VDDA', 23: 'PA0', 24: 'PA1', 25: 'PA2',
        26: 'PA3', 27: 'VSS', 28: 'VDD', 29: 'PA4', 30: 'PA5', 31: 'PA6', 32: 'PA7', 33: 'PC4',
        34: 'PC5', 35: 'PB0', 36: 'PB1', 37: 'PB2', 38: 'PE7', 39: 'PE8', 40: 'PE9', 41: 'PE10',
        42: 'PE11', 43: 'PE12', 44: 'PE13', 45: 'PE14', 46: 'PE15', 47: 'PB10', 48: 'PB11',
        49: 'VCAP1', 50: 'VDD', 51: 'PB12', 52: 'PB13', 53: 'PB14', 54: 'PB15', 55: 'PD8', 56: 'PD9',
        57: 'PD10', 58: 'PD11', 59: 'PD12', 60: 'PD13', 61: 'PD14', 62: 'PD15', 63: 'PC6', 64: 'PC7',
        65: 'PC8', 66: 'PC9', 67: 'PA8', 68: 'PA9', 69: 'PA10', 70: 'PA11', 71: 'PA12', 72: 'PA13',
        73: 'VCAP2', 74: 'VSS', 75: 'VDD', 76: 'PA14', 77: 'PA15', 78: 'PC10', 79: 'PC11', 80: 'PC12',
        81: 'PD0', 82: 'PD1', 83: 'PD2', 84: 'PD3', 85: 'PD4', 86: 'PD5', 87: 'PD6', 88: 'PD7',
        89: 'PB3', 90: 'PB4', 91: 'PB5', 92: 'PB6', 93: 'PB7', 94: 'BOOT0', 95: 'PB8', 96: 'PB9',
        97: 'PE0', 98: 'PE1', 99: 'VSS', 100: 'VDD'},
    'atmega32u4_tqfp44': {
        1: 'PE6', 2: 'UVCC', 3: 'D-', 4: 'D+', 5: 'UGND', 6: 'UCAP', 7: 'VBUS', 8: 'PB0', 9: 'PB1',
        10: 'PB2', 11: 'PB3', 12: 'PB7', 13: 'RESET', 14: 'VCC', 15: 'GND', 16: 'XTAL2', 17: 'XTAL1',
        18: 'PD0', 19: 'PD1', 20: 'PD2/RXD1', 21: 'PD3/TXD1', 22: 'PD5', 23: 'GND', 24: 'AVCC',
        25: 'PD4', 26: 'PD6', 27: 'PD7', 28: 'PB4', 29: 'PB5', 30: 'PB6', 31: 'PC6', 32: 'PC7',
        33: 'PE2', 34: 'VCC', 35: 'GND', 36: 'PF7', 37: 'PF6', 38: 'PF5', 39: 'PF4', 40: 'PF1',
        41: 'PF0', 42: 'AREF', 43: 'GND', 44: 'AVCC'},
}
POWER = re.compile(r'GND|3V3|\+5V|\+24V|VCC|VBUS', re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('netjson')
    ap.add_argument('--mcu', required=True)
    ap.add_argument('--map', required=True, choices=PINMAPS)
    ap.add_argument('connectors', nargs='+')
    args = ap.parse_args()
    d = json.load(open(args.netjson))
    comps, nets, p2n, pinmap = d['comps'], d['nets'], d['pin2net'], PINMAPS[args.map]

    def mcu_pins(net, depth=0):
        found = []
        for ref, pin in nets.get(net, []):
            if ref == args.mcu:
                found.append(pinmap.get(int(pin), pin) if pin.isdigit() else pin)
            elif depth == 0 and ref.startswith('R'):
                other = p2n.get(f"{ref}.{'2' if pin == '1' else '1'}")
                if other and other != net and not POWER.search(other):
                    found += [f'{p} via {ref}({comps[ref][0]})' for p in mcu_pins(other, 1)]
        return found

    for conn in args.connectors:
        print(f'== {conn} {comps.get(conn)}')
        pins = sorted((k.split('.', 1)[1], v) for k, v in p2n.items() if k.split('.', 1)[0] == conn)
        for pin, net in sorted(pins, key=lambda x: x[0].zfill(4)):
            others = [f'{r}.{p}({comps[r][0]})' for r, p in nets[net] if r != conn][:5]
            mcu = [] if POWER.search(net) else mcu_pins(net)
            print(f'  pin {pin:>3}: {net:<24} MCU={mcu}  others={others}')


if __name__ == '__main__':
    main()
