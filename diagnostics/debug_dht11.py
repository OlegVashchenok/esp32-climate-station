from machine import Pin, time_pulse_us
from time import sleep_ms


data = Pin(4, Pin.OPEN_DRAIN, pull=None, value=1)

for attempt in range(1, 4):
    sleep_ms(2100)
    idle_level = data.value()

    data.value(0)
    sleep_ms(20)
    data.value(1)  # Release DATA so the sensor can drive it.

    low_us = time_pulse_us(data, 0, 1000)
    high_us = time_pulse_us(data, 1, 1000) if low_us >= 0 else None

    print("Attempt:", attempt, "Idle:", idle_level)
    print("LOW (us):", low_us, "HIGH (us):", high_us)
