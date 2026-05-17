# Mayo — Product Spec

## Overview.

Mayo is a solution for getting caller ID data out of analog phone lines and into a macOS menu bar app so that the info can be seen and copied for pasting elsewhere.

There is a physical box that accepts one to four phone lines in and out. Inside that box are USB modems and a Raspberry Pi. Caller ID data is silently intercepted from the phone lines and broadcast over a TCP service on the local network.

## End User Experience

### Menu Bar Icon

- Mayo lives in the macOS menu bar (top-right area near the clock)
- Clicking the icon opens a popover panel

### Call List Popover

- Shows the **4 most recent calls**, newest first
- Each entry displays:
  - Caller name
  - Phone number
  - Time of call (time only if today; date + time if older)
- Clicking an entry **copies the phone number to the clipboard**
- Shows a connection status indicator (connected / disconnected)
- Includes a Settings link and a Quit button

### Settings Panel

- Accessible via a Settings link in the popover
- Fields:
  - **Host** (default: `raspberrypi.local`)
  - **Port** (default: `3333`)
- A Reconnect button applies new settings immediately

## Installation Experience

- Plug the box into power.
- On your computer, look for a wifi network named "Mayo Configuration" and connect to it.
- Browse to mayo.local and see a configuration page asking for your wifi network and password. Enter them, and click the button labeled "Connect and Restart"
- Connect your computer back to your wifi network.
- On your computer, refresh mayo.local to see a page showing diagnostic/status info for the box.
- Disconnect 1-4 phone lines from the phone or phones. Plug them into the jacks on the box labeled "input".
- Use included RJ11 patch cables to connect the "output" jacks on the box back to the phone or phones.
- On the mayo.local diagnostic page, you should see the correct number of modems installed and connected.
- Make or receive a few phone calls to confirm the phone lines are acting as usual.
- From mayo.local, download the macOS app and follow the provided instructions to install it.

## Out of Scope

- Call history persistence
- Outbound dialing
- iOS / other platforms
