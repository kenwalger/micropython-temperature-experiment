from machine import I2C, Pin
import struct
import binascii

FRAM_ADDRESS = 0x50
SOURCE_ADDRESS = 0x0100
FIXTURE_ADDRESS = 0x0300

HEADER_SIZE = 6
RECORD_SIZE = 512
MAX_PAYLOAD_SIZE = RECORD_SIZE - HEADER_SIZE

i2c = I2C(
    0,
    sda=Pin(21),
    scl=Pin(22),
    freq=100_000,
)


def main():
    """Create a deliberately corrupted copy of a valid record."""
    if FRAM_ADDRESS not in i2c.scan():
        raise RuntimeError("FRAM not detected")

    header = i2c.readfrom_mem(
        FRAM_ADDRESS,
        SOURCE_ADDRESS,
        HEADER_SIZE,
        addrsize=16,
    )

    payload_length, stored_crc = struct.unpack(
        ">HI",
        header,
    )

    if not 0 < payload_length <= MAX_PAYLOAD_SIZE:
        raise ValueError("Invalid source payload length")

    payload = i2c.readfrom_mem(
        FRAM_ADDRESS,
        SOURCE_ADDRESS + HEADER_SIZE,
        payload_length,
        addrsize=16,
    )

    calculated_crc = binascii.crc32(payload) & 0xFFFFFFFF

    if calculated_crc != stored_crc:
        raise ValueError("Source record checksum mismatch")

    print("Source record CRC32: %08x" % stored_crc)
    print("Source record validation: PASS")

    # Copy the valid record into the reserved fixture region.
    i2c.writeto_mem(
        FRAM_ADDRESS,
        FIXTURE_ADDRESS,
        header + payload,
        addrsize=16,
    )

    # Flip one bit in the first byte of the copied payload.
    corrupt_address = FIXTURE_ADDRESS + HEADER_SIZE

    original_byte = i2c.readfrom_mem(
        FRAM_ADDRESS,
        corrupt_address,
        1,
        addrsize=16,
    )[0]

    modified_byte = original_byte ^ 0x01

    i2c.writeto_mem(
        FRAM_ADDRESS,
        corrupt_address,
        bytes([modified_byte]),
        addrsize=16,
    )

    print("Fixture address: 0x%04x" % FIXTURE_ADDRESS)
    print("Modified address: 0x%04x" % corrupt_address)
    print("Original byte: 0x%02x" % original_byte)
    print("Modified byte: 0x%02x" % modified_byte)
    print("Stored checksum unchanged")
    print("Corruption fixture created")


main()