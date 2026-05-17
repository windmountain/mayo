# Mayo

Mayo is a macOS menu bar app that displays caller ID from one or more analog phone lines. Each line connects to a Raspberry Pi through a USB voice modem; the Pi decodes the FSK signal and broadcasts structured call records over TCP. The Mac app receives and surfaces those records.

Mayo is the client that runs on the Mac. The Pi runs a program called Mayo Server, which decodes the Caller ID info from the phone lines, broadcasts structured call data over a TCP service, and provides an HTTP service for diagnostics and setup.

This README is for two audiences: assemblers configuring and assembling the Raspberry Pi into a box with peripherals.

## Assembly

### Flash the SD Card

1. Download and open **Raspberry Pi Imager**
2. Choose **Raspberry Pi OS Lite (64-bit)** as the OS
3. Under OS Customization, set a username (`pi`) and enable SSH
4. Flash to your SD card

### Apply the cloud-init Config

After flashing, the SD card will have a `bootfs` volume mounted on your Mac. Copy the config files onto it:

```
cp pi/user-data /Volumes/bootfs/user-data
cp pi/network-config /Volumes/bootfs/network-config
```

---
### First Boot

Insert the SD card, plug in the USB modem via an OTG adapter, and power on the Pi. On first boot, cloud-init will install ncidlite, write the modem config, and start the `ncidd` service. This takes a few minutes.

### Verify

SSH in and check that the daemon is running:

```
ssh pi@mayo.local
systemctl status mayod
```

The LED will blink 3 times and go solid green on success, or blink SOS continuously on failure.
## Raspberry Pi Setup

Configuration is handled by cloud-init — a YAML file that runs once on first boot. This is done by the person preparing the Mayo product, the on-site setup of the box is a separate experience.



***********
DOUBLE CHECK BELOW STEPS FOR ACCORDANCE WITH PRODUCT_SPEC
***********




Before copying, edit both files to fill in your SSH public key, WiFi name, and WiFi password.


### Tighten the Modem udev Rule (Recommended)

The default udev rule in `pi/user-data` matches any USB serial device, which works fine when only the modem is connected. Once you have the modem in hand, lock it down to that specific device:

1. SSH into the Pi and run `lsusb`:
   ```
   Bus 001 Device 003: ID 0572:1340 Conexant Systems, Inc.
   ```

2. Edit the rule in `pi/user-data`, replacing the two broad lines with one specific one:
   ```
   SUBSYSTEM=="tty", SUBSYSTEMS=="usb", ATTRS{idVendor}=="0572", ATTRS{idProduct}=="1340", SYMLINK+="mayo-modem"
   ```
   Use the vendor and product IDs from your `lsusb` output.

3. Apply it on the Pi without reflashing:
   ```
   sudo nano /etc/udev/rules.d/99-mayo-modem.rules
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```

---

## macOS App — Building and Running

The Swift source files are in `macos_client/`. You'll create an Xcode project that points at them.

### Create the Xcode Project

1. Open Xcode → **File → New → Project**
2. Choose **macOS → App**
3. Set:
   - Product Name: `Mayo`
   - Interface: **SwiftUI**
   - Language: **Swift**
   - Uncheck "Include Tests"
4. Save the project inside `macos_client/` (Xcode will create a `Mayo/` subfolder there for the generated files)

### Configure the Target

**Deployment target:** In the project navigator, click the target → General → set "Minimum Deployments" to **macOS 13.0** (required for `MenuBarExtra`)

**Hide dock icon:** Target → Info tab → add a row:
- Key: `Application is agent (UIElement)`
- Type: Boolean
- Value: YES

### Add the Source Files

Xcode generates a `ContentView.swift` — delete it. Then drag these five files from `macos_client/` into the Xcode project navigator:

- `MayoApp.swift`
- `CallRecord.swift`
- `NCIDClient.swift`
- `ContentView.swift`
- `SettingsView.swift`

When prompted, make sure "Copy items if needed" is **unchecked** so Xcode references the files in place rather than duplicating them.

### Build & Run

- Hit **⌘R** — the app will appear in your menu bar with no dock icon
- To stop it, use the Quit option in the app menu or stop it in Xcode
- `print()` output appears in Xcode's console pane
- Mayo connects to the NCID server on launch and retries every 5 seconds on failure, so the UI can be tested without the Pi present
