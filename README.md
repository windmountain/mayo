# Mayo

Mayo is a macOS menu bar app that displays caller ID from one or more analog phone lines. Each line connects to a Raspberry Pi through a USB voice modem; the Pi decodes the FSK signal and broadcasts structured call records over TCP. The Mac app receives and surfaces those records.

Mayo Server speaks a subset of the NCID protocol — live `CID:` lines to connected clients and nothing else. It does not send call history (`CIDLOG`) because it does not call data.

Mayo is the client that runs on the Mac. The Pi runs a program called Mayo Server, which decodes the caller ID from the phone lines and broadcasts structured call data over TCP.

## Building and flashing the Pi

See [`pi/build/README.md`](pi/build/README.md) for step-by-step instructions: building the image, flashing it, copying scripts, and first-boot onboarding.

## macOS App

Source and build instructions are in [`clients/macOS/README.md`](clients/macOS/README.md).
