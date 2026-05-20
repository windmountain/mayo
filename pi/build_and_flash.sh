#!/bin/bash
set -e

cd "$(dirname "$0")"

BOOT=/Volumes/system-boot

if [ ! -d "$BOOT" ]; then
  echo "Boot partition not found at $BOOT. Is the SD card mounted?" >&2
  exit 1
fi

read -r -s -p "SSH password for pi user: " pi_password; echo
python3 -c "
import sys
src = open('cloud-init/user-data').read()
open('/tmp/mayo-user-data', 'w').write(src.replace('__PI_PASSWORD__', sys.argv[1]))
" "$pi_password"

echo "Copying cloud-init config..." >&2
cp /tmp/mayo-user-data       "$BOOT/user-data"
cp cloud-init/network-config "$BOOT/network-config"
touch                        "$BOOT/meta-data"

echo "Copying Python scripts..." >&2
mkdir -p "$BOOT/mayo/onboarding/templates"
cp app/*.py                         "$BOOT/mayo/"
cp app/mayo-test-call               "$BOOT/mayo/"
cp onboard/onboard.py               "$BOOT/mayo/"
cp onboard/__init__.py              "$BOOT/mayo/onboarding/"
cp onboard/app.py                   "$BOOT/mayo/onboarding/"
cp onboard/templates/*.html         "$BOOT/mayo/onboarding/templates/"

echo "Ejecting..." >&2
diskutil eject "$BOOT"

echo "Done. Insert the SD card into the Pi and power on." >&2

