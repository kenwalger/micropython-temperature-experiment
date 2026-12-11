"""MB85RC256V backend. Writes disabled by default."""
from .layout import FRAM_SIZE, validate_write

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
