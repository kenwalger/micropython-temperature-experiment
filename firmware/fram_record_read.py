from machine import I2C, Pin
import json
import binascii
import struct

FRAM_ADDRESS = 0x50
RECORD_ADDRESS = 0x0100
RECORD_SIZE = 512
HEADER_SIZE = 6
MAX_PAYLOAD_SIZE = RECORD_SIZE - HEADER_SIZE

i2c = I2C(
    0,
    sda=Pin(21),
    scl=Pin(22),
    freq=100_000,
)


def read_record(address: int) -> dict:
    """Retrieve and validate a stored FRAM observation."""
    header = i2c.readfrom_mem(
        FRAM_ADDRESS,
        address,
        HEADER_SIZE,
        addrsize=16,
    )

    payload_length, stored_crc = struct.unpack(
        ">HI",
        header,
    )

    print("Record address: 0x%04x" % address)
    print("Payload bytes:", payload_length)

    if not 0 < payload_length <= MAX_PAYLOAD_SIZE:
        raise ValueError("Invalid stored payload length")

    payload = i2c.readfrom_mem(
        FRAM_ADDRESS,
        address + HEADER_SIZE,
        payload_length,
        addrsize=16,
    )

    calculated_crc = binascii.crc32(payload) & 0xFFFFFFFF

    print("Stored CRC32:     %08x" % stored_crc)
    print("Calculated CRC32: %08x" % calculated_crc)
    print("CRC match:", stored_crc == calculated_crc)

    if stored_crc != calculated_crc:
        raise ValueError("FRAM record checksum mismatch")

    return json.loads(payload.decode("utf-8"))


def main():
    if FRAM_ADDRESS not in i2c.scan():
        raise RuntimeError("FRAM not detected")

    observation = read_record(RECORD_ADDRESS)

    print("Observation:", json.dumps(observation))
    print("Record checksum and JSON validation: PASS")


main()