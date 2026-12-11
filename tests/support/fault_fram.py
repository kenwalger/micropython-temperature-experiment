"""One-shot deterministic faults, applied only to simulated storage."""
from .simulated_fram import SimulatedFRAM

class FaultFRAM(SimulatedFRAM):
    def arm(self, operation, address, length, occurrence=1, prefix=0, mode='raise'):
        self.fault = [operation, address, length, occurrence, prefix, mode]
        self.fired = False

    def match(self, operation, address, length):
        f = getattr(self, 'fault', None)
        if f and f[:3] == [operation, address, length]:
            f[3] -= 1
            if f[3] == 0:
                self.fault = None
                self.fired = True
                return f
        return None

    def write(self, address, data):
        f = self.match('write', address, len(data))
        if f:
            if f[4]:
                super().write(address, data[:f[4]])
            raise OSError('injected write interruption')
        super().write(address, data)

    def read(self, address, length):
        f = self.match('read', address, length)
        if f:
            if f[5] == 'short':
                return super().read(address, length-1)
            raise OSError('injected read interruption')
        return super().read(address, length)
