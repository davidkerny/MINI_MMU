#!/usr/bin/env python3
"""Inspect, verify and unpack Prusa Buddy .bbf firmware files.

  bbf_tool.py info    FILE.bbf [...]          header, hash check, TLV list, resource files
  bbf_tool.py extract FILE.bbf OUTDIR         firmware.bin + every TLV + unpacked tarballs

BBF layout (utils/pack_fw.py of Prusa-Firmware-Buddy, BBF version 2):
  64 B  signature (all zeros = unsigned, needs the broken appendix)
  32 B  SHA-256 of everything after the signature field and the hash itself
  480 B header: u32 image length, u8 major, minor, patch, u16 build, char[5] prerelease,
        u8 board, u8 printer type, u8 bbf version, u8 printer subversion, u8 printer version
  image, padding to 4 B, then TLV records: u8 type, u32 length, data
"""
import hashlib
import io
import sys
import tarfile
from pathlib import Path

PRINTERS = {1: 'MK4/MK3.5 family', 2: 'MINI', 3: 'XL', 4: 'iX', 5: 'MK3.5', 7: 'CORE One', 8: 'CORE One L'}
TLV = {1: 'RESOURCES_IMAGE', 2: 'RESOURCES_IMAGE_BLOCK_SIZE', 3: 'RESOURCES_IMAGE_BLOCK_COUNT',
       4: 'RESOURCES_IMAGE_HASH', 5: 'RESOURCES_BOOTLOADER_IMAGE', 6: 'RESOURCES_BOOTLOADER_IMAGE_BLOCK_SIZE',
       7: 'RESOURCES_BOOTLOADER_IMAGE_BLOCK_COUNT', 8: 'RESOURCES_BOOTLOADER_IMAGE_HASH',
       9: 'RESOURCES_TARBALL', 10: 'RESOURCES_TARBALL_DIGEST', 11: 'BOOTLOADER_TARBALL',
       12: 'BOOTLOADER_TARBALL_DIGEST'}


def parse(path):
    data = Path(path).read_bytes()
    sig, digest, body = data[:64], data[64:96], data[96:]
    hdr = body[:480]
    size = int.from_bytes(hdr[0:4], 'little')
    info = {
        'file': str(path), 'total': len(data), 'signed': any(sig), 'image_size': size,
        'version': f'{hdr[4]}.{hdr[5]}.{hdr[6]}', 'build': int.from_bytes(hdr[7:9], 'little'),
        'prerelease': hdr[9:14].rstrip(b'\0').decode('latin1'), 'board': hdr[14], 'printer_type': hdr[15],
        'bbf_version': hdr[16], 'printer_subversion': hdr[17], 'printer_version': hdr[18],
    }
    image = body[480:480 + size]
    # The digest covers header + image only; TLV payloads carry their own hashes.
    info['hash_ok'] = hashlib.sha256(hdr + image).digest() == digest
    tlvs, pos = [], 480 + size
    while pos + 5 <= len(body):
        kind, length = body[pos], int.from_bytes(body[pos + 1:pos + 5], 'little')
        if kind == 0 or pos + 5 + length > len(body):
            break
        tlvs.append((kind, body[pos + 5:pos + 5 + length]))
        pos += 5 + length
    info['trailing'] = len(body) - pos
    return info, image, tlvs


def tar_members(blob):
    with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
        for member in tar.getmembers():
            if member.isfile():
                yield member.name, tar.extractfile(member).read()


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ('info', 'extract'):
        sys.exit(__doc__)
    if sys.argv[1] == 'info':
        for path in sys.argv[2:]:
            info, _, tlvs = parse(path)
            print(f"\n{info['file']}  ({info['total']} B)")
            print(f"  version {info['version']}+{info['build']} prerelease={info['prerelease']!r}"
                  f"  printer={PRINTERS.get(info['printer_type'], info['printer_type'])}"
                  f" v{info['printer_version']}.{info['printer_subversion']}  bbf v{info['bbf_version']}")
            print(f"  image {info['image_size']} B  signed={info['signed']}  sha256 ok={info['hash_ok']}"
                  f"  trailing={info['trailing']} B")
            hashes = {k: v for k, v in tlvs}
            for kind, blob in tlvs:
                note = ''
                if kind in (9, 11):
                    good = hashlib.sha256(blob).digest() == hashes.get(kind + 1)
                    note = f'  digest ok={good}'
                elif len(blob) in (4, 32):
                    note = f'  {blob.hex()}'
                print(f'  TLV {kind:2} {TLV.get(kind, "?"):38} {len(blob):8} B{note}')
                if kind in (9, 11):
                    for name, content in tar_members(blob):
                        print(f'         {len(content):8} B  {name}  md5={hashlib.md5(content).hexdigest()[:12]}')
        return
    info, image, tlvs = parse(sys.argv[2])
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    (out / 'firmware.bin').write_bytes(image)
    for kind, blob in tlvs:
        name = TLV.get(kind, f'TLV_{kind}')
        (out / f'{name}.bin').write_bytes(blob)
        if kind in (9, 11):
            for member, content in tar_members(blob):
                target = (out / name.lower() / member.lstrip('/')).resolve()
                if not target.is_relative_to(out.resolve()):
                    sys.exit(f'refusing path outside {out}: {member}')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
    print(f"extracted {info['version']}+{info['build']} to {out}")


if __name__ == '__main__':
    main()
