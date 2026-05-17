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


def wait_for_ip(interval: float = 2.0) -> str:
    while True:
        ip = get_ip()
        if ip:
            return ip
        time.sleep(interval)


def blink_ip(ip: str, dit: float = 0.1):
    # Pass octets as space-separated words so LED_Controller puts word gaps between them
    octets = ip.split(".")
    with LED_Controller(dit) as led:
        led.send(" ".join(octets))


def main():
    p = argparse.ArgumentParser(description="Blink IP address on ACT LED")
    p.add_argument("--dit",  type=float, default=0.1, help="Dit duration in seconds (default: 0.1)")
    p.add_argument("--loop", action="store_true",     help="Repeat every 10s until Ctrl-C")
    args = p.parse_args()

    print("Waiting for IP address...", file=sys.stderr)
    ip = wait_for_ip()
    print(f"IP: {ip}", file=sys.stderr)

    try:
        while True:
            blink_ip(ip, args.dit)
            if not args.loop:
                break
            time.sleep(10)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
