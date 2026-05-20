#!/bin/bash
set -e

cd "$(dirname "$0")"

BOOT=/Volumes/system-boot

if [ ! -d "$BOOT" ]; then
  echo "Boot partition not found at $BOOT. Is the SD card mounted?" >&2
  exit 1
fi

echo "Copying cloud-init config..." >&2
cp cloud-init/user-data      "$BOOT/user-data"
cp cloud-init/network-config "$BOOT/network-config"
touch                        "$BOOT/meta-data"

echo "Copying Python scripts..." >&2
mkdir -p "$BOOT/mayo/provisioning/templates"
cp app/*.py                           "$BOOT/mayo/"
cp provision/provision.py             "$BOOT/mayo/"
cp provision/__init__.py              "$BOOT/mayo/provisioning/"
cp provision/app.py                   "$BOOT/mayo/provisioning/"
cp provision/templates/*.html         "$BOOT/mayo/provisioning/templates/"

echo "Ejecting..." >&2
diskutil eject "$BOOT"

echo "Done. Insert the SD card into the Pi and power on." >&2

