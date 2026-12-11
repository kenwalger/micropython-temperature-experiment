"""Read-only physical capture, bundled by host tool."""
from machine import I2C, Pin
import binascii

def main():
    bus = I2C(0, sda=Pin(21), scl=Pin(22), freq=100000)
    if 0x50 not in bus.scan():
        raise RuntimeError('FRAM address not responding')
    storage = Storage(Fram(bus))
    print('FRAM_BEGIN 32768 128')
    for address in range(0, FRAM_SIZE, 128):
        data = storage.read(address, 128)
        print('FRAM_DATA %04x %s' % (address, binascii.hexlify(data).decode()))
    print('FRAM_END 32768')

main()
