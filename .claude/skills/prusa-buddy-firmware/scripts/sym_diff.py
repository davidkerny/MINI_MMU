#!/usr/bin/env python3
"""Attribute the flash cost of a feature: symbol-size diff of two ELFs.

Build the same preset twice (feature on / off), then:
  sym_diff.py ELF_WITH ELF_WITHOUT ['label=regex' ...] [--top N]

With LTO every object file ends up in ltrans units, so per-object numbers from
the map file are useless; symbol deltas are the reliable attribution. Anonymous
string literals have no symbol, so the sum of deltas is usually 1-2 KB short of
the real difference (compare with flash_used.py).
"""
import argparse
import collections
import re
import subprocess

CLONE = re.compile(r' \[clone [^\]]*\]|\.lto_priv\.\d+|\.constprop\.\d+|\.isra\.\d+|\.part\.\d+')


def symbols(elf):
    out = subprocess.run(['arm-none-eabi-nm', '-S', '-C', elf],
                         capture_output=True, text=True, check=True).stdout
    acc = collections.Counter()
    for line in out.splitlines():
        p = line.split(None, 3)
        if len(p) == 4 and p[2].lower() in 'trd':
            acc[CLONE.sub('', p[3])] += int(p[1], 16)
    return acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf_with')
    ap.add_argument('elf_without')
    ap.add_argument('groups', nargs='*', help="'label=regex', first match wins")
    ap.add_argument('--top', type=int, default=15)
    args = ap.parse_args()
    a, b = symbols(args.elf_with), symbols(args.elf_without)
    groups = [(g.split('=', 1)[0], re.compile(g.split('=', 1)[1])) for g in args.groups]
    acc = collections.Counter()
    items = collections.defaultdict(list)
    for name in set(a) | set(b):
        delta = a.get(name, 0) - b.get(name, 0)
        if not delta:
            continue
        label = next((lbl for lbl, rx in groups if rx.search(name)), 'other')
        acc[label] += delta
        items[label].append((delta, name))
    for label, total in acc.most_common():
        print(f'{total / 1024:8.1f} KB  {label}')
    print(f'{sum(acc.values()) / 1024:8.1f} KB  == sum of named symbol deltas')
    for label, _ in acc.most_common():
        print(f'\n## top {label}')
        for delta, name in sorted(items[label], reverse=True)[:args.top]:
            print(f'{delta:8d}  {name[:110]}')


if __name__ == '__main__':
    main()
