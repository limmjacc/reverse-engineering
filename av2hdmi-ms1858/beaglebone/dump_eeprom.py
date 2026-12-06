#!/usr/bin/env python3
"""Read the T24C08A EEPROM (U13) over I2C from a BeagleBone Black. Read-only.

A 24C08 holds 1 KB as four 256-byte blocks at I2C addresses 0x50 to 0x53. This reads
each block twice and stops if the two reads differ, then writes one 1,024-byte image.
It never writes to the EEPROM.

Wiring (board UNPOWERED, BBB at 3.3 V; do not use the Nano, it drives 5 V):
    U13 pin 4 (GND) -> P9_1  (GND)
    U13 pin 5 (SDA) -> P9_20 (I2C2_SDA)
    U13 pin 6 (SCL) -> P9_19 (I2C2_SCL)
    U13 pin 8 (VCC) -> P9_3  (3.3 V)
I2C2 is /dev/i2c-2 on the stock image and already has pull-ups.

In circuit, the 3.3 V you feed U13 also reaches the MS1858S through the shared rail.
If the read fails or the BBB's 3.3 V sags, lift U13 or cut its VCC instead.

Usage:
    sudo apt install i2c-tools            # optional, for the i2cdetect check below
    i2cdetect -y -r 2                      # expect 50 51 52 53
    python3 -I dump_eeprom.py [--bus 2] [--out u13_t24c08a.bin]
"""
import argparse
import fcntl
import hashlib
import sys

I2C_SLAVE = 0x0703
BLOCKS = (0x50, 0x51, 0x52, 0x53)
BLOCK_SIZE = 256


def read_block(dev, addr):
    fcntl.ioctl(dev, I2C_SLAVE, addr)
    dev.write(bytes([0x00]))  # set the word address to the start of the block
    data = dev.read(BLOCK_SIZE)  # sequential read wraps within the block
    if len(data) != BLOCK_SIZE:
        raise IOError(f"short read at 0x{addr:02X}: {len(data)} bytes")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bus", type=int, default=2)
    ap.add_argument("--out", default="u13_t24c08a.bin")
    args = ap.parse_args()

    image = bytearray()
    with open(f"/dev/i2c-{args.bus}", "r+b", buffering=0) as dev:
        for addr in BLOCKS:
            first, second = read_block(dev, addr), read_block(dev, addr)
            if first != second:
                sys.exit(f"block 0x{addr:02X} read differently twice; check wiring and power")
            image += first
            print(f"block 0x{addr:02X}: ok")

    with open(args.out, "wb") as f:
        f.write(image)
    print(f"wrote {len(image)} bytes to {args.out}")
    print(f"sha256 {hashlib.sha256(image).hexdigest()}")
    if image == b"\xff" * len(image) or image == b"\x00" * len(image):
        print("warning: image is blank; the chip may not be powered or connected")


if __name__ == "__main__":
    main()
