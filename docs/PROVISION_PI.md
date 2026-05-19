# Provisioning the Mayo Pi

## Image

Flash **Ubuntu Server 24.04 LTS (64-bit)** for Raspberry Pi. The network config uses
netplan (Ubuntu's network stack), so Raspberry Pi OS will not work.

## 1. Fill in placeholders

**`pi/user-data`** — your chosen SSH password:
```yaml
chpasswd:
  users:
    - name: pi
      password: yourpassword
```

**`pi/network-config`** — your WiFi credentials:
```yaml
access-points:
  "MyNetwork":
    password: "mypassword"
```

## 2. Flash the image

Install Raspberry Pi Imager if you don't have it:
```bash
brew install --cask raspberry-pi-imager
```

Open Imager, select *Ubuntu Server 24.04 LTS (64-bit)*, select your SD card, write.
When prompted about customization, skip it — cloud-init handles everything.

## 3. Copy files to the boot partition

After flashing, the boot partition mounts automatically at `/Volumes/system-boot`.
Run the provisioning script from the Mayo directory:

```bash
bash pi/provision_pi.sh
```

This copies the cloud-init config, sounddevice wheel, and Python scripts to the
boot partition, then ejects the card.

## 4. First boot

Insert the card and power the Pi. First boot takes **5–10 minutes** while packages
install. Do not power off.

Cloud-init will:
- Wait for NTP time sync (the Pi has no real-time clock)
- Install apt packages
- Install sounddevice from the wheel on the boot partition
- Copy the Python scripts to `/home/pi/mayo/`
- Enable the `mayo` systemd service
- Run `mayo-setup`: waits for the USB modem, starts `ncidd`, blinks the LED three
  times on success

## 5. Connect

```bash
ssh pi@mayo.local
```

If `mayo.local` doesn't resolve, check your router's DHCP table for a host named
`mayo`, or look for the IP address the LED blinks in Morse code once the
`mayo` service starts.
