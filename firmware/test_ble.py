import bluetooth
import gc
import json
import network
import os


DEVICE_NAME = "ESP32-Climate"
SERVICE_UUID = bluetooth.UUID("3ab028af-ec9c-4d9d-92aa-4f6507000001")
READINGS_UUID = bluetooth.UUID("3ab028af-ec9c-4d9d-92aa-4f6507000002")
UPDATES_UUID = bluetooth.UUID("3ab028af-ec9c-4d9d-92aa-4f6507000003")
IRQ_CENTRAL_DISCONNECT = 2
UPDATE_FIELDS = (
    "temperature_c",
    "humidity_percent",
    "light_percent",
    "temperature_limit_c",
    "alert_active",
)


def encode_update(values):
    # A compact record fits in a notification at the default ATT MTU.
    fields = [values[name] for name in UPDATE_FIELDS]
    return ",".join("-" if value is None else str(int(value)) for value in fields).encode()


def run_ble_test():
    for interface in (network.STA_IF, network.AP_IF):
        wifi = network.WLAN(interface)
        if wifi.active():
            wifi.active(False)
    gc.collect()

    print("Starting BLE with Wi-Fi off. MicroPython:", os.uname().release)
    radio = bluetooth.BLE()
    radio.active(True)
    running = True
    try:
        from station import ClimateStation

        station = ClimateStation()

        name = DEVICE_NAME.encode()
        advertisement = b"\x02\x01\x06" + bytes((len(name) + 1, 0x09)) + name
        readings = (READINGS_UUID, bluetooth.FLAG_READ)
        updates = (UPDATES_UUID, bluetooth.FLAG_NOTIFY)
        service = (SERVICE_UUID, (readings, updates))
        ((readings_handle, updates_handle),) = radio.gatts_register_services((service,))
        radio.gatts_set_buffer(readings_handle, 256)

        def advertise():
            radio.gap_advertise(250_000, adv_data=advertisement)

        def on_event(event, _):
            if running and event == IRQ_CENTRAL_DISCONNECT:
                advertise()

        def publish_readings(values):
            radio.gatts_write(readings_handle, json.dumps(values).encode())
            radio.gatts_write(updates_handle, encode_update(values), True)

        radio.irq(on_event)
        publish_readings(station.readings())
        advertise()
        print("BLE device:", DEVICE_NAME)
        print("Read-only characteristic:", READINGS_UUID)
        print("Notifications characteristic:", UPDATES_UUID)
        station.run(on_readings=publish_readings)
    finally:
        running = False
        radio.active(False)


run_ble_test()
