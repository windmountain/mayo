from flask import Flask, render_template, request
from pathlib import Path
import subprocess
import yaml


def create_app():
    app = Flask(__name__)

    @app.route('/', methods=['GET', 'POST'])
    def index():
        if request.method == 'POST':
            ssid     = request.form['ssid'].strip()
            password = request.form['password']
            _save_and_reboot(ssid, password)
            return render_template('saved.html', ssid=ssid)
        return render_template('index.html')

    return app


def _save_and_reboot(ssid: str, password: str):
    Path('/etc/mayo').mkdir(exist_ok=True)
    Path('/etc/mayo/wifi.conf').write_text(f'SSID={ssid}\n')

    netplan = {
        'network': {
            'version': 2,
            'wifis': {
                'wlan0': {
                    'dhcp4': True,
                    'optional': True,
                    'access-points': {
                        ssid: {'password': password}
                    }
                }
            }
        }
    }
    Path('/etc/netplan/50-mayo-wifi.yaml').write_text(
        yaml.dump(netplan, default_flow_style=False)
    )

    subprocess.Popen(['bash', '-c', 'sleep 3 && reboot'])
