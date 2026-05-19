#!/bin/bash
set -e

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
mkdir -p "$BOOT/mayo"
cp app/*.py "$BOOT/mayo/"

echo "Ejecting..." >&2
diskutil eject "$BOOT"

echo "Done. Insert the SD card into the Pi and power on." >&2
