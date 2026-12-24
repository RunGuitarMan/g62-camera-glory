#!/usr/bin/env python3
"""Patch WELCOME and GOODBYE 160x80 splash images into G62 stock ROM and generate DestBin.bin."""
import hashlib
import os
import struct
import sys

from encode_hw_jpeg import encode_fitting_slot

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK_ROM = os.path.join(REPO_ROOT, "firmware/stock/G62_20260807-V1.0_backup.bin")
OUT_FULL = os.path.join(REPO_ROOT, "firmware/glory/G62_20260807-V1.0_TBANK_GLORY.bin")
OUT_SD = os.path.join(REPO_ROOT, "firmware/glory/DestBin.bin")

GOODBYE_OFF, GOODBYE_MAX = 0x9A4A0, 2969
WELCOME_OFF, WELCOME_MAX = 0x9B039, 3705


def main():
    default_welcome = os.path.join(REPO_ROOT, "assets/glory_splashes/welcome_160x80.png")
    default_goodbye = os.path.join(REPO_ROOT, "assets/glory_splashes/goodbye_160x80.png")
    welcome_img = sys.argv[1] if len(sys.argv) > 1 else default_welcome
    goodbye_img = sys.argv[2] if len(sys.argv) > 2 else default_goodbye

    stock = bytearray(open(STOCK_ROM, "rb").read())
    assert len(stock) == 1048576 and stock[4:8] == b"BLDR"

    qw, welcome_jpg = encode_fitting_slot(welcome_img, WELCOME_MAX)
    qb, goodbye_jpg = encode_fitting_slot(goodbye_img, GOODBYE_MAX)
    print(f"WELCOME: Q={qw}, {len(welcome_jpg)}/{WELCOME_MAX} B")
    print(f"GOODBYE: Q={qb}, {len(goodbye_jpg)}/{GOODBYE_MAX} B")

    if os.path.abspath(welcome_img) == os.path.abspath(default_welcome):
        open(os.path.join(REPO_ROOT, "assets/glory_splashes/welcome_160x80_hw.jpg"), "wb").write(welcome_jpg)
    if os.path.abspath(goodbye_img) == os.path.abspath(default_goodbye):
        open(os.path.join(REPO_ROOT, "assets/glory_splashes/goodbye_160x80_hw.jpg"), "wb").write(goodbye_jpg)

    patched = bytearray(stock)
    patched[0x7EC54:0x7EC58] = struct.pack("<I", len(goodbye_jpg))
    patched[0x7EC5C:0x7EC60] = struct.pack("<I", len(welcome_jpg))
    patched[GOODBYE_OFF : GOODBYE_OFF + GOODBYE_MAX] = goodbye_jpg + b"\xff" * (GOODBYE_MAX - len(goodbye_jpg))
    patched[WELCOME_OFF : WELCOME_OFF + WELCOME_MAX] = welcome_jpg + b"\xff" * (WELCOME_MAX - len(welcome_jpg))

    os.makedirs(os.path.dirname(OUT_FULL), exist_ok=True)
    open(OUT_FULL, "wb").write(patched)

    sd_img = bytearray(patched[:0xC0000])
    assert sd_img[0x6488A:0x64897] == b"20260807-V1.0"
    sd_img[0x6488A:0x64897] = b"20260807-V1.1"
    open(OUT_SD, "wb").write(sd_img)

    print(f"Full 1MB image : {OUT_FULL} (sha256={hashlib.sha256(patched).hexdigest()[:16]}...)")
    print(f"SD DestBin.bin : {OUT_SD} ({len(sd_img)} B, sha256={hashlib.sha256(sd_img).hexdigest()[:16]}...)")


if __name__ == "__main__":
    main()
