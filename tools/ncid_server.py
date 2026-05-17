#!/usr/bin/env python3
"""
Mayo NCID simulator — serves caller ID data from a JSON file over TCP.

Usage:
    python3 tools/ncid_server.py [--file tools/calls.json] [--port 3333]

The server behaves like a real ncidd instance:
  - On connect, sends all history records as CIDLOG: lines.
  - Then emits live records as CID: lines after each record's delay.
    Delay is seconds after the previous live event (or after startup for the first).
  - Supports multiple simultaneous clients.
  - Live events broadcast to all connected clients.

See tools/calls.json for the file format.
"""

import asyncio
import json
import argparse
from datetime import datetime


def ncid_line(prefix: str, record: dict) -> str:
    now = datetime.now()
    date = record.get("date", now.strftime("%m%d%Y"))
    time = record.get("time", now.strftime("%H%M"))
    number = record.get("number", "")
    name = record.get("name", "")
    return f"{prefix} *DATE*{date}*TIME*{time}*LINE*-*NMBR*{number}*MESG*NONE*NAME*{name}*\r\n"


class NCIDServer:
    def __init__(self, data: dict, port: int):
        self.history: list[dict] = data.get("history", [])
        self.live: list[dict] = data.get("live", [])
        self.port = port
        self.clients: set[asyncio.StreamWriter] = set()

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        addr = writer.get_extra_info("peername")
        print(f"+ client {addr}")
        self.clients.add(writer)
        try:
            for record in self.history:
                writer.write(ncid_line("CIDLOG:", record).encode())
            await writer.drain()
            await reader.read()  # wait for disconnect
        except (ConnectionResetError, BrokenPipeError):
            pass
        finally:
            self.clients.discard(writer)
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass
            print(f"- client {addr}")

    async def emit_live(self):
        for record in self.live:
            delay = record.get("delay", 0)
            if delay > 0:
                await asyncio.sleep(delay)
            line = ncid_line("CID:", record).encode()
            print(f"  -> {line.decode().strip()}")
            dead = set()
            for writer in list(self.clients):
                try:
                    writer.write(line)
                    await writer.drain()
                except Exception:
                    dead.add(writer)
            self.clients -= dead

    async def run(self):
        server = await asyncio.start_server(self.handle_client, "0.0.0.0", self.port)
        addrs = ", ".join(str(s.getsockname()) for s in server.sockets)
        print(f"NCID simulator listening on {addrs}")
        if self.live:
            print(f"  {len(self.history)} history record(s), {len(self.live)} live event(s) queued")
        async with server:
            await asyncio.gather(server.serve_forever(), self.emit_live())


def main():
    parser = argparse.ArgumentParser(description="Mayo NCID simulator")
    parser.add_argument("--file", default="tools/calls.json", help="Call data JSON file")
    parser.add_argument("--port", type=int, default=3333, help="TCP port (default 3333)")
    args = parser.parse_args()

    with open(args.file) as f:
        data = json.load(f)

    asyncio.run(NCIDServer(data, args.port).run())


if __name__ == "__main__":
    main()
