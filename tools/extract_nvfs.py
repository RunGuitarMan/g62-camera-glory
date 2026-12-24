#!/usr/bin/env python3
"""Extract all 18 NVFS resource entries (JPEGs, WAVs, OSD tables) from G62 stock firmware."""
import os
import struct
import sys

NVFS_BASE = 0x7EC00
NVFS_COUNT = 18


def main():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rom_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(repo, "firmware/stock/G62_20260807-V1.0_backup.bin")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(repo, "assets/stock_extracted")
    os.makedirs(out_dir, exist_ok=True)

    rom = open(rom_path, "rb").read()
    print(f"NVFS table @ {hex(NVFS_BASE)} ({NVFS_COUNT} entries):")
    for idx in range(NVFS_COUNT):
        rel_off, size = struct.unpack("<II", rom[NVFS_BASE + idx * 8 : NVFS_BASE + (idx + 1) * 8])
        abs_off = NVFS_BASE + rel_off
        blob = rom[abs_off : abs_off + size]
        ext = "bin"
        if blob.startswith(b"\xff\xd8\xff"):
            ext = "jpg"
        elif blob.startswith(b"RIFF") and blob[8:12] == b"WAVE":
            ext = "wav"
        fname = f"res_{idx:02d}_{hex(abs_off)}.{ext}"
        open(os.path.join(out_dir, fname), "wb").write(blob)
        print(f"  [{idx:02d}] offset={hex(abs_off)} size={size:6d} B -> {fname}")


if __name__ == "__main__":
    main()
