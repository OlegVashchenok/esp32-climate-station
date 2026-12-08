import network

from station import ClimateStation


DIRECT_WIFI_SSID = "ESP32-Climate"
WIFI_AUTH_WPA2_PSK = 3


def run_station(wifi=None):
    station = ClimateStation()
    if wifi is None:
        station.run()
        return

    from web import DashboardServer, HTTP_PORT

    address = wifi.ifconfig()[0]
    try:
        server = DashboardServer(address, station.readings)
    except OSError as error:
        print("Dashboard startup failed:", error)
        station.run()
        return
    print("Dashboard: http://{}:{}/".format(address, HTTP_PORT))
    print("Readings API: http://{}:{}/readings".format(address, HTTP_PORT))
    try:
        station.run(service=server.poll)
    finally:
        server.close()


def run_direct_ap(password):
    if not 8 <= len(password) <= 63 or any(not 32 <= ord(char) <= 126 for char in password):
        raise ValueError("Use 8–63 printable ASCII characters for the access point password")

    wifi = network.WLAN(network.AP_IF)
    if wifi.active():
        raise RuntimeError("An ESP32 access point is already active")
    wifi.active(True)
    try:
        wifi.config(essid=DIRECT_WIFI_SSID, authmode=WIFI_AUTH_WPA2_PSK, password=password)
        print("Join Wi-Fi network:", DIRECT_WIFI_SSID)
        run_station(wifi)
    finally:
        wifi.active(False)


if __name__ == "__main__":
    try:
        from wifi_config import AP_PASSWORD
    except ImportError:
        wifi = network.WLAN(network.STA_IF)
        run_station(wifi if wifi.isconnected() else None)
    else:
        run_direct_ap(AP_PASSWORD)
