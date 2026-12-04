from machine import I2C, Pin

FRAM_ADDRESS = 0x50
MEMORY_ADDRESS = 0x0000
EXPECTED = b"MicroPython FRAM test"

i2c = I2C(
    0,
    sda=Pin(21),
    scl=Pin(22),
    freq=100_000,
)

if FRAM_ADDRESS not in i2c.scan():
    raise RuntimeError("FRAM address not responding")

payload = i2c.readfrom_mem(
    FRAM_ADDRESS,
    MEMORY_ADDRESS,
    len(EXPECTED),
    addrsize=16,
)

print("Memory address:", hex(MEMORY_ADDRESS))
print("Bytes read:", len(payload))
print("Payload:", payload)
print("Match:", payload == EXPECTED)

if payload != EXPECTED:
    raise RuntimeError("FRAM payload mismatch")