#!/usr/bin/env python3
"""Sum sizes of code/data symbols of an ELF by regex groups.

Usage: sym_sizes.py ELF 'label=regex' ['label=regex' ...] [--top N]

Each symbol (demangled, LTO clone suffixes stripped) is counted in the FIRST
matching group only. --top lists the biggest symbols of every group, which is
the way to catch false positives: e.g. "snake" in Buddy FW 9.x is the
Calibrations & Tests sequence (SelftestSnake) and the G26 pattern, not a game.

Example:
  sym_sizes.py firmware 'mbedTLS=mbedtls|^ssl_|x509' 'Connect=connect_client' \
      'PrusaLink=nhttp|link_content' 'fonts=font_data' --top 5
"""
import argparse
import collections
import re
import subprocess

CLONE = re.compile(r' \[clone [^\]]*\]|\.lto_priv\.\d+|\.constprop\.\d+|\.isra\.\d+|\.part\.\d+')


def symbols(elf):
    out = subprocess.run(['arm-none-eabi-nm', '-S', '-C', elf],
                         capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        p = line.split(None, 3)
        if len(p) == 4 and p[2].lower() in 'trd':
            yield CLONE.sub('', p[3]), int(p[1], 16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf')
    ap.add_argument('groups', nargs='+', help="'label=regex'")
    ap.add_argument('--top', type=int, default=0)
    args = ap.parse_args()
    groups = [(g.split('=', 1)[0], re.compile(g.split('=', 1)[1])) for g in args.groups]
    acc = collections.Counter()
    top = collections.defaultdict(list)
    for name, size in symbols(args.elf):
        for label, rx in groups:
            if rx.search(name):
                acc[label] += size
                top[label].append((size, name))
                break
    for label, _ in groups:
        print(f'{acc[label] / 1024:8.1f} KB  {label}')
        for size, name in sorted(top[label], reverse=True)[:args.top]:
            print(f'            {size:7d}  {name[:110]}')


if __name__ == '__main__':
    main()
