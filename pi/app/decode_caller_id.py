#!/usr/bin/env python3
"""
Decode caller ID from a USB voice modem connected to a live POTS line.

Sends AT+VCID=1 to enable the modem's built-in FSK decoder, then listens
for unsolicited RING / field=value responses and emits one JSON object per
call to stdout. Raw modem traffic is logged to stderr.

Runs until killed (Ctrl-C).

Usage:
    python decode_caller_id.py --port /dev/ttyACM0
    python decode_caller_id.py --port /dev/ttyACM0 --baud 115200
    python decode_caller_id.py --list-ports

Requirements:
    pip install pyserial
"""

import argparse
import datetime
import json
import sys
import time

import serial
import serial.tools.list_ports

# Baud rates to try if the user doesn't specify one and the modem is silent
BAUD_RATES = [115200, 57600, 38400, 19200, 9600]

# Some vendors use non-standard commands for caller ID enable
VCID_CANDIDATES = ["AT+VCID=1", "AT#CID=1", "AT+CID=1"]

# Field names vary slightly across chipset vendors; normalize to common keys
FIELD_MAP = {
    "NMBR":   "number",
    "NUMBER": "number",
    "NDID":   "number",   # some Conexant variants
    "NAME":   "name",
    "DATE":   "date",
    "TIME":   "time",
    "MESG":   "raw",
    "MSG":    "raw",
}


# ---------------------------------------------------------------------------
# Serial helpers
# ---------------------------------------------------------------------------

def _send(ser: serial.Serial, cmd: str, wait: float = 0.4) -> str:
    ser.reset_input_buffer()
    ser.write((cmd + "\r").encode())
    time.sleep(wait)
    return ser.read_all().decode("ascii", errors="replace").strip()


def _init(ser: serial.Serial):
    print("Initializing modem...", file=sys.stderr)

    for cmd, wait in [("ATZ", 1.2), ("ATE0", 0.3), ("ATS0=0", 0.3)]:
        resp = _send(ser, cmd, wait)
        print(f"  {cmd} -> {resp!r}", file=sys.stderr)

    # Try each caller ID enable command until one returns OK
    for cmd in VCID_CANDIDATES:
        resp = _send(ser, cmd, 0.3)
        print(f"  {cmd} -> {resp!r}", file=sys.stderr)
        if "OK" in resp:
            break
    else:
        print(
            "Warning: no AT+VCID command succeeded — "
            "caller ID may not be reported by this modem.",
            file=sys.stderr,
        )


# ---------------------------------------------------------------------------
# Caller ID parsing
# ---------------------------------------------------------------------------

def _emit(fields: dict):
    out: dict = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds")}
    for raw_key, value in fields.items():
        key = FIELD_MAP.get(raw_key.upper(), raw_key.lower())
        out[key] = value
    print(json.dumps(out), flush=True)


def _listen(ser: serial.Serial):
    print("Listening for incoming calls (Ctrl-C to quit)...\n", file=sys.stderr)
    pending: dict = {}

    while True:
        raw = ser.readline()
        if not raw:
            continue

        line = raw.decode("ascii", errors="replace").strip()
        if not line:
            continue

        field = line.partition("=")[0].strip().upper()
        if field in ("NMBR", "NUMBER", "NDID", "NAME"):
            print(f"< {field}=*REDACTED*", file=sys.stderr)
        else:
            print(f"< {line}", file=sys.stderr)

        if line == "RING":
            # Emit any collected CID fields whenever a RING follows them.
            # Handles both "CID before first ring" and "CID between ring 1 and 2"
            # modem behaviours.
            if pending:
                _emit(pending)
                pending = {}

        elif line in ("NO CARRIER", "NO DIALTONE", "BUSY", "NO ANSWER"):
            pending = {}

        elif "=" in line:
            key, _, value = line.partition("=")
            pending[key.strip().upper()] = value.strip()


# ---------------------------------------------------------------------------
# Port listing
# ---------------------------------------------------------------------------

def _list_ports():
    ports = sorted(serial.tools.list_ports.comports())
    if not ports:
        print("No serial ports found.")
        return
    for p in ports:
        print(f"{p.device:25s}  {p.description}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(
        description="Decode caller ID from a USB voice modem on a POTS line"
    )
    p.add_argument("--port",       help="Serial port (e.g. /dev/ttyACM0, COM3)")
    p.add_argument("--baud",       type=int, default=115200, help="Baud rate (default: 115200)")
    p.add_argument("--list-ports", action="store_true", help="List serial ports and exit")
    args = p.parse_args()

    if args.list_ports:
        _list_ports()
        return

    if not args.port:
        p.error("--port is required (or use --list-ports to see options)")

    print(f"Opening {args.port} at {args.baud} baud...", file=sys.stderr)
    try:
        ser = serial.Serial(
            port=args.port,
            baudrate=args.baud,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=1,
            rtscts=False,
            dsrdtr=False,
        )
    except serial.SerialException as e:
        print(f"Could not open {args.port}: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        _init(ser)
        _listen(ser)
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
    finally:
        ser.close()


if __name__ == "__main__":
    main()
