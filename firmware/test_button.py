from machine import Pin
from time import sleep_ms


button = Pin(18, Pin.IN, Pin.PULL_UP)
stable_value = button.value()
presses = 0

print("Button test on GPIO18. Press and release the button.")
print("Initial GPIO18 level:", stable_value)
while True:
    value = button.value()
    if value != stable_value:
        sleep_ms(30)
        if button.value() == value:
            stable_value = value
            if value == 0:
                presses += 1
                print("Button presses:", presses)
            else:
                print("Button released: GPIO18 = 1")
    sleep_ms(5)
