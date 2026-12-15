import machine
import onewire
import ds18x20
import time
import binascii

wire = onewire.OneWire(machine.Pin(4))
sensor = ds18x20.DS18X20(wire)

print("SCRATCHPAD_DIAG_BEGIN")

roms = sensor.scan()

for rom in roms:
    print("ROM", binascii.hexlify(rom).decode())

    for attempt in range(1, 4):
        print("ATTEMPT", attempt)

        try:
            sensor.convert_temp()
            time.sleep_ms(750)

            wire.reset()
            wire.select_rom(rom)
            wire.writebyte(0xBE)

            scratch = bytearray(9)
            wire.readinto(scratch)

            print("SCRATCHPAD",
                  binascii.hexlify(scratch).decode())

            calculated_crc = wire.crc8(scratch[:8])

            print("STORED_CRC", hex(scratch[8]))
            print("CALCULATED_CRC", hex(calculated_crc))
            print("CRC_VALID", calculated_crc == scratch[8])

            raw = scratch[0] | (scratch[1] << 8)

            if raw & 0x8000:
                raw -= 65536

            print("DECODED_TEMPERATURE", raw / 16)
            print("CONFIG_REGISTER", hex(scratch[4]))

        except Exception as exc:
            print("ERROR", type(exc).__name__, str(exc))

        time.sleep_ms(250)

print("SCRATCHPAD_DIAG_END")