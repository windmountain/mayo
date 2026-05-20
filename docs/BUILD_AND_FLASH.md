# Building and Flashing the Mayo Pi

## 0. Build the image

From the repo root:

```bash
bash pi/build/build_image.sh
```

This produces `mayo.img` in the repo root. The first run downloads the Ubuntu
24.04 base image (~700 MB) and caches it; subsequent runs reuse the cache.
All packages, systemd services, and onboarding files are baked into the image.

## 1. Fill in placeholders

**`pi/cloud-init/user-data`** — your chosen SSH password:
```yaml
chpasswd:
  users:
    - name: pi
      password: yourpassword
```

## 2. Flash the image

Install Raspberry Pi Imager if you don't have it:
```bash
brew install --cask raspberry-pi-imager
```

Open Imager, click **Use custom image**, and select `mayo.img` from the repo
root. Select your SD card and write. When prompted about customization, skip
it — cloud-init handles everything.

## 3. Copy files to the boot partition

After flashing, unplug and re-plug the SD card. The boot partition mounts automatically at `/Volumes/system-boot`.
Run the script from the Mayo directory:

```bash
bash pi/build_and_flash.sh
```

This copies the cloud-init config and Python app scripts to the boot partition,
then ejects the card.

## 4. First boot

Insert the card and power the Pi. First boot completes in **under a minute** —
all packages are pre-installed in the image.

Cloud-init will:
- Set the hostname to `mayo`, configure the timezone, and set the SSH password
- Copy the Python app scripts to `/home/pi/mayo/`

### WiFi setup

Once the service starts, if no WiFi credentials have been configured the Pi
broadcasts a network named **Mayo Setup** (password: `firsttimesetup`). Connect
to it, then open `http://192.168.4.1` in a browser. Enter your WiFi network name
and password and click **Connect and Restart**. The Pi will join your network and
reboot.

## 5. Connect

```bash
ssh pi@mayo.local
```

If `mayo.local` doesn't resolve, check your router's DHCP table for a host named
`mayo`, or look for the IP address the LED blinks once the `mayo` service starts.
