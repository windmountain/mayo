#!/usr/bin/env python3
"""
Mayo orchestration daemon.

Cycle:
  1. Wait for a network IP address, then blink it on the ACT LED
  2. Wait for /dev/mayo-modem (USB voice modem via udev symlink)
  3. Run decode_caller_id.py, watching its stdout for decoded caller ID
  4. On each decoded call, blink SUCCESS on the ACT LED
  5. If the modem disappears or the decoder exits, go back to step 2

Run as a service:
    systemctl start mayo

Or manually:
    python orchestrate.py
"""

import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from morse_led import LED_Controller
from blink_ip import wait_for_ip, blink_ip

MODEM      = Path("/dev/mayo-modem")
SCRIPTS    = Path(__file__).parent
DIT        = 0.1
POLL_SEC   = 1


def log(msg: str):
    print(msg, file=sys.stderr, flush=True)


def wait_for_modem():
    log("Waiting for modem at /dev/mayo-modem...")
    while not MODEM.exists():
        time.sleep(POLL_SEC)
    log("Modem found.")


def blink_success():
    with LED_Controller(DIT) as led:
        led.send("SUCCESS")


def _stdout_reader(proc: subprocess.Popen, q: queue.Queue):
    for line in proc.stdout:
        q.put(line.strip())
    q.put(None)


def decoder_loop():
    """
    Launch the decoder subprocess and handle its output.
    Returns when the modem is gone or the decoder exits unexpectedly.
    """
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
            name   = data.get("name", "")
            number = data.get("number", "")
            log(f"Caller ID decoded: {name}  {number}")
            blink_success()


def main():
    log("Mayo starting up.")

    ip = wait_for_ip()
    log(f"IP address: {ip}")
    blink_ip(ip, DIT)

    while True:
        wait_for_modem()
        decoder_loop()
        time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("\nStopped.")
