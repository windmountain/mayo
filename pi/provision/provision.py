#!/usr/bin/env python3
"""
Mayo provisioning mode — Mode 1.

Runs when /etc/mayo/wifi.conf is absent. Sets up wlan0 as a WiFi access
point and serves the credentials form at http://192.168.4.1.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

INTERFACE    = 'wlan0'
AP_IP        = '192.168.4.1'
HOSTAPD_CONF = '/tmp/mayo-hostapd.conf'
DNSMASQ_CONF = '/tmp/mayo-dnsmasq.conf'

HOSTAPD_CONFIG = f"""\
interface={INTERFACE}
driver=nl80211
ssid=Mayo Setup
hw_mode=g
channel=6
wpa=2
wpa_passphrase=firsttimesetup
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
"""

DNSMASQ_CONFIG = f"""\
interface={INTERFACE}
bind-interfaces
dhcp-range=192.168.4.2,192.168.4.20,255.255.255.0,24h
address=/#/{AP_IP}
"""


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def run(cmd):
    subprocess.run(cmd, shell=True, check=True)


def main():
    log("Mayo: no WiFi credentials found — entering provisioning mode.")

    run(f'ip link set {INTERFACE} up')
    run(f'ip addr flush dev {INTERFACE}')
    run(f'ip addr add {AP_IP}/24 dev {INTERFACE}')

    Path(HOSTAPD_CONF).write_text(HOSTAPD_CONFIG)
    subprocess.Popen(['hostapd', HOSTAPD_CONF])
    time.sleep(2)

    Path(DNSMASQ_CONF).write_text(DNSMASQ_CONFIG)
    subprocess.Popen(['dnsmasq', f'--conf-file={DNSMASQ_CONF}', '--no-daemon'])

    log(f"Mayo: AP up — connect to 'Mayo Setup' and visit http://{AP_IP}")

    from provisioning.app import create_app
    app = create_app()
    app.run(host='0.0.0.0', port=80, debug=False)


if __name__ == '__main__':
    main()
