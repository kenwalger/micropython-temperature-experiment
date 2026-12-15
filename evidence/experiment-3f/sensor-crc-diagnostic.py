import machine
import onewire
import ds18x20
import time
import binascii

sensor = ds18x20.DS18X20(
    onewire.OneWire(machine.Pin(4))
)

print("SENSOR_DIAG_BEGIN")

roms = sensor.scan()
print("SENSOR_ROMS", [
    binascii.hexlify(rom).decode()
    for rom in roms
])

if not roms:
    print("NO_SENSORS_FOUND")
else:
    for attempt in range(1, 4):
        print("ATTEMPT", attempt)

        try:
            sensor.convert_temp()
            time.sleep_ms(750)

            for rom in roms:
                print("TEMPERATURE", sensor.read_temp(rom))

        except Exception as exc:
            print("SENSOR_ERROR", type(exc).__name__, str(exc))

        if attempt < 3:
            time.sleep_ms(250)

print("SENSOR_DIAG_END")