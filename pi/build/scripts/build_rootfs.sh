#!/bin/bash
set -euo pipefail

IMG=/mayo.img
MNT=/mnt/mayo

cleanup() {
    for dir in sys proc dev/pts dev boot/firmware ""; do
        umount "$MNT/$dir" 2>/dev/null || true
    done
    [ -n "${LOOP:-}" ] && kpartx -dv "$LOOP" 2>/dev/null || true
    [ -n "${LOOP:-}" ] && losetup -d "$LOOP" 2>/dev/null || true
}
trap cleanup EXIT

echo "Attaching image..." >&2
LOOP=$(losetup -f --show "$IMG")
kpartx -av "$LOOP"
MAPPER=$(basename "$LOOP")

echo "Mounting partitions..." >&2
mkdir -p "$MNT"
mount "/dev/mapper/${MAPPER}p2" "$MNT"
mkdir -p "$MNT/boot/firmware"
mount "/dev/mapper/${MAPPER}p1" "$MNT/boot/firmware"
mount --bind /dev     "$MNT/dev"
mount --bind /dev/pts "$MNT/dev/pts"
mount --bind /proc    "$MNT/proc"
mount --bind /sys     "$MNT/sys"
cp --remove-destination /etc/resolv.conf "$MNT/etc/resolv.conf"

echo "Installing packages..." >&2
chroot "$MNT" /bin/bash -c "
set -e
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3-pip python3-numpy python3-usb \
    libusb-1.0-0 libportaudio2 \
    hostapd dnsmasq \
    python3-flask python3-yaml
pip3 install --break-system-packages sounddevice
apt-get clean
rm -rf /var/lib/apt/lists/*
"

echo "Writing config files..." >&2

# Mask hostapd and dnsmasq — onboard.py manages them directly
ln -sf /dev/null "$MNT/etc/systemd/system/hostapd.service"
ln -sf /dev/null "$MNT/etc/systemd/system/dnsmasq.service"

# udev rules
cat > "$MNT/etc/udev/rules.d/99-mayo.rules" << 'EOF'
SUBSYSTEM=="tty", SUBSYSTEMS=="usb", KERNEL=="ttyACM*", SYMLINK+="mayo-modem"
SUBSYSTEM=="tty", SUBSYSTEMS=="usb", KERNEL=="ttyUSB*", SYMLINK+="mayo-modem"
SUBSYSTEM=="leds", KERNEL=="ACT", ACTION=="add", RUN+="/bin/chmod a+w /sys/class/leds/ACT/brightness /sys/class/leds/ACT/trigger"
EOF

# mayo-onboard.service (Mode 1 — no wifi.conf)
cat > "$MNT/etc/systemd/system/mayo-onboard.service" << 'EOF'
[Unit]
Description=Mayo WiFi onboarding
After=network.target
ConditionPathExists=!/etc/mayo/wifi.conf

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/pi/mayo/onboard.py
User=root
Restart=on-failure
RestartSec=5
StandardOutput=null
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# mayo.service (Mode 2 — wifi.conf present)
cat > "$MNT/etc/systemd/system/mayo.service" << 'EOF'
[Unit]
Description=Mayo caller ID orchestration
After=network-online.target
Wants=network-online.target
ConditionPathExists=/etc/mayo/wifi.conf

[Service]
ExecStart=/usr/bin/python3 /home/pi/mayo/orchestrate.py
User=pi
Restart=always
RestartSec=5
StandardOutput=null
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Enable both services via symlinks
WANTS="$MNT/etc/systemd/system/multi-user.target.wants"
mkdir -p "$WANTS"
ln -sf /etc/systemd/system/mayo-onboard.service "$WANTS/mayo-onboard.service"
ln -sf /etc/systemd/system/mayo.service            "$WANTS/mayo.service"

# Create directories
mkdir -p "$MNT/home/pi/mayo/onboarding/templates"
mkdir -p "$MNT/etc/mayo"

echo "Copying app files..." >&2
mkdir -p "$MNT/home/pi/mayo/onboarding/templates"
cp /src/pi/onboard/onboard.py              "$MNT/home/pi/mayo/"
cp /src/pi/onboard/__init__.py             "$MNT/home/pi/mayo/onboarding/"
cp /src/pi/onboard/app.py                  "$MNT/home/pi/mayo/onboarding/"
cp /src/pi/onboard/templates/index.html    "$MNT/home/pi/mayo/onboarding/templates/"
cp /src/pi/onboard/templates/saved.html    "$MNT/home/pi/mayo/onboarding/templates/"

echo "Image customization complete." >&2
