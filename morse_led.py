#!/usr/bin/env python3
"""
Blink the Raspberry Pi ACT LED in Morse code.
Restores the original LED trigger on exit.

Usage:
    sudo python morse_led.py              # blinks "SUCCESS"
    sudo python morse_led.py "SOS"
    sudo python morse_led.py --dit 0.15   # slower

The ACT LED is at /sys/class/leds/ACT and typically requires root.
To allow without sudo, add a udev rule:
    echo 'SUBSYSTEM=="leds", ACTION=="add", RUN+="/bin/chmod a+w /sys/class/leds/ACT/brightness /sys/class/leds/ACT/trigger"' \
        | sudo tee /etc/udev/rules.d/99-led.rules
    sudo udevadm trigger
"""

import argparse
import sys
import time
from pathlib import Path

LED = Path("/sys/class/leds/ACT")

MORSE = {
    "A": ".-",   "B": "-...", "C": "-.-.", "D": "-..",
    "E": ".",    "F": "..-.", "G": "--.",  "H": "....",
    "I": "..",   "J": ".---", "K": "-.-",  "L": ".-..",
    "M": "--",   "N": "-.",   "O": "---",  "P": ".--.",
    "Q": "--.-", "R": ".-.",  "S": "...",  "T": "-",
    "U": "..-",  "V": "...-", "W": ".--",  "X": "-..-",
    "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--",
    "4": "....-", "5": ".....", "6": "-....", "7": "--...",
    "8": "---..", "9": "----.",
}


def _write(path: Path, value: str):
    try:
        path.write_text(value)
    except OSError as e:
        print(f"Cannot write {path}: {e}", file=sys.stderr)
        print("Try running with sudo, or add a udev rule (see script header).", file=sys.stderr)
        sys.exit(1)


def _current_trigger() -> str:
    text = (LED / "trigger").read_text()
    for word in text.split():
        if word.startswith("[") and word.endswith("]"):
            return word[1:-1]
    return "mmc0"


class LED_Controller:
    def __init__(self, dit: float):
        self.dit = dit
        self._trigger_path = LED / "trigger"
        self._brightness_path = LED / "brightness"

    def on(self):
        _write(self._brightness_path, "1")

    def off(self):
        _write(self._brightness_path, "0")

    def _dit(self):
        self.on()
        time.sleep(self.dit)
        self.off()
        time.sleep(self.dit)           # inter-element gap

    def _dah(self):
        self.on()
        time.sleep(3 * self.dit)
        self.off()
        time.sleep(self.dit)           # inter-element gap

    def _letter_gap(self):
        time.sleep(2 * self.dit)       # 1 already elapsed after last element = 3 total

    def _word_gap(self):
        time.sleep(6 * self.dit)       # 1 already elapsed after last element = 7 total

    def send(self, text: str):
        words = text.upper().split()
        for wi, word in enumerate(words):
            for li, ch in enumerate(word):
                code = MORSE.get(ch)
                if code is None:
                    continue
                for symbol in code:
                    if symbol == ".":
                        self._dit()
                    elif symbol == "-":
                        self._dah()
                if li < len(word) - 1:
                    self._letter_gap()
            if wi < len(words) - 1:
                self._word_gap()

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


def main():
    p = argparse.ArgumentParser(description="Blink the Pi ACT LED in Morse code")
    p.add_argument("text", nargs="?", default="SUCCESS", help="Text to transmit (default: SUCCESS)")
    p.add_argument("--dit", type=float, default=0.1, help="Dit duration in seconds (default: 0.1)")
    args = p.parse_args()

    with LED_Controller(args.dit) as led:
        led.send(args.text)


if __name__ == "__main__":
    main()
