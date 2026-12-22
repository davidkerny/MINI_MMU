#!/usr/bin/env python3
"""Send G-codes to the simulated printer over its USB serial line and print the answers.

usage: gcode.py <run dir> <timeout per line in s> <line>...
"""
import os
import socket
import sys
import time


class Serial:

    def __init__(self, run_dir):
        self.s = socket.socket(socket.AF_UNIX)
        cwd = os.getcwd()
        os.chdir(run_dir)
        self.s.connect('cdc.sock')
        os.chdir(cwd)
        self.s.settimeout(0.2)
        self.buf = b''

    def lines(self, timeout):
        end = time.time() + timeout
        while time.time() < end:
            while b'\n' in self.buf:
                line, self.buf = self.buf.split(b'\n', 1)
                yield line.decode(errors='replace').strip()
            try:
                data = self.s.recv(4096)
                if not data:
                    raise RuntimeError('simulator is gone')
                self.buf += data
            except TimeoutError:
                pass

    def send(self, gcode, timeout=30):
        self.s.sendall(gcode.encode() + b'\n')
        answer = []
        for line in self.lines(timeout):
            answer.append(line)
            if line.startswith('ok'):
                return answer
        answer.append(f'(no ok within {timeout} s)')
        return answer


if __name__ == '__main__':
    serial = Serial(sys.argv[1])
    start = time.time()
    for g in sys.argv[3:]:
        print('>', g)
        for l in serial.send(g, float(sys.argv[2])):
            print(f'  {time.time() - start:6.1f} {l}')
