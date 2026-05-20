#!/usr/bin/env python3
"""
Mayo orchestration daemon.

Cycle:
  1. Wait for a network IP address, then blink it continuously on the ACT LED
  2. Wait for /dev/mayo-modem (USB voice modem via udev symlink)
  3. Run decode_caller_id.py, watching its stdout for decoded caller ID
  4. Broadcast call records over TCP to all connected clients
  5. If the modem disappears or the decoder exits, go back to step 2

Run as a service:
    systemctl start mayo

Or manually:
    python orchestrate.py

To inject a test call into the running service:
    sudo systemctl kill -s SIGUSR1 mayo
    # or without systemd:
    kill -USR1 $(pgrep -f orchestrate.py)
"""

import json
import os
import queue
import select
import signal
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blink_ip import wait_for_ip, blink_ip

MODEM       = Path("/dev/mayo-modem")
SCRIPTS     = Path(__file__).parent
POLL_SEC = 1
TCP_PORT = 3333


def log(msg: str):
    print(msg, file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------
# Caller ID TCP server
# ---------------------------------------------------------------------------

def _format_line(prefix: str, record: dict) -> str:
    ts = datetime.fromisoformat(record["timestamp"])
    number = record.get("number", "")
    name = record.get("name", "")
    return (
        f"{prefix} *DATE*{ts.strftime('%m%d%Y')}*TIME*{ts.strftime('%H%M')}"
        f"*LINE*-*NMBR*{number}*MESG*NONE*NAME*{name}*\r\n"
    )


class CallerIDServer:
    def __init__(self, port: int = TCP_PORT):
        self.port = port
        self._clients: set[socket.socket] = set()
        self._lock = threading.Lock()

    def broadcast(self, record: dict):
        line = _format_line("CID:", record).encode()
        with self._lock:
            clients = list(self._clients)
        dead = set()
        for sock in clients:
            try:
                sock.sendall(line)
            except OSError:
                dead.add(sock)
        if dead:
            with self._lock:
                self._clients -= dead

    def _handle_client(self, conn: socket.socket, addr):
        log(f"+ client {addr}")
        with self._lock:
            self._clients.add(conn)
        try:
            while True:
                r, _, _ = select.select([conn], [], [], 30)
                if r:
                    if not conn.recv(1024):
                        break
        except OSError:
            pass
        finally:
            with self._lock:
                self._clients.discard(conn)
            conn.close()
            log(f"- client {addr}")

    def run(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", self.port))
        srv.listen(5)
        log(f"Caller ID server listening on port {self.port}")
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True).start()


# ---------------------------------------------------------------------------
# Modem / decoder
# ---------------------------------------------------------------------------

def wait_for_modem():
    log("Waiting for modem at /dev/mayo-modem...")
    while not MODEM.exists():
        time.sleep(POLL_SEC)
    log("Modem found.")


def _stdout_reader(proc: subprocess.Popen, q: queue.Queue):
    for line in proc.stdout:
        q.put(line.strip())
    q.put(None)


def decoder_loop(server: CallerIDServer):
    log("Starting decoder...")
    proc = subprocess.Popen(
        [sys.executable, str(SCRIPTS / "decode_caller_id.py"), "--port", str(MODEM)],
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        text=True,
        bufsize=1,
    )

    q: queue.Queue = queue.Queue()
    threading.Thread(target=_stdout_reader, args=(proc, q), daemon=True).start()

    log("Decoder running. Listening for calls...")

    while True:
        try:
            line = q.get(timeout=POLL_SEC)
        except queue.Empty:
            if not MODEM.exists():
                log("Modem disconnected — stopping decoder.")
                proc.terminate()
                proc.wait()
                return
            continue

        if line is None:
            log("Decoder exited.")
            proc.wait()
            return

        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue

        if "number" in data:
            log(f"Caller ID decoded: {data.get('name', '')}  {data['number']}")
            server.broadcast(data)


def _ip_blink_loop(ip: str):
    while True:
        try:
            blink_ip(ip)
        except OSError as e:
            log(f"LED blink failed: {e}")
        time.sleep(10)


TEST_CALL = {"number": "5550000000", "name": "TEST CALLER"}


def _install_test_signal(server: "CallerIDServer"):
    def handler(sig, frame):
        record = {"timestamp": datetime.now().isoformat(timespec="seconds"), **TEST_CALL}
        log(f"Test call injected: {record['name']}  {record['number']}")
        server.broadcast(record)
    signal.signal(signal.SIGUSR1, handler)


def main():
    log("Mayo starting up.")

    ip = wait_for_ip()
    log(f"IP address: {ip}")

    threading.Thread(target=_ip_blink_loop, args=(ip,), daemon=True).start()

    server = CallerIDServer()
    _install_test_signal(server)
    threading.Thread(target=server.run, daemon=True).start()

    while True:
        wait_for_modem()
        decoder_loop(server)
        time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("\nStopped.")
