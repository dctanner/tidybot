"""Fixed NetworkManager operations for Studio. No password in argv, logs or replies."""

import json
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

NM = "org.freedesktop.NetworkManager"
ROOT = "/org/freedesktop/NetworkManager"


def run(*args):
    return subprocess.check_output(
        args, text=True, stderr=subprocess.DEVNULL, timeout=10
    ).strip()


def valid_country(code):
    return (
        isinstance(code, str)
        and re.fullmatch("[A-Z]{2}", code)
        and any(
            row.startswith(code + "\t")
            for row in Path("/usr/share/zoneinfo/iso3166.tab").read_text().splitlines()
        )
    )


def credentials(ssid, password, security):
    if (
        not isinstance(ssid, str)
        or not (1 <= len(ssid.encode()) <= 32)
        or not ssid.isprintable()
    ):
        raise ValueError("SSID")
    if (
        security not in ("wpa-psk", "sae")
        or not isinstance(password, str)
        or not password.isprintable()
        or not 8 <= len(password.encode()) <= 63
    ):
        raise ValueError("Only secured personal networks are supported")


def network(req):
    import dbus

    bus = dbus.SystemBus()

    def obj(path):
        return bus.get_object(NM, path)

    def prop(path, iface, name):
        return dbus.Interface(obj(path), "org.freedesktop.DBus.Properties").Get(
            NM + iface, name
        )

    nm = dbus.Interface(obj(ROOT), NM)
    wlan = nm.GetDeviceByIpIface("wlan0")
    eth = nm.GetDeviceByIpIface("eth0")

    def address(dev):
        if prop(dev, ".Device", "State") != 100:
            return ""
        path = prop(dev, ".Device", "Ip4Config")
        if path == "/":
            return ""
        return next(
            (str(v["address"]) for v in prop(path, ".IP4Config", "AddressData")), ""
        )

    def name(ap):
        return bytes(prop(ap, ".AccessPoint", "Ssid")).decode(errors="replace")

    def status():
        ap = prop(wlan, ".Device.Wireless", "ActiveAccessPoint")
        country = re.search(
            r"^country ([A-Z]{2}):", run("/usr/sbin/iw", "reg", "get"), re.MULTILINE
        )
        return {
            "ethernet": address(eth),
            "ip": address(wlan),
            "ssid": name(ap) if ap != "/" else "",
            "country": country[1] if country else "",
            "enabled": bool(prop(ROOT, "", "WirelessEnabled")),
        }

    op = req["op"]
    if op == "network":
        return status()
    if not address(eth):
        return {"error": "Keep Ethernet connected during Wi-Fi setup."}
    if op == "scan":
        code = req["country"]
        if not valid_country(code):
            return {"error": "Select your actual country (two-letter ISO code)."}
        if status()["country"] != code:
            run("/usr/bin/raspi-config", "nonint", "do_wifi_country", code)
        run("/usr/bin/nmcli", "radio", "wifi", "on")
        for _ in range(20):
            if prop(wlan, ".Device", "State") >= 30:
                break
            time.sleep(0.25)
        if status()["country"] != code:
            return {"error": "Regulatory country could not be confirmed."}
        run(
            "/usr/bin/nmcli",
            "-t",
            "-f",
            "SSID",
            "device",
            "wifi",
            "list",
            "ifname",
            "wlan0",
            "--rescan",
            "yes",
        )
        names = set()
        for ap in dbus.Interface(
            obj(wlan), NM + ".Device.Wireless"
        ).GetAllAccessPoints():
            ssid = name(ap)
            if ssid and ssid.isprintable():
                names.add(ssid)
        return dict(**status(), networks=sorted(names)[:60])
    if op != "join":
        raise ValueError("operation")
    ssid, password, security = req["ssid"], req["password"], req["security"]
    credentials(ssid, password, security)
    if not status()["country"] or not status()["enabled"]:
        return {"error": "Set country and scan first."}
    # Save only after successful authentication, association and DHCP. No shell,
    # disconnect, global route changes, or edits to existing wired/Wi-Fi profiles.
    ident = str(uuid.uuid4())
    settings = dbus.Dictionary(
        {
            "connection": {
                "id": "TidyBot " + ident[:8],
                "uuid": ident,
                "type": "802-11-wireless",
                "interface-name": "wlan0",
                "autoconnect": dbus.Boolean(True),
                "autoconnect-priority": dbus.Int32(10),
            },
            "802-11-wireless": {
                "ssid": dbus.ByteArray(ssid.encode()),
                "mode": "infrastructure",
                "security": "802-11-wireless-security",
            },
            "802-11-wireless-security": {
                "key-mgmt": security,
                "psk": password,
                "psk-flags": dbus.UInt32(0),
            },
            "ipv4": {
                "method": "auto",
                "may-fail": dbus.Boolean(False),
                "route-metric": dbus.Int64(650),
            },
            "ipv6": {"method": "auto", "route-metric": dbus.Int64(650)},
        },
        signature="sa{sv}",
    )
    config, active, _ = nm.AddAndActivateConnection2(
        settings,
        wlan,
        dbus.ObjectPath("/"),
        dbus.Dictionary({"persist": "memory"}, signature="sv"),
    )
    profile = dbus.Interface(obj(config), NM + ".Settings.Connection")
    saved = False
    try:
        for _ in range(48):
            state = prop(active, ".Connection.Active", "State")
            if state == 2:
                details = status()
                if (
                    details["ssid"] == ssid
                    and details["ip"]
                    and prop(wlan, ".Device", "ActiveConnection") == active
                ):
                    profile.Save()
                    saved = True
                    return details
            if state >= 3:
                break
            time.sleep(0.5)
        return {
            "error": "No Wi-Fi lease. Check network, security and password. Keep Ethernet plugged in."
        }
    finally:
        if not saved:
            profile.Delete()


if __name__ == "__main__":
    try:
        result = network(json.loads(sys.stdin.buffer.read(2048)))
    except Exception:  # noqa: BLE001 - never return D-Bus errors containing credentials
        result = {
            "error": "NetworkManager could not complete the request. Keep Ethernet connected."
        }
    print(json.dumps(result))
