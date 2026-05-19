#!/usr/bin/env python3
"""
Control the Raspberry Pi ACT LED.
Saves and restores the original LED trigger on exit.
"""

import sys
import time
from pathlib import Path

LED = Path("/sys/class/leds/ACT")


def _write(path: Path, value: str):
    path.write_text(value)


def _current_trigger() -> str:
    text = (LED / "trigger").read_text()
    for word in text.split():
        if word.startswith("[") and word.endswith("]"):
            return word[1:-1]
    return "mmc0"


class LED_Controller:
    def __init__(self):
        self._trigger_path = LED / "trigger"
        self._brightness_path = LED / "brightness"

    def on(self):
        _write(self._brightness_path, "1")

    def off(self):
        _write(self._brightness_path, "0")

    def __enter__(self):
        if not LED.exists():
            print("ACT LED not found — is this a Raspberry Pi?", file=sys.stderr)
            sys.exit(1)
        self._original_trigger = _current_trigger()
        _write(self._trigger_path, "none")
        self.off()
        return self

    def __exit__(self, *_):
        self.off()
        _write(self._trigger_path, self._original_trigger)
