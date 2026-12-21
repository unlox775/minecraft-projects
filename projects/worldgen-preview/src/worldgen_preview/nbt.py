from __future__ import annotations

import struct
from typing import Any


class NbtReader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.i = 0

    def u8(self) -> int:
        value = self.data[self.i]
        self.i += 1
        return value

    def i8(self) -> int:
        return struct.unpack(">b", bytes([self.u8()]))[0]

    def i16(self) -> int:
        value = struct.unpack(">h", self.data[self.i : self.i + 2])[0]
        self.i += 2
        return value

    def u16(self) -> int:
        value = struct.unpack(">H", self.data[self.i : self.i + 2])[0]
        self.i += 2
        return value

    def i32(self) -> int:
        value = struct.unpack(">i", self.data[self.i : self.i + 4])[0]
        self.i += 4
        return value

    def i64(self) -> int:
        value = struct.unpack(">q", self.data[self.i : self.i + 8])[0]
        self.i += 8
        return value

    def f32(self) -> float:
        value = struct.unpack(">f", self.data[self.i : self.i + 4])[0]
        self.i += 4
        return value

    def f64(self) -> float:
        value = struct.unpack(">d", self.data[self.i : self.i + 8])[0]
        self.i += 8
        return value

    def name(self) -> str:
        length = self.u16()
        text = self.data[self.i : self.i + length].decode("utf-8", "replace")
        self.i += length
        return text

    def parse(self, tag: int) -> Any:
        if tag == 1:
            return self.i8()
        if tag == 2:
            return self.i16()
        if tag == 3:
            return self.i32()
        if tag == 4:
            return self.i64()
        if tag == 5:
            return self.f32()
        if tag == 6:
            return self.f64()
        if tag == 7:
            length = self.i32()
            value = self.data[self.i : self.i + length]
            self.i += length
            return value
        if tag == 8:
            return self.name()
        if tag == 9:
            inner = self.u8()
            length = self.i32()
            return [self.parse(inner) for _ in range(length)]
        if tag == 10:
            out: dict[str, Any] = {}
            while True:
                inner = self.u8()
                if inner == 0:
                    return out
                key = self.name()
                out[key] = self.parse(inner)
        if tag == 11:
            length = self.i32()
            return [self.i32() for _ in range(length)]
        if tag == 12:
            length = self.i32()
            return [self.i64() for _ in range(length)]
        raise ValueError(f"Unsupported NBT tag {tag}")


def load_nbt(data: bytes) -> dict[str, Any]:
    reader = NbtReader(data)
    tag = reader.u8()
    reader.name()
    value = reader.parse(tag)
    if not isinstance(value, dict):
        raise ValueError("NBT root is not a compound")
    return value
