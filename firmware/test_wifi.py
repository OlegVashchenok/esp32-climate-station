import errno
import network
import socket
from time import sleep_ms, ticks_diff, ticks_ms


def check_gateway(gateway):
    if gateway == "0.0.0.0":
        print("Gateway check skipped: no IPv4 gateway")
        return

    for port in (80, 443):
        client = socket.socket()
        try:
            client.settimeout(2)
            client.connect((gateway, port))
        except OSError as error:
            if error.args and error.args[0] == errno.ECONNREFUSED:
                print("Gateway TCP", port, "refused the connection")
                return
            print("Gateway TCP", port, "failed:", error)
        else:
            print("Gateway TCP", port, "connected")
            return
        finally:
            client.close()


def test_connection(ssid, password, disable_power_save=False):
    wifi = network.WLAN(network.STA_IF)
    if wifi.active():
        wifi.active(False)
        sleep_ms(500)
    wifi.active(True)
    if hasattr(wifi, "ipconfig") and not wifi.ipconfig("dhcp4"):
        wifi.ipconfig(dhcp4=True)

    print("Connecting to Wi-Fi...")
    connected = False
    try:
        if disable_power_save:
            # ESP32 uses WIFI_PS_NONE (0) on builds without the named constant.
            wifi.config(pm=getattr(network.WLAN, "PM_NONE", 0))
            print("Wi-Fi power management mode:", wifi.config("pm"), "(0 means off)")
        wifi.connect(ssid, password)
        started_at = ticks_ms()
        while not wifi.isconnected():
            status = wifi.status()
            if status < 0 or ticks_diff(ticks_ms(), started_at) >= 20_000:
                raise RuntimeError("Wi-Fi connection failed (status {}, IP {})".format(status, wifi.ifconfig()[0]))
            sleep_ms(250)
        connected = True
        ip_address, subnet, gateway, _ = wifi.ifconfig()
        print("Wi-Fi connected. IP:", ip_address, "subnet:", subnet, "gateway:", gateway)
        if hasattr(wifi, "ipconfig"):
            print("IPv4 DHCP enabled:", wifi.ipconfig("dhcp4"))
        check_gateway(gateway)
    finally:
        if not connected:
            wifi.disconnect()
