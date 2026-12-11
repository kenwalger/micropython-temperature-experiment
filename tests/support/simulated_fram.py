"""Host-only bytearray storage; snapshots survive journal object replacement."""
class SimulatedFRAM:
    def __init__(self, image=None):
        self.data = bytearray(b'\xff'*32768 if image is None else image)
        if len(self.data)!=32768:
            raise ValueError('image size')
        self.write_count = 0
    def read(self,address,length):
        return bytes(self.data[address:address+length])
    def write(self,address,data):
        self.data[address:address+len(data)] = data
        self.write_count += 1
    def snapshot(self):
        return bytes(self.data)
