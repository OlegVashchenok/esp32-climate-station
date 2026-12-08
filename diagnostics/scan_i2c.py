from machine import I2C, Pin


i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100_000)
addresses = i2c.scan()
print("I2C addresses:", [hex(address) for address in addresses])
