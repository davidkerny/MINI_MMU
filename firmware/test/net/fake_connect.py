#!/usr/bin/env python3
"""Prusa Connect for the simulator: accepts the printer, logs what it says, sends it commands.

    fake_connect.py <port> <dir>

Everything from the printer goes to <dir>/connect.log. Every line written to <dir>/connect.cmd is sent as a JSON command:

    echo '{"command": "SEND_INFO"}' >> run/connect.cmd

The printer finds it with this in prusa_printer_settings.ini on the USB stick (Settings > Network > Prusa Connect > Load Settings):

    [service::connect]
    hostname = 10.0.2.2
    port = <port>
    tls = false
    token = 12345678901234567890
"""
import base64
import hashlib
import os
import socket
import sys
import time


def accept(conn):
    head = b""
    while b"\r\n\r\n" not in head:
        head += conn.recv(4096) or sys.exit("closed")
    lines = head.decode().split("\r\n")
    headers = {k.lower(): v for k, v in (line.split(": ", 1) for line in lines[1:] if ": " in line)}
    key = base64.b64encode(hashlib.sha1((headers.get("sec-websocket-key", "") + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest())
    conn.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + key
                 + b"\r\nSec-WebSocket-Protocol: prusa-connect\r\n\r\n")
    return lines[0]


def serve(conn, log, commands):
    log("#", accept(conn))
    conn.settimeout(0.1)
    data, message, number = b"", b"", 1
    while True:
        for line in commands.read().splitlines():
            log(">", line)
            body = b"J%08x" % number + line.encode()
            number += 1
            conn.sendall(b"\x81" + (bytes([len(body)]) if len(body) < 126 else b"\x7e" + len(body).to_bytes(2, "big")) + body)
        try:
            part = conn.recv(65536)
            if not part:
                return
            data += part
        except socket.timeout:
            continue
        while len(data) >= 2:
            size, pos = data[1] & 0x7F, 2
            if size == 126:
                size, pos = int.from_bytes(data[2:4], "big"), 4
            if len(data) < pos + 4 + size:
                break
            mask, body = data[pos:pos + 4], data[pos + 4:pos + 4 + size]
            body = bytes(b ^ mask[i % 4] for i, b in enumerate(body))
            opcode, last = data[0] & 15, data[0] & 0x80
            data = data[pos + 4 + size:]
            if opcode == 9:
                conn.sendall(b"\x8a" + bytes([len(body)]) + body)
            elif opcode < 3:
                message += body
                if last:
                    log("<", message.decode(errors="replace"))
                    message = b""


def main():
    port, run = int(sys.argv[1]), sys.argv[2]
    open(os.path.join(run, "connect.cmd"), "w").close()
    commands = open(os.path.join(run, "connect.cmd"))
    out = open(os.path.join(run, "connect.log"), "w")

    def log(mark, text):
        print(f"{time.time() - start:9.3f} {mark} {text}", file=out, flush=True)

    start = time.time()
    server = socket.create_server(("127.0.0.1", port))
    while True:
        conn, _ = server.accept()
        try:
            serve(conn, log, commands)
        except OSError as error:
            log("#", str(error))
        log("#", "disconnected")
        conn.close()


main()
