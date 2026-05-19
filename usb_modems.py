#!/usr/bin/env python3
"""
Enumerate USB voice/POTS modems and surface device info from USB descriptors.

Requirements:
    pip install pyusb
    System libusb: brew install libusb  /  apt install libusb-1.0-0  /  winget install libusb

On Linux you may need root or a udev rule:
    SUBSYSTEM=="usb", ATTRS{idVendor}=="XXXX", MODE="0664", GROUP="plugdev"
"""

import sys
import usb.core
import usb.util

# CDC class/subclass codes
CLASS_CDC = 0x02
SUBCLASS_ACM = 0x02
SUBCLASS_TELEPHONE = 0x03

# CDC functional descriptor type and subtypes
CS_INTERFACE = 0x24
CDC_HEADER = 0x00
CDC_CALL_MGMT = 0x01
CDC_ACM = 0x02
CDC_UNION = 0x06
CDC_COUNTRY_SELECTION = 0x07

# VIDs of known USB voice modem chipset vendors
KNOWN_MODEM_VIDS = {
    0x0572: "Conexant",
    0x11C1: "Agere / LSI",
    0x2478: "PCTEL",
    0x0BAF: "USRobotics",
    0x1D09: "Zoom Telephonics",
    0x0483: "STMicroelectronics",
    0x04B3: "IBM",
    0x077B: "Linksys",
}

MODEM_KEYWORDS = {"modem", "voice", "v.90", "v.92", "56k", "pots", "pstn", "fax", "dialup", "dial-up"}


def safe_string(dev, index):
    if not index:
        return None
    try:
        return usb.util.get_string(dev, index)
    except (usb.core.USBError, ValueError):
        return None


def parse_cdc_functional_descriptors(extra):
    caps = {}
    data = bytes(extra)
    i = 0
    while i < len(data):
        length = data[i]
        if length < 3 or i + length > len(data):
            break
        desc_type = data[i + 1]
        subtype = data[i + 2]

        if desc_type == CS_INTERFACE:
            if subtype == CDC_CALL_MGMT and length >= 4:
                bm = data[i + 3]
                caps["call_management"] = {
                    "device_handles_call_mgmt": bool(bm & 0x01),
                    "call_mgmt_over_data_interface": bool(bm & 0x02),
                }
            elif subtype == CDC_ACM and length >= 4:
                bm = data[i + 3]
                caps["abstract_control_model"] = {
                    "comm_feature": bool(bm & 0x01),
                    "line_coding_and_state": bool(bm & 0x02),
                    "send_break": bool(bm & 0x04),
                    "network_connection": bool(bm & 0x08),
                }
            elif subtype == CDC_UNION and length >= 5:
                caps["union"] = {
                    "control_interface": data[i + 3],
                    "subordinate_interfaces": list(data[i + 4 : i + length]),
                }
            elif subtype == CDC_COUNTRY_SELECTION and length >= 4:
                # Presence alone is the signal; country codes are informational
                n_countries = (length - 4) // 2
                codes = []
                for j in range(n_countries):
                    offset = i + 4 + j * 2
                    if offset + 1 < i + length:
                        codes.append(int.from_bytes(data[offset : offset + 2], "little"))
                caps["country_selection"] = {
                    "pstn_regulated": True,
                    "country_codes": codes,
                }

        i += max(length, 1)

    return caps


def is_cdc_modem_interface(intf):
    return intf.bInterfaceClass == CLASS_CDC and intf.bInterfaceSubClass in (
        SUBCLASS_ACM,
        SUBCLASS_TELEPHONE,
    )


def modem_confidence(dev, interfaces, cdc_caps, product_str, manufacturer_str):
    """
    Return (is_voice_modem, reasons) based on available signals.
    Plain CDC ACM serial adapters are excluded unless corroborating signals appear.
    """
    reasons = []

    if "country_selection" in cdc_caps:
        reasons.append("PSTN Country Selection descriptor present")

    if dev.idVendor in KNOWN_MODEM_VIDS:
        reasons.append(f"Known modem chipset vendor ({KNOWN_MODEM_VIDS[dev.idVendor]})")

    combined = " ".join(filter(None, [product_str, manufacturer_str])).lower()
    matched = [kw for kw in MODEM_KEYWORDS if kw in combined]
    if matched:
        reasons.append(f"Product string keywords: {', '.join(matched)}")

    for intf in interfaces:
        if intf.bInterfaceSubClass == SUBCLASS_TELEPHONE:
            reasons.append("CDC Telephone Control Model interface")
            break

    acm = cdc_caps.get("abstract_control_model", {})
    if acm.get("line_coding_and_state") and not reasons:
        # Line coding alone is weak — only use it when something else fires too
        pass

    return bool(reasons), reasons


def describe_device(dev):
    product_str = safe_string(dev, dev.iProduct)
    manufacturer_str = safe_string(dev, dev.iManufacturer)

    interfaces = []
    cdc_caps = {}
    config_error = None

    try:
        for cfg in dev:
            for intf in cfg:
                if is_cdc_modem_interface(intf):
                    if intf.extra_descriptors:
                        caps = parse_cdc_functional_descriptors(intf.extra_descriptors)
                        cdc_caps.update(caps)
                    interfaces.append(intf)
    except usb.core.USBError as e:
        config_error = str(e)

    is_modem, reasons = modem_confidence(
        dev, interfaces, cdc_caps, product_str, manufacturer_str
    )

    port_path = list(dev.port_numbers) if dev.port_numbers else []

    return {
        "is_voice_modem": is_modem,
        "confidence_reasons": reasons,
        "location": {
            "bus": dev.bus,
            "address": dev.address,
            "port_path": port_path,
        },
        "ids": {
            "vendor": f"0x{dev.idVendor:04x}",
            "product": f"0x{dev.idProduct:04x}",
        },
        "strings": {
            "manufacturer": manufacturer_str,
            "product": product_str,
            "serial": safe_string(dev, dev.iSerialNumber),
        },
        "usb_version": f"{dev.bcdUSB >> 8}.{(dev.bcdUSB >> 4) & 0xF}{dev.bcdUSB & 0xF}",
        "cdc_capabilities": cdc_caps,
        "config_error": config_error,
    }


def find_usb_voice_modems():
    try:
        all_devices = list(usb.core.find(find_all=True))
    except usb.core.NoBackendError:
        print("Error: libusb not found.", file=sys.stderr)
        print("  macOS  : brew install libusb", file=sys.stderr)
        print("  Linux  : apt install libusb-1.0-0", file=sys.stderr)
        print("  Windows: winget install libusb", file=sys.stderr)
        sys.exit(1)

    results = []
    for dev in all_devices:
        has_cdc_modem_intf = False
        try:
            for cfg in dev:
                for intf in cfg:
                    if is_cdc_modem_interface(intf):
                        has_cdc_modem_intf = True
                        break
                if has_cdc_modem_intf:
                    break
        except usb.core.USBError:
            pass

        # Also catch devices where the known VID alone warrants inspection,
        # even if we couldn't read interfaces (e.g., permission denied)
        vid_known = dev.idVendor in KNOWN_MODEM_VIDS

        if has_cdc_modem_intf or vid_known:
            info = describe_device(dev)
            if info["is_voice_modem"]:
                results.append(info)

    return results


def print_device(info):
    loc = info["location"]
    port_path = " → ".join(str(p) for p in loc["port_path"]) or "unknown"
    print(f"Bus {loc['bus']:03d}  Address {loc['address']:03d}  Port path: {port_path}")

    s = info["strings"]
    mfr = s["manufacturer"] or "(no manufacturer string)"
    prod = s["product"] or "(no product string)"
    print(f"  Make / Model  : {mfr} — {prod}")
    print(f"  VID : PID     : {info['ids']['vendor']} : {info['ids']['product']}")
    if s["serial"]:
        print(f"  Serial        : {s['serial']}")
    print(f"  USB version   : {info['usb_version']}")

    print(f"  Detected by   :")
    for reason in info["confidence_reasons"]:
        print(f"    • {reason}")

    caps = info["cdc_capabilities"]
    if caps:
        print("  CDC Capabilities:")
        if "country_selection" in caps:
            cs = caps["country_selection"]
            codes = ", ".join(f"0x{c:04x}" for c in cs["country_codes"]) or "none listed"
            print(f"    PSTN country codes : {codes}")
        if "abstract_control_model" in caps:
            acm = caps["abstract_control_model"]
            active = [k for k, v in acm.items() if v]
            print(f"    ACM flags          : {', '.join(active) if active else 'none'}")
        if "call_management" in caps:
            cm = caps["call_management"]
            active = [k for k, v in cm.items() if v]
            print(f"    Call management    : {', '.join(active) if active else 'none'}")
        if "union" in caps:
            u = caps["union"]
            print(f"    Union              : control={u['control_interface']}  subordinates={u['subordinate_interfaces']}")

    if info["config_error"]:
        print(f"  Warning: could not fully read config: {info['config_error']}")

    print()


def main():
    modems = find_usb_voice_modems()
    if not modems:
        print("No USB voice/POTS modems found.")
        print("(Run as root on Linux if devices are connected but not appearing.)")
        return
    print(f"Found {len(modems)} USB voice modem(s):\n")
    for m in modems:
        print_device(m)


if __name__ == "__main__":
    main()
