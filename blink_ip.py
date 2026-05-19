#!/usr/bin/env python3
"""
Wait for a network IP address and blink it on the ACT LED in Morse code.
Each octet is blinked as a separate Morse word, separated by word gaps.

Usage:
    python blink_ip.py           # wait for IP, blink once
    python blink_ip.py --loop    # repeat every 10s until Ctrl-C
    python blink_ip.py --dit 0.15

Importable:
    from blink_ip import wait_for_ip, blink_ip
"""

import argparse
import os
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from morse_led import LED_Controller


def get_ip() -> str | None:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip if not ip.startswith("127.") else None
    except OSError:
        return None


def wait_for_ip(interval: float = 2.0, timeout: float = None) -> str | None:
    deadline = time.time() + timeout if timeout is not None else None
    while True:
        ip = get_ip()
        if ip:
            return ip
        if deadline is not None and time.time() >= deadline:
            return None
        time.sleep(interval)


def blink_ip(ip: str):
    BLINK_ON       = 0.5
    BLINK_OFF      = 0.5
    DIGIT_GAP      = 2.0
    OCTET_GAP      = 5.0
    PREAMBLE_SEC   = 3.0
    PREAMBLE_RATE  = 0.1
    octets = [[int(ch) for ch in octet] for octet in ip.split(".")]
    with LED_Controller() as led:
        end = time.time() + PREAMBLE_SEC
        while time.time() < end:
            led.on()
            time.sleep(PREAMBLE_RATE)
            led.off()
            time.sleep(PREAMBLE_RATE)
        time.sleep(OCTET_GAP)
        for oi, digits in enumerate(octets):
            for di, d in enumerate(digits):
                count = 10 if d == 0 else d
                for b in range(count):
                    led.on()
                    time.sleep(BLINK_ON)
                    led.off()
                    if b < count - 1:
                        time.sleep(BLINK_OFF)
                if di < len(digits) - 1:
                    time.sleep(DIGIT_GAP)
            if oi < len(octets) - 1:
                time.sleep(OCTET_GAP)


def main():
    p = argparse.ArgumentParser(description="Blink IP address on ACT LED")
    p.add_argument("--loop", action="store_true", help="Repeat every 10s until Ctrl-C")
    args = p.parse_args()

    print("Waiting for IP address...", file=sys.stderr)
    ip = wait_for_ip()
    print(f"IP: {ip}", file=sys.stderr)

    try:
        while True:
            blink_ip(ip)
            if not args.loop:
                break
            time.sleep(10)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
