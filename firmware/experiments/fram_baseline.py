"""Experiment 3A: export FRAM bytes without modifying its contents.

Run independently for each capture. Output is an address-tagged hex stream.
I2C memory reads send an address pointer, not a memory data write.
"""
from machine import I2C, Pin
import binascii
import gc

ADDRESS = 0x50
SIZE = 32768
CHUNK = 128


def main() -> None:
    i2c = I2C(0, sda=Pin(21), scl=Pin(22), freq=100_000)
    if ADDRESS not in i2c.scan():
        raise RuntimeError('FRAM address not responding')
    gc.collect()
    print('FRAM_BEGIN 32768 128')
    for offset in range(0, SIZE, CHUNK):
        data = i2c.readfrom_mem(ADDRESS, offset, CHUNK, addrsize=16)
        if len(data) != CHUNK:
            raise RuntimeError('Short read at %04x' % offset)
        print('FRAM_DATA %04x %s' % (offset, binascii.hexlify(data).decode()))
    print('FRAM_END 32768')


main()
