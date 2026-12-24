#!/usr/bin/env python3
"""Baseline JPEG 160x80 YUV 4:2:2 (MCU 16x8, samp 0x21/0x11/0x11) encoder for Buildwin JT5295 hardware MJPEG."""
import math
import os
import struct
import subprocess

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK_ROM = os.path.join(REPO_ROOT, "firmware/stock/G62_20260807-V1.0_backup.bin")

STD_LUMA_QT = [
    16, 11, 10, 16, 24, 40, 51, 61,
    12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56,
    14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77,
    24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101,
    72, 92, 95, 98, 112, 100, 103, 99,
]
STD_CHROMA_QT = [
    17, 18, 24, 47, 99, 99, 99, 99,
    18, 21, 26, 66, 99, 99, 99, 99,
    24, 26, 56, 99, 99, 99, 99, 99,
    47, 66, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
]
ZIGZAG = [
     0,  1,  5,  6, 14, 15, 27, 28,
     2,  4,  7, 13, 16, 26, 29, 42,
     3,  8, 12, 17, 25, 30, 41, 43,
     9, 11, 18, 24, 31, 40, 44, 53,
    10, 19, 23, 32, 39, 45, 52, 54,
    20, 22, 33, 38, 46, 51, 55, 60,
    21, 34, 37, 47, 50, 56, 59, 61,
    35, 36, 48, 49, 57, 58, 62, 63,
]
ZIG_TO_RASTER = [0] * 64
for r_i, z_i in enumerate(ZIGZAG):
    ZIG_TO_RASTER[z_i] = r_i

COS_M = [
    [math.cos((2 * x + 1) * u * math.pi / 16.0) * (1.0 / math.sqrt(2.0) if u == 0 else 1.0) * 0.5 for x in range(8)]
    for u in range(8)
]


def _load_stock_segments():
    rom = open(STOCK_ROM, "rb").read()
    stock_jpg = rom[0x9B039 : 0x9B039 + 3705]
    ffc4_pos = stock_jpg.find(b"\xff\xc4")
    ffc4_len = struct.unpack(">H", stock_jpg[ffc4_pos + 2 : ffc4_pos + 4])[0]
    ffc4 = stock_jpg[ffc4_pos : ffc4_pos + 2 + ffc4_len]
    jfif_and_com = stock_jpg[2 : 2 + 18 + 33]
    return jfif_and_com, ffc4


def _parse_huffman(ffc4_seg):
    tables, i = {}, 4
    while i < len(ffc4_seg):
        tc_th = ffc4_seg[i]
        i += 1
        counts = list(ffc4_seg[i : i + 16])
        i += 16
        code, lut = 0, {}
        for bits in range(1, 17):
            for _ in range(counts[bits - 1]):
                lut[ffc4_seg[i]] = (code, bits)
                i += 1
                code += 1
            code <<= 1
        tables[tc_th] = lut
    return tables


def _fdct8x8(block):
    tmp = [[sum(block[y][x] * COS_M[u][x] for x in range(8)) for u in range(8)] for y in range(8)]
    return [sum(tmp[y][u] * COS_M[v][y] for y in range(8)) for v in range(8) for u in range(8)]


def _scale_qt(base_qt, quality):
    s = (5000 // quality) if quality < 50 else (200 - quality * 2)
    qt_r = [max(1, min(255, (v * s + 50) // 100)) for v in base_qt]
    qt_z = [qt_r[ZIG_TO_RASTER[z]] for z in range(64)]
    return qt_r, qt_z


def _bit_cat(val):
    if val == 0:
        return 0, 0
    nb = abs(val).bit_length()
    return nb, (val if val > 0 else ((1 << nb) - 1 + val))


def load_rgb_160x80(img_path):
    bmp_path = img_path + ".tmp.bmp"
    subprocess.run(
        ["/usr/bin/sips", "-z", "80", "160", "-s", "format", "bmp", img_path, "--out", bmp_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    bmp = open(bmp_path, "rb").read()
    os.remove(bmp_path)
    off = struct.unpack("<I", bmp[10:14])[0]
    w, h = struct.unpack("<ii", bmp[18:26])
    bpp = struct.unpack("<H", bmp[28:30])[0]
    top_down, ah, step = h < 0, abs(h), bpp // 8
    stride = ((w * bpp + 31) // 32) * 4
    rgb = [[[0, 0, 0] for _ in range(w)] for _ in range(ah)]
    for y in range(ah):
        base = off + (y if top_down else (ah - 1 - y)) * stride
        for x in range(w):
            p = base + x * step
            rgb[y][x] = (bmp[p + 2], bmp[p + 1], bmp[p])
    return w, ah, rgb


def encode_hw_jpeg_422(img_path, quality=88):
    jfif_com, stock_ffc4 = _load_stock_segments()
    huff = _parse_huffman(stock_ffc4)
    w, h, rgb = load_rgb_160x80(img_path)
    assert (w, h) == (160, 80)

    Y = [[0.0] * w for _ in range(h)]
    Cb = [[0.0] * w for _ in range(h)]
    Cr = [[0.0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b = rgb[y][x]
            Y[y][x] = 0.299 * r + 0.587 * g + 0.114 * b - 128.0
            Cb[y][x] = -0.168736 * r - 0.331264 * g + 0.5 * b
            Cr[y][x] = 0.5 * r - 0.418688 * g - 0.081312 * b

    qtL_r, qtL_z = _scale_qt(STD_LUMA_QT, quality)
    qtC_r, qtC_z = _scale_qt(STD_CHROMA_QT, quality)
    bit_buf, bit_cnt, scan = 0, 0, bytearray()

    def put_bits(val, nbits):
        nonlocal bit_buf, bit_cnt
        bit_buf = (bit_buf << nbits) | (val & ((1 << nbits) - 1))
        bit_cnt += nbits
        while bit_cnt >= 8:
            bit_cnt -= 8
            byte = (bit_buf >> bit_cnt) & 0xFF
            scan.append(byte)
            if byte == 0xFF:
                scan.append(0x00)

    def encode_block(coeffs_r, qt_r, dc_lut, ac_lut, prev_dc):
        zz = [int(round(coeffs_r[ZIG_TO_RASTER[z]] / qt_r[ZIG_TO_RASTER[z]])) for z in range(64)]
        cat, vbits = _bit_cat(zz[0] - prev_dc)
        put_bits(*dc_lut[cat])
        if cat:
            put_bits(vbits, cat)
        zrun = 0
        for v in zz[1:]:
            if v == 0:
                zrun += 1
            else:
                while zrun >= 16:
                    put_bits(*ac_lut[0xF0])
                    zrun -= 16
                cat, vbits = _bit_cat(v)
                put_bits(*ac_lut[(zrun << 4) | cat])
                put_bits(vbits, cat)
                zrun = 0
        if zrun > 0:
            put_bits(*ac_lut[0x00])
        return zz[0]

    dcY = dcCb = dcCr = 0
    for my in range(0, h, 8):
        for mx in range(0, w, 16):
            y0 = [[Y[my + r][mx + c] for c in range(8)] for r in range(8)]
            y1 = [[Y[my + r][mx + 8 + c] for c in range(8)] for r in range(8)]
            cb = [[0.5 * (Cb[my + r][mx + 2 * c] + Cb[my + r][mx + 2 * c + 1]) for c in range(8)] for r in range(8)]
            cr = [[0.5 * (Cr[my + r][mx + 2 * c] + Cr[my + r][mx + 2 * c + 1]) for c in range(8)] for r in range(8)]
            dcY = encode_block(_fdct8x8(y0), qtL_r, huff[0x00], huff[0x10], dcY)
            dcY = encode_block(_fdct8x8(y1), qtL_r, huff[0x00], huff[0x10], dcY)
            dcCb = encode_block(_fdct8x8(cb), qtC_r, huff[0x01], huff[0x11], dcCb)
            dcCr = encode_block(_fdct8x8(cr), qtC_r, huff[0x01], huff[0x11], dcCr)

    if bit_cnt > 0:
        put_bits((1 << (8 - bit_cnt)) - 1, 8 - bit_cnt)

    return (
        b"\xff\xd8"
        + jfif_com
        + b"\xff\xdb\x00\x84"
        + bytes([0x00] + qtL_z + [0x01] + qtC_z)
        + stock_ffc4
        + b"\xff\xc0\x00\x11\x08"
        + struct.pack(">HHB", h, w, 3)
        + b"\x01\x21\x00\x02\x11\x01\x03\x11\x01"
        + b"\xff\xda\x00\x0c\x03\x01\x00\x02\x11\x03\x11\x00\x3f\x00"
        + bytes(scan)
        + b"\xff\xd9"
    )


def encode_fitting_slot(img_path, max_bytes):
    for q in range(96, 35, -1):
        jpg = encode_hw_jpeg_422(img_path, q)
        if len(jpg) <= max_bytes:
            return q, jpg
    raise RuntimeError(f"Cannot fit {img_path} into {max_bytes} bytes")
