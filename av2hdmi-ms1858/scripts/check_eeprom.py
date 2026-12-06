#!/usr/bin/env python3
"""Check an EEPROM image against the published MS1858E overlay layout.

The layout comes from the MS1858E-Reverse-Engineering project (docs/EEPROM.md). It is
not confirmed for the MS1858S in this box, which is the point of running this:
    0x00-0x09  magic "MSES8858SE"
    0x0A-0x0B  overlay code length, big-endian (stock MS1858E: 0x0310)
    0x0C       I2C address byte (0xA0)
    0x40...    overlay code, length bytes; EEPROM offset == 8051 code address
    then       header checksum = sum(0x0A..0x35) & 0xFFFF, big-endian
    then       code checksum   = sum(code) & 0xFFFF, big-endian
That project's README and EEPROM.md disagree on where the code checksum sits, so both
checksums are searched for in the two bytes after the code and the two after that.

Usage:
    python3 -I scripts/check_eeprom.py u13_t24c08a.bin [--code-out overlay.bin]
"""
import argparse
import sys

MAGIC = b"MSES8858SE"
CODE_START = 0x40


def be16(b, off):
    return (b[off] << 8) | b[off + 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--code-out", help="write the overlay code to this file for Ghidra (8051)")
    args = ap.parse_args()

    img = open(args.image, "rb").read()
    print(f"{args.image}: {len(img)} bytes")
    print("first 16 bytes:", img[:16].hex(" "))

    if img[: len(MAGIC)] != MAGIC:
        print(f"no {MAGIC.decode()} magic: this is not the MS1858E layout (or the read is bad)")
        sys.exit(1)
    print("magic: MSES8858SE found")

    length = be16(img, 0x0A)
    print(f"overlay length: 0x{length:04X} ({length} bytes), I2C addr byte: 0x{img[0x0C]:02X}")
    end = CODE_START + length
    if end + 4 > len(img):
        sys.exit("overlay length runs past the end of the image")

    hdr_sum = sum(img[0x0A:0x36]) & 0xFFFF
    code_sum = sum(img[CODE_START:end]) & 0xFFFF
    stored = (be16(img, end), be16(img, end + 2))
    print(f"computed header checksum 0x{hdr_sum:04X}, code checksum 0x{code_sum:04X}")
    print(f"stored after code: 0x{stored[0]:04X} 0x{stored[1]:04X}")
    for name, value in (("header", hdr_sum), ("code", code_sum)):
        where = [f"0x{end + 2 * i:03X}" for i, s in enumerate(stored) if s == value]
        print(f"  {name} checksum: {'matches at ' + ', '.join(where) if where else 'NOT FOUND'}")

    tail = img[end + 4 :]
    print(f"bytes after checksums: {len(tail)}, non-0xFF: {sum(b != 0xFF for b in tail)}")

    if args.code_out:
        with open(args.code_out, "wb") as f:
            f.write(img[CODE_START:end])
        print(f"wrote overlay code to {args.code_out}; load in Ghidra as 8051 at base 0x0040")


if __name__ == "__main__":
    main()
