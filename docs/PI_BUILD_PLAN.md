# Pi Build Plan

## Goal

Produce a flashable `mayo.img` with all packages pre-installed. No WiFi credentials
are ever baked into the image. On first boot the Pi enters provisioning mode; after
credentials are saved it reboots into normal operation.

---

## New files

### `Dockerfile.builder`
ARM64 Ubuntu container with `losetup`, `mount`, and `parted` for image manipulation.

### `build_image.sh`
Downloads the stock Ubuntu Server 24.04 LTS ARM64 Pi image (cached after first
download), copies it to `mayo.img`, builds the Docker builder image, and runs
`scripts/build_rootfs.sh` inside a privileged container with `mayo.img` bind-mounted.

### `scripts/build_rootfs.sh`
Runs inside Docker. Steps:
1. `losetup --partscan` to attach `mayo.img` as a loop device
2. Mount root partition (`p2`) and boot partition (`p1`)
3. Bind-mount `/dev`, `/proc`, `/sys` for chroot
4. `chroot` + `apt-get install`: `python3-pip python3-numpy python3-usb libusb-1.0-0
   libportaudio2 hostapd dnsmasq python3-flask python3-yaml`
5. `pip3 install sounddevice`
6. Mask `hostapd.service` and `dnsmasq.service` (provision.py manages them directly)
7. Write `/etc/udev/rules.d/99-mayo.rules`
8. Write `mayo-provision.service` and `mayo.service` into `/etc/systemd/system/`
9. Enable both services via symlinks in `multi-user.target.wants/`
10. Copy `provision.py` and `provisioning/` into `/home/pi/mayo/`
11. Create `/etc/mayo/` directory
12. Clean up mounts

### `provision.py`
Mode 1 entrypoint. Runs as root via `mayo-provision.service`.
- Brings up `wlan0` with static IP `192.168.4.1/24`
- Writes `/tmp/mayo-hostapd.conf` (SSID: `Mayo Setup`, WPA2, password: `firsttimesetup`)
- Writes `/tmp/mayo-dnsmasq.conf` (DHCP range `192.168.4.2–.20`, DNS wildcard → `192.168.4.1`)
- Starts `hostapd` and `dnsmasq` as subprocesses
- Runs Flask on `0.0.0.0:80`

### `provisioning/__init__.py`
Empty — makes `provisioning/` a Python package.

### `provisioning/app.py`
Flask app with one route (`GET`/`POST /`).
- `GET`: renders `index.html`
- `POST`: validates fields, writes `/etc/mayo/wifi.conf`, writes
  `/etc/netplan/50-mayo-wifi.yaml` (using `yaml.dump` for safe escaping),
  spawns `sleep 3 && reboot`, renders `saved.html`

### `provisioning/templates/index.html`
Form with SSID and password fields. Mobile-friendly inline CSS.

### `provisioning/templates/saved.html`
"Credentials saved — rebooting…" confirmation page.

---

## Modified files

### `pi/user-data`
Remove `write_files` (udev rules and service files are now in the image).
Simplify `runcmd` to:
```
mkdir -p /home/pi/mayo/provisioning/templates
cp /boot/firmware/mayo/*.py /home/pi/mayo/ || true
cp /boot/firmware/mayo/provisioning/*.py /home/pi/mayo/provisioning/ || true
cp /boot/firmware/mayo/provisioning/templates/*.html /home/pi/mayo/provisioning/templates/ || true
chown -R pi:pi /home/pi/mayo
```
No package installs. No NTP wait. All local operations — no network needed.

### `pi/network-config`
Remove WiFi credentials. Ethernet only:
```yaml
version: 2
ethernets:
  eth0:
    dhcp4: true
    optional: true
```

### `pi/provision_pi.sh`
Add copying of `provisioning/` to the boot partition alongside `*.py`.
User still flashes `mayo.img` via RPi Imager, then runs this script.

### `PROVISION_PI.md`
Updated instructions: build image with `bash build_image.sh`, flash `mayo.img`,
run `pi/provision_pi.sh`, connect to `Mayo Setup` WiFi, visit `http://192.168.4.1`.

---

## Mode detection

Both services are enabled in the image. `ConditionPathExists` gates which one runs:

| File present | Service that runs |
|---|---|
| `/etc/mayo/wifi.conf` absent | `mayo-provision.service` (Mode 1) |
| `/etc/mayo/wifi.conf` present | `mayo.service` (Mode 2) |

### `mayo-provision.service`
```
ConditionPathExists=!/etc/mayo/wifi.conf
Type=simple
User=root
ExecStart=/usr/bin/python3 /home/pi/mayo/provision.py
Restart=on-failure
```

### `mayo.service`
```
ConditionPathExists=/etc/mayo/wifi.conf
After=network-online.target
User=pi
ExecStart=/usr/bin/python3 /home/pi/mayo/orchestrate.py
Restart=always
```

---

## Mode 1 — provisioning boot

1. No `/etc/mayo/wifi.conf` → `mayo-provision.service` starts
2. `provision.py` brings up `wlan0` as AP (`Mayo Setup` / `firsttimesetup`)
3. User connects, navigates to any `http://` URL (DNS wildcard → `192.168.4.1`)
4. User enters SSID + password, clicks Save
5. Flask writes `/etc/mayo/wifi.conf` and `/etc/netplan/50-mayo-wifi.yaml`, reboots

## Mode 2 — normal boot

1. `/etc/mayo/wifi.conf` present → `mayo.service` starts; `mayo-provision` skipped
2. netplan connects `wlan0` to saved network
3. `orchestrate.py` waits for IP, blinks it, monitors modem
