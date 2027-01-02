#!/usr/bin/env python3
"""Control the simulated printer.

usage: simctl.py <run dir> <action>...
actions: twist N | push | shot FILE | wait SECONDS | mmu COMMAND
         expect TEXT        wait until the display shows the text (regular expression)
         expect_now TEXT    the same without waiting, the exit code tells
         select TEXT        turn the knob until the highlighted menu item contains the text and push it
         button TEXT        turn the knob until the highlighted button contains the text and push it
         start [FILE]       click through everything between the power up and a running print
         follow             keep the nozzle as hot as the printer wants it, until the simulator ends
         any other text is a line for the simulator script (e.g. "thermistor::Set(20)")
"""
import os
import re
import subprocess
import sys
import time

from PIL import Image, ImageOps

os.environ['OMP_THREAD_LIMIT'] = '1'


class Sim:

    def __init__(self, run_dir):
        self.run_dir = run_dir
        ctl = os.path.join(run_dir, 'ctl')
        for _ in range(50):
            if os.path.exists(ctl):
                break
            time.sleep(0.1)
        self.ctl = os.open(ctl, os.O_WRONLY | os.O_NONBLOCK)  # fails at once when the simulator is dead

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
        """Drawing of a screen takes a while, wait until it settles"""
        last = None
        for _ in range(8):
            self.shot_now(path)
            data = open(path, 'rb').read()
            if data == last:
                return
            last = data
            time.sleep(0.4)

    def shot_now(self, path):
        path = os.path.abspath(path)
        if os.path.exists(path):
            os.remove(path)
        self.script(f'generic-spi-display::Screenshot({path})')
        for _ in range(50):
            if os.path.exists(path) and open(path, 'rb').read()[-8:-4] == b'IEND':
                return
            time.sleep(0.1)
        raise RuntimeError('no screenshot')

    def image(self):
        path = os.path.join(self.run_dir, 'screen.png')
        self.shot(path)
        return Image.open(path).convert('RGB')

    @staticmethod
    def ocr(img):
        big = ImageOps.autocontrast(img.convert('L')).resize((img.width * 3, img.height * 3), Image.LANCZOS)
        big = ImageOps.expand(big, 20, big.getpixel((2, 2)))
        return subprocess.run(['tesseract', '-', '-', '--psm', '6'], input=png(big), capture_output=True).stdout.decode()

    def text(self):
        return self.ocr(self.image())

    def expect(self, pattern, timeout=400):
        end = time.time() + timeout
        while time.time() < end:
            text = self.text()
            # OCR splits words of a proportional font now and then ("success ful"): spaces do not decide
            if re.search(pattern, ' '.join(text.split()), re.I) or re.search(pattern.replace(' ', ''), ''.join(text.split()), re.I):
                return text
            time.sleep(0.3)
        raise RuntimeError(f'"{pattern}" did not appear, the display shows:\n{text}')

    def expect_now(self, pattern):
        self.expect(pattern, 0.1)

    def highlighted(self, color, top, bottom, wide):
        """@returns text of the menu item or button drawn on the given background"""
        img = self.image()
        boxes = []
        for y in range(top, bottom, 2):
            row = [(x, y) for x in range(4, 236, 2) if all(abs(a - b) < 24 for a, b in zip(img.getpixel((x, y)), color))]
            # a bar, not just letters or a switch of the same color: a menu may have nothing selected yet
            boxes += row if len(row) > wide else []
        if not boxes:
            return ''
        xs, ys = [b[0] for b in boxes], [b[1] for b in boxes]
        crop = img.crop((min(xs) + 3, min(ys) + 2, max(xs) - 1, max(ys)))
        return self.ocr(crop).strip()

    def choose(self, pattern, reset, *bar):
        self.twist(reset)
        time.sleep(1)
        for _ in range(20):
            text = self.highlighted(*bar)
            if re.search(pattern, text, re.I):
                time.sleep(1)  # a late reaction to the last turn would select the next one
                if re.search(pattern, self.highlighted(*bar), re.I):
                    self.push()
                    return
            self.twist(-1)
            time.sleep(1)
        raise RuntimeError(f'cannot find "{pattern}", the last one was "{text}"')

    def select(self, pattern):
        self.choose(pattern, 24, (248, 252, 248), 24, 296, 60)

    def button(self, pattern):
        self.choose(pattern, 4, (248, 101, 24), 224, 312, 14)  # dialogs have them lower than errors of the MMU

    def start(self, file=''):
        """Between the power up and a running print"""
        steps = [('Hi, this is', lambda: self.push()), ('Run selftests', lambda: (self.twist(-1), self.push())),
                 ('Please complete.*Calib.*using', None), ('IGNORE|CALIBRATE', lambda: self.button('IGNORE')),
                 ('Scan me|Please complete', lambda: self.push()), ('PROJECTS', lambda: self.select(file or 'gcode')),
                 ('incompatib', lambda: self.button('PRINT')), ('Print Time', lambda: self.button('PRINT')),
                 ('Print +Preheat', lambda: self.home_print())]
        end = time.time() + 100
        while time.time() < end:
            text = self.text()
            if re.search('Remaining|Elapsed|TUNE|PAUSE|Tune|Finished|ERROR', text):
                return
            for pattern, do in steps:
                if do and re.search(pattern, text, re.I | re.S):
                    do()
                    time.sleep(0.8)
                    break
            else:
                time.sleep(0.3)
        raise RuntimeError(f'the print has not started, the display shows:\n{text}')

    def follow(self):
        path = os.path.join(self.run_dir, 'footer.png')
        last = seen = None
        while True:
            self.shot_now(path)
            text = self.ocr(Image.open(path).convert('RGB').crop((22, 274, 118, 298)))
            match = re.search(r'(\d+) ?/ ?(\d+)', text)
            target = int(match[2]) if match else 0
            # twice the same: a picture taken in the middle of drawing says anything
            if target == seen and target != last and 150 <= target <= 300:
                self.script(f'thermistor::Set({target})')
                print(time.strftime('%H:%M:%S'), 'nozzle', target, flush=True)
                last = target
            seen = target
            time.sleep(1)

    def home_print(self):
        self.twist(8)
        self.push()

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
        elif name == 'follow':
            self.follow()
        elif name in ('expect', 'expect_now', 'select', 'button', 'start'):
            getattr(self, name)(arg)
        else:
            self.script(text)


def png(img):
    import io
    out = io.BytesIO()
    img.save(out, 'PNG')
    return out.getvalue()


if __name__ == '__main__':
    sim = Sim(sys.argv[1])
    for a in sys.argv[2:]:
        sim.action(a)
