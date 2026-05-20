# Building the Mayo Pi Image

## Prerequisites

- macOS on Apple Silicon
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) running
- [Raspberry Pi Imager](https://www.raspberrypi.com/software/) installed

## 1. Build the image

From the repo root:

```bash
bash pi/build/build_image.sh
```

This will:
1. Download the stock Ubuntu 24.04 Pi image into `pi/build/cache/` (cached — only happens once)
2. Build a Docker builder container
3. Chroot into the image and install all packages
4. Write service files, udev rules, and the provisioning app into the image
5. Output `mayo.img` at the repo root

Takes 10–20 minutes on first run (mostly package downloads). Subsequent runs are faster because the base image is cached.

## 2. Flash the image

Open Raspberry Pi Imager:
- Click **Choose OS → Use custom** and select `mayo.img`
- Select your SD card
- When prompted about customization, **skip it** — the image handles everything
- Write

## 3. Copy scripts to the boot partition

After flashing, the boot partition mounts at `/Volumes/system-boot`. Run:

```bash
bash pi/provision_pi.sh
```

This copies the Python scripts and cloud-init config to the boot partition, then ejects the card.

## 4. First boot — provisioning mode

Insert the card and power on. The Pi boots into provisioning mode:

1. It broadcasts a WiFi network: **Mayo Setup** / `firsttimesetup`
2. Connect to that network on your phone or laptop
3. Navigate to **http://192.168.4.1** in a browser
4. Enter your WiFi network name and password, click **Save and restart**
5. The Pi reboots and connects to your network

## 5. Normal operation

After rebooting, the LED blinks the IP address. SSH in with:

```bash
ssh pi@mayo.local
```

Default password: `needtogetridofthis` (set in `pi/cloud-init/user-data` — change it before flashing if needed).

---

## Updating scripts without rebuilding

If you change `orchestrate.py`, `blink_ip.py`, or other app scripts, you don't need to rebuild the image. Re-flash the same `mayo.img`, then re-run:

```bash
bash pi/provision_pi.sh
```

Cloud-init copies the updated scripts from the boot partition on first boot.

## Rebuilding the image

Rebuild when you change anything that's baked in: package list, service files, udev rules, or the provisioning web app (`pi/provision/`).

```bash
bash pi/build/build_image.sh
```

The base Ubuntu image is still cached, so this is faster than the first build.
