"""Address validation only; no storage access."""
FRAM_SIZE=32768
DESCRIPTOR_ADDRESS=0x500
DESCRIPTOR_SIZE=256
SLOT_START=0x600
SLOT_SIZE=64
SLOT_COUNT=488
EMPTY=0xff
PENDING=0x7f
COMMITTED=0x3f

def slot_address(index):
    if type(index) is not int or not 0<=index<SLOT_COUNT: raise ValueError('slot index')
    return SLOT_START+index*SLOT_SIZE

def validate_write(address,length):
    if type(address) is not int or type(length) is not int or length<=0 or address<DESCRIPTOR_ADDRESS or address+length>FRAM_SIZE: raise ValueError('write bounds')

"""Bounded storage adapter; backend must implement read and write."""


class Storage:
    def __init__(self, backend):
        self.backend = backend

    def read(self, address, length):
        if type(address) is not int or type(length) is not int or address < 0 or length <= 0 or address + length > FRAM_SIZE:
            raise ValueError('read bounds')
        data = self.backend.read(address, length)
        if not isinstance(data, bytes) or len(data) != length:
            raise OSError('short or invalid read')
        return data

    def write(self, address, data):
        if type(data) is not bytes:
            raise ValueError('write data')
        validate_write(address, len(data))
        self.backend.write(address, data)

"""MB85RC256V backend. Writes disabled by default."""


class Fram:
    def __init__(self, i2c, address=0x50, writable=False):
        if type(address) is not int or not 0x50 <= address <= 0x57:
            raise ValueError('FRAM address')
        if type(writable) is not bool:
            raise ValueError('writable must be bool')
        self.i2c = i2c
        self.address = address
        self.writable = writable

    def read(self, address, length):
        if type(address) is not int or type(length) is not int or address < 0 or length <= 0 or address + length > FRAM_SIZE:
            raise ValueError('read bounds')
        result = bytearray()
        for offset in range(0, length, 128):
            count = min(128, length-offset)
            data = self.i2c.readfrom_mem(self.address, address+offset, count, addrsize=16)
            if not isinstance(data, bytes) or len(data) != count:
                raise OSError('invalid FRAM read')
            result.extend(data)
        return bytes(result)

    def write(self, address, data):
        if not self.writable:
            raise OSError('FRAM writes disabled')
        if type(data) is not bytes:
            raise ValueError('write data')
        validate_write(address, len(data))
        for offset in range(0, len(data), 32):
            self.i2c.writeto_mem(self.address, address+offset, data[offset:offset+32], addrsize=16)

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
