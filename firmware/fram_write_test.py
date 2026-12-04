from machine import I2C, Pin

FRAM_ADDRESS = 0x50
MEMORY_ADDRESS = 0x0000
PAYLOAD = b"MicroPython FRAM test"

i2c = I2C(
    0,
    sda=Pin(21),
    scl=Pin(22),
    freq=100_000,
)

if FRAM_ADDRESS not in i2c.scan():
    raise RuntimeError("FRAM address not responding")

i2c.writeto_mem(
    FRAM_ADDRESS,
    MEMORY_ADDRESS,
    PAYLOAD,
    addrsize=16,
)

print("FRAM write completed")
print("Memory address:", hex(MEMORY_ADDRESS))
print("Bytes written:", len(PAYLOAD))
print("Payload:", PAYLOAD)