#!/usr/bin/env python3
"""Checks the texts of the errors in a finished build, English and translated: every one is found, those of the MMU fit the display and the font has all letters.

The GUI version measures in pixels of Buza Sans, the room is that of the MMU error screen: title 236 px, text 144 px high,
in the normal letters (8 lines of 220 px) when it fits, otherwise in the small ones (11 lines of 216 px), as the firmware chooses.

usage: check_texts.py <build directory> [language]
Reads what gets into the printer (the .mo file, by the same hash table as the firmware), not the .po file.
"""
import re
import struct
import sys
from pathlib import Path

build, lang = Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else 'cs'
mo = (build / f'src/resources/{lang}.mo').read_bytes()
magic, _, count, originals, translations, hash_size, hash_offset = struct.unpack_from('<7I', mo)
assert magic == 0x950412de


def string(table, index):
    length, position = struct.unpack_from('<2I', mo, table + 8 * index)
    return mo[position:position + length].decode()


def translate(text):  # see gettext_hash_table::getIndexOfKey()
    value = 0
    for byte in text.encode():
        value = ((value << 4) + byte) & 0xffffffff
        top = value & 0xf0000000
        if top:
            value ^= (top >> 24) ^ top
    position, step = value % hash_size, 1 + value % (hash_size - 2)
    while index := struct.unpack_from('<I', mo, hash_offset + 4 * position)[0]:
        if string(originals, index - 1) == text:
            return string(translations, index - 1)
        position = (position + step) % hash_size
    return None


gen = (build.parents[1] / 'src/module/gui/font_data/buza_sans/letters.gen').read_text()  # <sources>/build/<preset>
def advances(name):
    body = re.search(name + r'_glyphs\[\] = \{(.*?)\};', gen, re.S)[1]
    return {chr(int(c, 16)): int(l) + int(w) + int(r) for _, w, _, _, l, r, c in re.findall(r'\{ (\d+), (\d+), (\d+), (\d+), (\d+), (\d+) \}, // U\+(\w+)', body)}
small, normal = advances('buza_sans_small'), advances('buza_sans_normal')
letters = set(small) | {'\n'}
widest = {'title': 0, 'line': 0, 'lines': 0, 'normal': 0}

def width(text, font):
    return sum(font[c] for c in text)

def wrap(line, font, room):
    rows, row = [], ''
    for word in line.split(' '):
        candidate = (row + ' ' + word) if row else word
        if width(candidate, font) <= room or not row:
            row = candidate
        else:
            rows.append(row); row = word
    return rows + [row]

def problem(text, is_title):
    """@returns what is wrong with the text of an MMU error, None if it fits"""
    if is_title:
        w = width(text, normal); widest['title'] = max(widest['title'], w)
        return f'title {w} px, 236 fit' if w > 236 else None
    # as the firmware does: the normal letters when the text fits in 144 px, otherwise the small ones
    if len([r for line in text.split('\n') for r in wrap(line, normal, 220)]) <= 144 // 18:
        widest['normal'] += 1
        return None
    rows = [r for line in text.split('\n') for r in wrap(line, small, 216)]
    widest['lines'] = max(widest['lines'], len(rows)); widest['line'] = max(widest['line'], max(width(r, small) for r in rows))
    return f'{len(rows)} lines, {144 // 13} fit' if len(rows) > 144 // 13 else None
bad = checked = 0
for name, mmu in (('error_list_mmu.hpp', True), ('error_list.hpp', False)):
    source = (build / 'lib/error_codes' / name).read_text()
    for title, text, code in re.findall(r'N_\("((?:[^"\\]|\\.)*)"\),\s*N_\("((?:[^"\\]|\\.)*)"\),\s*ErrCode::(\w+)', source):
        for original, is_title in ((title, True), (text, False)):
            original = original.replace('\\n', '\n').replace('\\"', '"')
            translated = translate(original)
            for shown in (original, translated):
                checked += 1
                if shown is None:
                    wrong = f'not translated: {original}'
                elif not set(shown) <= letters:
                    wrong = f'no letters {set(shown) - letters}: {shown}'
                elif mmu and (what := problem(shown, is_title)):
                    wrong = f'{what}: {shown}'
                else:
                    continue
                bad += 1
                print(f'{code}: {wrong}')
print(f"widest title {widest['title']} px, {widest['normal']} texts in the normal letters, the rest small: widest line {widest['line']} px, most lines {widest['lines']}")
print(f'en + {lang}: {checked} texts checked, {bad} bad, {count} translations in the file')
sys.exit(bad > 0)
