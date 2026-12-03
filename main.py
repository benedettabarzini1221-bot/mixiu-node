"""Xray / VLESS node wrapper for Infrlo (and any $PORT-based PaaS).

Runs Xray with a VLESS + WebSocket inbound on the platform-assigned port.
The platform terminates TLS at its edge (the app's HTTPS subdomain), so
Xray itself serves plain WebSocket on $PORT — no TLS config needed here.

Entry point: python main.py  (set as the run/start command in the dashboard)
Env:  PORT  — port the platform assigns (default 8080)
       WS_PATH — websocket path (default /vless)
       VLESS_UUID — client UUID (default: the user's existing UUID)
"""
import os
import json
import time
import zipfile
import subprocess
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
XRAY_URL = "https://github.com/XTLS/Xray-core/releases/latest/download/Xray-linux-64.zip"
XRAY_BIN = os.path.join(BASE, "xray")
CONFIG_PATH = os.path.join(BASE, "config.json")

PORT = int(os.environ.get("PORT", "8080"))
WS_PATH = os.environ.get("WS_PATH", "/vless")
UUID = os.environ.get("VLESS_UUID", "dc95a279-d029-4523-b935-83bc0fdece93")


def download_xray():
    if os.path.isfile(XRAY_BIN):
        os.chmod(XRAY_BIN, 0o755)
        print("xray already downloaded", flush=True)
        return
    zip_path = os.path.join(BASE, "xray.zip")
    last_err = None
    for attempt in (1, 2, 3):
        try:
            print("downloading xray (attempt %d)..." % attempt, flush=True)
            urllib.request.urlretrieve(XRAY_URL, zip_path)
            break
        except Exception as e:  # noqa: BLE001 - retry on any download error
            last_err = e
            print("download failed: %s" % e, flush=True)
            time.sleep(3)
    else:
        raise RuntimeError("xray download failed after 3 attempts: %s" % last_err)
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extract("xray", BASE)
    os.chmod(XRAY_BIN, 0o755)
    os.remove(zip_path)
    print("xray ready", flush=True)


def write_config():
    cfg = {
        "log": {"loglevel": "warning"},
        "inbounds": [
            {
                "port": PORT,
                "listen": "0.0.0.0",
                "protocol": "vless",
                "settings": {
                    "clients": [{"id": UUID, "flow": ""}],
                    "decryption": "none",
                },
                "streamSettings": {
                    "network": "ws",
                    "wsSettings": {"path": WS_PATH},
                },
            }
        ],
        "outbounds": [{"protocol": "freedom", "settings": {}}],
    }
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f)
    print("config written (port %d, ws path %s)" % (PORT, WS_PATH), flush=True)


def main():
    download_xray()
    write_config()
    print("starting xray on port %d ..." % PORT, flush=True)
    while True:
        p = subprocess.run([XRAY_BIN, "-c", CONFIG_PATH])
        print("xray exited with code %s, restarting in 3s..." % p.returncode, flush=True)
        time.sleep(3)


if __name__ == "__main__":
    main()
