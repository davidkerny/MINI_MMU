#!/usr/bin/env python3
"""Control the simulated printer.

usage: simctl.py <run dir> <action>...
actions: twist N | push | shot FILE | wait SECONDS | mmu COMMAND | any line of the simulator script
         (e.g. "thermistor::Set(20)")
"""
import os
import sys
import time


class Sim:

    def __init__(self, run_dir):
        self.run_dir = run_dir
        self.ctl = os.open(os.path.join(run_dir, 'ctl'), os.O_WRONLY)

    def mmu(self, line):
        os.write(self.ctl, line.encode() + b'\n')

    def script(self, line):
        self.mmu('sim ' + line)
        time.sleep(0.12)

    def twist(self, n):
        for _ in range(abs(n)):
            self.script(f'encoder-input::Twist({1 if n > 0 else -1})')
            time.sleep(0.25)

    def push(self):
        self.script('encoder-input::Push()')
        time.sleep(0.4)

    def shot(self, path):
        path = os.path.abspath(path)
        if os.path.exists(path):
            os.remove(path)
        self.script(f'generic-spi-display::Screenshot({path})')
        for _ in range(50):
            if os.path.exists(path) and open(path, 'rb').read()[-8:-4] == b'IEND':
                return
            time.sleep(0.1)
        raise RuntimeError('no screenshot')

    def action(self, text):
        name, _, arg = text.partition(' ')
        if name == 'twist':
            self.twist(int(arg))
        elif name == 'push':
            self.push()
        elif name == 'shot':
            self.shot(arg)
        elif name == 'wait':
            time.sleep(float(arg))
        elif name == 'mmu':
            self.mmu(arg)
        else:
            self.script(text)


if __name__ == '__main__':
    sim = Sim(sys.argv[1])
    for a in sys.argv[2:]:
        sim.action(a)
