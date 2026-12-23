#!/usr/bin/env python3
"""Checks the texts of the errors in a finished build, English and translated: every one is found, those of the MMU fit the display and the fonts have all letters.

usage: check_texts.py <build directory> [language]
Reads what gets into the printer (the .mo file, by the same hash table as the firmware), not the .po file.
"""
import re
import struct
import sys
import textwrap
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


def problem(text, is_title):
    """@returns what is wrong with the text of an MMU error, None if it fits"""
    if is_title:
        return f'title of {len(text)} characters, 20 fit' if len(text) > 20 else None
    lines = sum(len(textwrap.wrap(line, 24, break_on_hyphens=False)) or 1 for line in text.split('\n'))
    return f'{lines} lines, 9 fit' if lines > 9 else None


fonts = (build / 'src/module/gui/font_data/fonts.gen').read_text()
letters = {chr(int(x, 16)) for x in re.findall(r'0x\w+', re.search(r'latin_and_accents_set\[\] = \{(.*?)\}', fonts, re.S)[1])} | {'\n'}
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
print(f'en + {lang}: {checked} texts checked, {bad} bad, {count} translations in the file')
sys.exit(bad > 0)
