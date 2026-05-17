#!/usr/bin/env python3
"""
Generate Bell 202 FSK caller ID audio (MDMF format).

Produces the signal that arrives at an analog device between the first
and second ring: channel seizure + mark signal + FSK-encoded caller ID data.

Usage:
    python caller_id_audio.py                       # play through default device
    python caller_id_audio.py --out caller_id.wav   # save to WAV instead
    python caller_id_audio.py --list-devices        # show available audio devices
    python caller_id_audio.py --list-modems         # show detected USB voice modems
    python caller_id_audio.py --modem 0             # play through detected modem 0
    python caller_id_audio.py --device 2            # play through sounddevice index 2
    python caller_id_audio.py --number 2025550199 --name "Bob Okonkwo"

Requirements:
    pip install numpy sounddevice
    pip install pyusb          # only needed for --list-modems / --modem
    brew install libusb        # macOS; apt install libusb-1.0-0 on Linux
"""

import argparse
import datetime
import os
import sys
import wave

import numpy as np

SAMPLE_RATE = 44100
BAUD_RATE   = 1200
MARK_FREQ   = 1200   # Hz — binary 1
SPACE_FREQ  = 2200   # Hz — binary 0
AMPLITUDE   = 0.8    # 0.0–1.0

# MDMF parameter type codes (Bellcore SR-TSV-002476)
MDMF            = 0x80
PARAM_DATETIME  = 0x01
PARAM_NUMBER    = 0x02
PARAM_NAME      = 0x07

DEFAULT_NUMBER = "4155550147"
DEFAULT_NAME   = "Alice Sharma"


def build_mdmf(number: str, name: str) -> bytes:
    now = datetime.datetime.now()
    dt_bytes   = now.strftime("%m%d%H%M").encode()
    num_bytes  = "".join(c for c in number if c.isdigit()).encode()
    name_bytes = name.encode("ascii")

    params = (
        bytes([PARAM_DATETIME, len(dt_bytes)])  + dt_bytes  +
        bytes([PARAM_NUMBER,   len(num_bytes)]) + num_bytes +
        bytes([PARAM_NAME,     len(name_bytes)]) + name_bytes
    )
    body     = bytes([MDMF, len(params)]) + params
    checksum = (-sum(body)) % 256
    return body + bytes([checksum])


def byte_to_bits(b: int) -> list[int]:
    """LSB-first framing: start(0) + 8 data bits + stop(1)."""
    return [0] + [(b >> i) & 1 for i in range(8)] + [1]


def fsk(bits: list[int]) -> np.ndarray:
    """
    Continuous-phase FSK. Integrates instantaneous frequency so there are
    no phase discontinuities at bit boundaries — important for real decoders.
    """
    n = round(len(bits) * SAMPLE_RATE / BAUD_RATE)
    freqs = np.zeros(n)
    for i, bit in enumerate(bits):
        start = round(i       * SAMPLE_RATE / BAUD_RATE)
        end   = round((i + 1) * SAMPLE_RATE / BAUD_RATE)
        freqs[start:end] = MARK_FREQ if bit else SPACE_FREQ

    phase = 2 * np.pi * np.cumsum(freqs) / SAMPLE_RATE
    return (np.sin(phase) * AMPLITUDE).astype(np.float32)


def silence(ms: int) -> np.ndarray:
    return np.zeros(int(SAMPLE_RATE * ms / 1000), dtype=np.float32)


def build_signal(number: str, name: str) -> np.ndarray:
    # 300 alternating bits (0,1,0,1,...) — wakes up the decoder, ~250ms
    channel_seizure = [i % 2 for i in range(300)]
    # 180 mark bits (all 1s) — lets the decoder lock onto baud rate, ~150ms
    mark_signal = [1] * 180

    data_bits = []
    for b in build_mdmf(number, name):
        data_bits.extend(byte_to_bits(b))

    return np.concatenate([
        silence(250),
        fsk(channel_seizure + mark_signal + data_bits),
        silence(100),
    ])


def save_wav(samples: np.ndarray, path: str):
    int16 = (samples * 32767).astype(np.int16)
    with wave.open(path, "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(int16.tobytes())
    duration = len(int16) / SAMPLE_RATE
    print(f"Saved {duration:.2f}s to {path}")


def play(samples: np.ndarray, device=None):
    try:
        import sounddevice as sd
    except ImportError:
        print("sounddevice not installed — use --out to save a WAV instead.")
        print("  pip install sounddevice")
        sys.exit(1)

    duration = len(samples) / SAMPLE_RATE
    print(f"Playing {duration:.2f}s of Bell 202 FSK caller ID audio...")
    sd.play(samples, samplerate=SAMPLE_RATE, device=device, blocking=True)


def list_devices():
    try:
        import sounddevice as sd
        print(sd.query_devices())
    except ImportError:
        print("pip install sounddevice")


def _load_usb_modems():
    """Import find_usb_voice_modems from the sibling usb_modems.py."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from usb_modems import find_usb_voice_modems
        return find_usb_voice_modems()
    except ImportError as e:
        print(f"Could not load usb_modems.py: {e}", file=sys.stderr)
        print("Make sure pyusb is installed: pip install pyusb", file=sys.stderr)
        sys.exit(1)


def _match_audio_device(modem_info) -> int | None:
    """
    Find the sounddevice output device index that best matches a USB modem.
    Matches by looking for words from the USB product string in the audio
    device name — the OS derives both from the same USB descriptor.
    """
    try:
        import sounddevice as sd
    except ImportError:
        return None

    product = (modem_info["strings"]["product"] or "").lower()
    manufacturer = (modem_info["strings"]["manufacturer"] or "").lower()
    candidate_words = set((product + " " + manufacturer).split()) - {"", "usb"}

    best_idx, best_score = None, 0
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_output_channels"] < 1:
            continue
        dev_name = dev["name"].lower()
        score = sum(1 for w in candidate_words if w in dev_name)
        if score > best_score:
            best_score, best_idx = score, i

    return best_idx if best_score > 0 else None


def list_modems():
    try:
        import sounddevice as sd
        audio_devices = sd.query_devices()
    except ImportError:
        audio_devices = []

    modems = _load_usb_modems()
    if not modems:
        print("No USB voice modems detected.")
        print("(On Linux, try running as root if devices are connected.)")
        return

    for i, m in enumerate(modems):
        s = m["strings"]
        name = s["product"] or "(unknown product)"
        mfr  = s["manufacturer"] or "(unknown manufacturer)"
        vid, pid = m["ids"]["vendor"], m["ids"]["product"]
        audio_idx = _match_audio_device(m)

        print(f"[{i}] {mfr} — {name}  ({vid}:{pid})")
        print(f"     USB: bus {m['location']['bus']}, address {m['location']['address']}")
        if audio_idx is not None:
            print(f"     Audio device [{audio_idx}]: {audio_devices[audio_idx]['name']}")
        else:
            print("     Audio device: not matched (use --device to specify manually)")
        for reason in m["confidence_reasons"]:
            print(f"     • {reason}")
        print()


def _resolve_device(modem_idx: int) -> int | None:
    modems = _load_usb_modems()
    if modem_idx >= len(modems):
        print(f"Modem index {modem_idx} out of range ({len(modems)} found).", file=sys.stderr)
        sys.exit(1)
    modem = modems[modem_idx]
    audio_idx = _match_audio_device(modem)
    if audio_idx is None:
        s = modem["strings"]
        print(
            f"Could not match modem '{s['product']}' to an audio device.\n"
            "Use --list-devices and --device to select manually.",
            file=sys.stderr,
        )
        sys.exit(1)
    return audio_idx


def main():
    p = argparse.ArgumentParser(description="Generate Bell 202 FSK caller ID audio")
    p.add_argument("--number",       default=DEFAULT_NUMBER, help="Phone number to encode")
    p.add_argument("--name",         default=DEFAULT_NAME,   help="Caller name to encode")
    p.add_argument("--out",          metavar="FILE",          help="Save to WAV file instead of playing")
    p.add_argument("--list-devices", action="store_true",     help="List sounddevice audio output devices and exit")
    p.add_argument("--list-modems",  action="store_true",     help="List detected USB voice modems and exit")

    device_group = p.add_mutually_exclusive_group()
    device_group.add_argument("--modem",  type=int, metavar="N", help="Use detected USB voice modem N (see --list-modems)")
    device_group.add_argument("--device", type=int, metavar="N", help="Use sounddevice output device N (see --list-devices)")

    args = p.parse_args()

    if args.list_devices:
        list_devices()
        return

    if args.list_modems:
        list_modems()
        return

    device_idx = args.device
    if args.modem is not None:
        device_idx = _resolve_device(args.modem)
        print(f"Using audio device [{device_idx}] for modem {args.modem}", file=sys.stderr)

    now = datetime.datetime.now()
    print(f"Caller ID: {args.name}  {args.number}  {now.strftime('%m/%d %H:%M')}", file=sys.stderr)

    signal = build_signal(args.number, args.name)

    if args.out:
        save_wav(signal, args.out)
    else:
        play(signal, device=device_idx)


if __name__ == "__main__":
    main()
