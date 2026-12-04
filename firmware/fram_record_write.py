from machine import I2C, Pin
import onewire
import ds18x20
import time
import json
import binascii
import struct

FRAM_ADDRESS = 0x50
RTC_ADDRESS = 0x68
SENSOR_PIN = 4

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


def unbcd(value: int) -> int:
    """Convert binary-coded decimal to an integer."""
    return ((value >> 4) * 10) + (value & 0x0F)


def rtc_timestamp() -> str:
    """Read the DS3231 calendar registers as a UTC string."""
    raw = i2c.readfrom_mem(RTC_ADDRESS, 0x00, 7)

    if raw[2] & 0x40:
        raise RuntimeError("Expected RTC in 24-hour mode")

    year = 2000 + unbcd(raw[6])

    if raw[5] & 0x80:
        year += 100

    values = (
        year,
        unbcd(raw[5] & 0x1F),
        unbcd(raw[4] & 0x3F),
        unbcd(raw[2] & 0x3F),
        unbcd(raw[1] & 0x7F),
        unbcd(raw[0] & 0x7F),
    )

    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % values


def capture_observation() -> dict:
    """Capture a temperature reading and its RTC context."""
    sensor = ds18x20.DS18X20(
        onewire.OneWire(Pin(SENSOR_PIN))
    )

    roms = sensor.scan()

    if len(roms) != 1:
        raise RuntimeError("Expected exactly one DS18B20")

    status_before = i2c.readfrom_mem(
        RTC_ADDRESS, 0x0F, 1
    )[0]

    sensor.convert_temp()
    time.sleep_ms(750)

    temperature = sensor.read_temp(roms[0])

    if (
        temperature is None
        or not -55 <= temperature <= 125
        or temperature == 85.0
    ):
        raise RuntimeError("Unexpected temperature")

    timestamp = rtc_timestamp()

    status_after = i2c.readfrom_mem(
        RTC_ADDRESS, 0x0F, 1
    )[0]

    return {
        "read_at_utc": timestamp,
        "timestamp_basis": "rtc_after_conversion",
        "rtc_osf": bool(
            (status_before | status_after) & 0x80
        ),
        "sensor_rom": binascii.hexlify(roms[0]).decode(),
        "temperature_c": temperature,
    }


def write_record(observation: dict) -> None:
    """Serialize and store one observation in FRAM."""
    payload = json.dumps(observation).encode("utf-8")

    if not 0 < len(payload) <= MAX_PAYLOAD_SIZE:
        raise ValueError("Invalid payload length")

    checksum = binascii.crc32(payload) & 0xFFFFFFFF

    header = struct.pack(
        ">HI",
        len(payload),
        checksum,
    )

    record = header + payload

    i2c.writeto_mem(
        FRAM_ADDRESS,
        RECORD_ADDRESS,
        record,
        addrsize=16,
    )

    print("FRAM record write completed")
    print("Record address: 0x%04x" % RECORD_ADDRESS)
    print("Header bytes:", len(header))
    print("Payload bytes:", len(payload))
    print("Total bytes:", len(record))
    print("CRC32: %08x" % checksum)
    print("Observation:", payload.decode("utf-8"))


def main():
    devices = i2c.scan()

    if FRAM_ADDRESS not in devices:
        raise RuntimeError("FRAM not detected")

    if RTC_ADDRESS not in devices:
        raise RuntimeError("RTC not detected")

    observation = capture_observation()
    write_record(observation)


main()