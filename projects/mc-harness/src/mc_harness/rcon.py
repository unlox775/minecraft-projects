from __future__ import annotations

import socket
import struct
import time


class RconError(RuntimeError):
    pass


def _pack(req_id: int, req_type: int, payload: str) -> bytes:
    body = struct.pack("<ii", req_id, req_type) + payload.encode("utf-8") + b"\x00\x00"
    return struct.pack("<i", len(body)) + body


def _recv_packet(sock: socket.socket) -> tuple[int, int, str]:
    header = _recv_exact(sock, 4)
    (length,) = struct.unpack("<i", header)
    body = _recv_exact(sock, length)
    req_id, req_type = struct.unpack("<ii", body[:8])
    payload = body[8:-2].decode("utf-8", "replace")
    return req_id, req_type, payload


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        piece = sock.recv(size - len(chunks))
        if not piece:
            raise RconError("RCON connection closed")
        chunks.extend(piece)
    return bytes(chunks)


class RconClient:
    def __init__(self, host: str, port: int, password: str, timeout: float = 30.0) -> None:
        self.host = host
        self.port = port
        self.password = password
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self.req_id = 1

    def __enter__(self) -> "RconClient":
        self.connect()
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def connect(self) -> None:
        deadline = time.time() + 30
        last_error: Exception | None = None
        while time.time() < deadline:
            try:
                sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
                sock.settimeout(self.timeout)
                self.sock = sock
                self.req_id = 1
                sock.sendall(_pack(self.req_id, 3, self.password))
                req_id, _, _ = _recv_packet(sock)
                if req_id == -1:
                    raise RconError("RCON authentication failed")
                return
            except OSError as exc:
                last_error = exc
                time.sleep(0.4)
        raise RconError(f"Could not connect to RCON {self.host}:{self.port}: {last_error}")

    def command(self, command: str) -> str:
        if self.sock is None:
            raise RconError("RCON is not connected")
        self.req_id += 1
        self.sock.sendall(_pack(self.req_id, 2, command))
        _, _, payload = _recv_packet(self.sock)
        return payload

    def close(self) -> None:
        if self.sock is not None:
            self.sock.close()
            self.sock = None
