from machine import I2C, Pin

EXPECTED_DEVICES = {
    0x50: "FRAM",
    0x57: "RTC module EEPROM",
    0x68: "DS3231 RTC",
}

i2c = I2C(
    0,
    sda=Pin(21),
    scl=Pin(22),
    freq=100_000,
)

devices = i2c.scan()

print("I2C devices found:", len(devices))

for address in devices:
    print(
        hex(address),
        EXPECTED_DEVICES.get(address, "Unknown device"),
    )

print()
print("FRAM address responding:", 0x50 in devices)