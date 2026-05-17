# Provisioning the Mayo Pi

## Image

Flash **Ubuntu Server 24.04 LTS (64-bit)** for Raspberry Pi. The network config uses
netplan (Ubuntu's network stack), so Raspberry Pi OS will not work.

## 1. Fill in placeholders

Edit these two files before touching the SD card.

**`pi/network-config`** — your WiFi credentials:
```yaml
access-points:
  "MyNetwork":
    password: "mypassword"
```

**`pi/user-data`** — your chosen SSH password:
```yaml
chpasswd:
  list: |
    pi:yourchosenpassword
```

## 2. Flash the image

Install Raspberry Pi Imager if you don't have it:
```bash
brew install --cask raspberry-pi-imager
```

Open Imager, select *Ubuntu Server 24.04 LTS (64-bit)*, select your SD card, write.
When prompted about customization, skip it — cloud-init handles everything.

## 3. Copy cloud-init files

After flashing, the boot partition mounts automatically at `/Volumes/system-boot`:
```bash
cp pi/user-data       /Volumes/system-boot/user-data
cp pi/network-config  /Volumes/system-boot/network-config
touch                 /Volumes/system-boot/meta-data
```

The empty `meta-data` file must exist or cloud-init will not run.

Eject:
```bash
diskutil eject /Volumes/system-boot
```

## 4. First boot

Insert the card and power the Pi. First boot takes **5–10 minutes** while packages
install. Do not power off.

When setup completes, the LED blinks three times. After that, `mayo.service` starts
and the LED blinks the Pi's IP address in Morse code (one octet per word, word gaps
between them).

## 5. Connect

```bash
ssh pi@mayo.local
```

If `mayo.local` doesn't resolve, check your router's DHCP table for a host named `mayo`.
