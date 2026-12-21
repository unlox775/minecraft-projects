from __future__ import annotations

import struct
import zlib
from pathlib import Path


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png(data: bytes) -> tuple[int, int, bytes]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a PNG file")
    offset = 8
    width = height = bit_depth = color_type = interlace = 0
    palette = b""
    trns = b""
    idat = bytearray()
    while offset + 8 <= len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        tag = data[offset + 4 : offset + 8]
        payload = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if tag == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", payload
            )
        elif tag == b"PLTE":
            palette = payload
        elif tag == b"tRNS":
            trns = payload
        elif tag == b"IDAT":
            idat.extend(payload)
        elif tag == b"IEND":
            break
    if interlace:
        raise ValueError("Interlaced PNG is not supported")
    if bit_depth not in (1, 2, 4, 8):
        raise ValueError(f"Unsupported PNG bit depth {bit_depth}")
    raw = zlib.decompress(bytes(idat))
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    bits_per_pixel = channels * bit_depth
    stride = (width * bits_per_pixel + 7) // 8
    bpp = max(1, (bits_per_pixel + 7) // 8)
    rows: list[bytearray] = []
    src = 0
    prev = bytearray(stride)
    for _ in range(height):
        filter_type = raw[src]
        src += 1
        row = bytearray(raw[src : src + stride])
        src += stride
        if filter_type == 1:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + left) & 255
        elif filter_type == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 255
        elif filter_type == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) // 2)) & 255
        elif filter_type == 4:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev[i]
                ul = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, up, ul)) & 255
        elif filter_type != 0:
            raise ValueError(f"Unsupported PNG filter {filter_type}")
        rows.append(row)
        prev = row

    rgba = bytearray(width * height * 4)
    for y, row in enumerate(rows):
        for x in range(width):
            i = (y * width + x) * 4
            if color_type == 3:
                index = _packed_sample(row, x, bit_depth)
                p = index * 3
                rgba[i] = palette[p]
                rgba[i + 1] = palette[p + 1]
                rgba[i + 2] = palette[p + 2]
                rgba[i + 3] = trns[index] if index < len(trns) else 255
            elif color_type == 0:
                gray = _packed_sample(row, x, bit_depth)
                transparent = len(trns) >= 2 and gray == trns[1]
                if bit_depth < 8:
                    gray = gray * 255 // ((1 << bit_depth) - 1)
                rgba[i : i + 3] = bytes((gray, gray, gray))
                rgba[i + 3] = 0 if transparent else 255
            elif color_type == 2:
                p = x * 3
                rgba[i : i + 3] = row[p : p + 3]
                transparent = (
                    len(trns) >= 6
                    and row[p] == trns[1]
                    and row[p + 1] == trns[3]
                    and row[p + 2] == trns[5]
                )
                rgba[i + 3] = 0 if transparent else 255
            elif color_type == 4:
                p = x * 2
                gray = row[p]
                rgba[i : i + 3] = bytes((gray, gray, gray))
                rgba[i + 3] = row[p + 1]
            elif color_type == 6:
                p = x * 4
                rgba[i : i + 4] = row[p : p + 4]
            else:
                raise ValueError(f"Unsupported PNG color type {color_type}")
    return width, height, bytes(rgba)


def _packed_sample(row: bytearray, x: int, bit_depth: int) -> int:
    if bit_depth == 8:
        return row[x]
    per_byte = 8 // bit_depth
    shift = (per_byte - 1 - (x % per_byte)) * bit_depth
    mask = (1 << bit_depth) - 1
    return (row[x // per_byte] >> shift) & mask


def write_png(path: Path, width: int, height: int, rgb: bytes) -> None:
    if len(rgb) != width * height * 3:
        raise ValueError("RGB buffer size does not match image dimensions")

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + rgb[y * width * 3 : (y + 1) * width * 3] for y in range(height))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def scale_nearest(rgb: bytes, width: int, height: int, factor: int) -> tuple[int, int, bytes]:
    if factor <= 1:
        return width, height, rgb
    out_w, out_h = width * factor, height * factor
    out = bytearray(out_w * out_h * 3)
    for y in range(out_h):
        src_y = y // factor
        for x in range(out_w):
            src_x = x // factor
            si = (src_y * width + src_x) * 3
            di = (y * out_w + x) * 3
            out[di : di + 3] = rgb[si : si + 3]
    return out_w, out_h, bytes(out)
