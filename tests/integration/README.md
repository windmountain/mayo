# Mayo Integration Testing

Full end-to-end tests using real hardware:

![Integration test diagram](diagram.png)

> Regenerate with `bash build-diagrams.sh` from the repo root (requires Graphviz: `brew install graphviz`)

A SIP (Session Initiation Protocol) client on the Mac Mini places a call through the HT802 with a known caller ID. The HT802 generates an analog signal on its FXS port, the Mayo box decodes the caller ID, and the test verifies it appears correctly in the macOS app.

---

## Hardware setup

- Grandstream HT802-V2
- Mac Mini with an Ethernet port (or USB-to-Ethernet adapter)
- Ethernet cable (straight-through; HT802 supports auto-MDI/MDIX)
- RJ11 cable from HT802 FXS port 1 to Mayo box input

---

## Network setup — static IP (no router needed)

### 1. Set a static IP on the Mac Mini

Open **System Settings → Network → Ethernet**, click **Details**, go to **TCP/IP**, and set:

- Configure IPv4: **Manually**
- IP Address: `192.168.2.1`
- Subnet Mask: `255.255.255.0`
- Router: (leave blank)

### 2. Connect the HT802

Plug an Ethernet cable between the Mac Mini and the HT802's LAN port. Power the HT802.

### 3. Configure the HT802 via web UI

The HT802 defaults to DHCP and won't have an IP yet. To reach it, temporarily set your Mac's Ethernet to the same subnet the HT802 uses for its fallback IP — or connect it to a router first, find its DHCP address, then reconfigure.

Once you can reach the web UI (default credentials: `admin` / `admin`), go to **Basic Settings** and set:

- IP Address: `192.168.2.2`
- Subnet Mask: `255.255.255.0`
- Default Gateway: `192.168.2.1`
- DNS: `8.8.8.8` (or leave blank)
- DHCP: **Static**

Click **Apply** and reboot the HT802. The web UI will now be at `http://192.168.2.2`.

### 4. Configure a SIP account on the HT802

The HT802 needs a SIP registrar to place calls. For local testing without an external SIP server, you can run a lightweight SIP server on the Mac Mini (e.g. [Asterisk](https://www.asterisk.org/) or [Kamailio](https://www.kamailio.org/)), or use a free SIP provider.

---

## Placing a test call

_(Scripts to be added here)_
