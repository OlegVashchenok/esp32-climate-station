from machine import ADC, I2C, Pin
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

import dht
import framebuf


TEMPERATURE_THRESHOLDS = (20, 23, 26, 29)
UPDATE_INTERVAL_MS = 2200


def relative_light_percent(raw_value):
    # Provisional reference points from bench measurements.
    return max(0, min(100, (raw_value - 34_000) * 100 // 24_000))


class Display:
    ADDRESS = 0x3C

    def __init__(self):
        self.bus = I2C(0, scl=Pin(22), sda=Pin(21), freq=100_000)
        self.pixels = bytearray(96)
        self.text = framebuf.FrameBuffer(self.pixels, 96, 8, framebuf.MONO_VLSB)
        self.ready = False

    def write(self, prefix, data):
        if self.bus.writeto(self.ADDRESS, prefix + data) != len(data) + 1:
            raise OSError("Incomplete OLED write")

    def write_row(self, page, pixels):
        self.write(b"\x00", bytes((0xB0 | page,)))
        self.write(b"\x00", b"\x00")  # Low column address bits.
        self.write(b"\x00", b"\x10")  # High column address bits.
        for offset in range(0, len(pixels), 8):
            self.write(b"\x40", pixels[offset : offset + 8])

    def clear(self):
        for command in (
            b"\xae",      # Display off.
            b"\xa8\x3f",  # 64 rows.
            b"\xda\x12",  # COM pins for the 128x64 layout.
            b"\xa1",      # Column direction.
            b"\xc8",      # Row direction.
            b"\x20\x02",  # Page addressing.
            b"\xa4",      # Show display memory.
            b"\xa6",      # Normal display.
        ):
            self.write(b"\x00", command)

        blank = bytes(128)
        for page in range(8):
            self.write_row(page, blank)

    def show(self, lines):
        if not self.ready:
            self.clear()
        for page, line in zip((0, 2, 4, 6), lines):
            self.text.fill(0)
            self.text.text(line, 0, 0, 1)
            self.write_row(page, self.pixels)
        if not self.ready:
            self.write(b"\x00", b"\x8d\x14")  # Enable the charge pump.
            self.write(b"\x00", b"\xaf")      # Display on.
            self.ready = True


class ClimateStation:
    def __init__(self):
        self.sensor = dht.DHT11(Pin(4))
        self.light_input = ADC(Pin(34), atten=ADC.ATTN_11DB)
        self.light_digital = Pin(27, Pin.IN)
        self.button = Pin(18, Pin.IN, Pin.PULL_UP)
        self.led = Pin(23, Pin.OUT, value=0)
        self.display = Display()

        self.threshold_index = 0
        self.temperature = None
        self.humidity = None
        self.light_percent = None
        self.button_level = self.stable_button_level = self.button.value()
        self.button_changed_at = ticks_ms()

    def readings(self):
        threshold = TEMPERATURE_THRESHOLDS[self.threshold_index]
        return {
            "temperature_c": self.temperature,
            "humidity_percent": self.humidity,
            "light_percent": self.light_percent,
            "temperature_limit_c": threshold,
            "alert_active": self.temperature is not None and self.temperature >= threshold,
        }

    def poll_button(self):
        level = self.button.value()
        now = ticks_ms()
        if level != self.button_level:
            self.button_level = level
            self.button_changed_at = now
        elif level != self.stable_button_level and ticks_diff(now, self.button_changed_at) >= 30:
            self.stable_button_level = level
            if level == 0:
                self.threshold_index = (self.threshold_index + 1) % len(TEMPERATURE_THRESHOLDS)
                values = self.readings()
                self.led.value(values["alert_active"])
                print("Temperature threshold:", values["temperature_limit_c"], "C")

    def sample(self):
        try:
            self.sensor.measure()
            self.temperature = self.sensor.temperature()
            self.humidity = self.sensor.humidity()
            print("Temperature:", self.temperature, "C")
            print("Humidity:", self.humidity, "%")
        except OSError as error:
            self.temperature = self.humidity = None
            print("DHT11 read failed:", error)

        try:
            samples = [self.light_input.read_u16()]
            for _ in range(4):
                sample_at = ticks_add(ticks_ms(), 50)
                while ticks_diff(sample_at, ticks_ms()) > 0:
                    self.poll_button()
                    sleep_ms(5)
                samples.append(self.light_input.read_u16())
            samples.sort()
            raw_light = samples[2]
            self.light_percent = relative_light_percent(raw_light)
            print("Light A0:", raw_light, "D0:", self.light_digital.value(),
                  "Relative:", self.light_percent, "%")
        except OSError as error:
            self.light_percent = None
            print("Light read failed:", error)

    def run(self, service=None, on_readings=None):
        sample_at = ticks_add(ticks_ms(), 2000)
        while True:
            self.poll_button()
            if service is not None:
                service()
            if ticks_diff(ticks_ms(), sample_at) >= 0:
                sample_at = ticks_add(ticks_ms(), UPDATE_INTERVAL_MS)
                self.sample()
                values = self.readings()
                self.led.value(values["alert_active"])
                if on_readings is not None:
                    on_readings(values)

                temperature = self.temperature
                light = self.light_percent
                try:
                    self.display.show((
                        "Limit: {} C".format(values["temperature_limit_c"]),
                        "DHT11 error" if temperature is None else "Temp: {} C".format(temperature),
                        "" if self.humidity is None else "Hum: {} %".format(self.humidity),
                        "Light error" if light is None else "Light: {} %".format(light),
                    ))
                except OSError as error:
                    self.display.ready = False
                    print("OLED write failed:", error)
            sleep_ms(5)
