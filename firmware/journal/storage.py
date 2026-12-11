"""Bounded storage adapter; backend must implement read and write."""
from .layout import FRAM_SIZE, validate_write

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
