from machine import ADC, Pin
from time import sleep_ms


digital_output = Pin(27, Pin.IN)
analog_output = ADC(Pin(34), atten=ADC.ATTN_11DB)

for condition in ("COVERED", "FLASHLIGHT", "COVERED AGAIN"):
    print("Prepare:", condition, "(sampling starts in 5 seconds)")
    sleep_ms(5000)
    print("Sampling:", condition)
    samples = []
    digital_levels = set()
    for _ in range(9):
        samples.append(analog_output.read_u16())
        digital_levels.add(digital_output.value())
        sleep_ms(250)

    samples.sort()
    print(condition, "A0 min/median/max:", samples[0], samples[4], samples[-1],
          "D0:", sorted(digital_levels))
