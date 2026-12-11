"""Single-writer journal. No automatic initialization, retry or repair."""
from .layout import *
from .descriptor import encode_descriptor, decode_descriptor
from .record import encode_record, classify
from .recovery import scan

class Journal:
    def __init__(self, storage):
        self.storage = storage

    def _write_verified(self, address, data):
        self.storage.write(address, data)
        if self.storage.read(address, len(data)) != data:
            raise OSError('write verification failed')

    def initialize(self, journal_id):
        # Explicit caller authorization; physical baseline authorization is deferred.
        pending = encode_descriptor(journal_id, PENDING)
        for address in range(DESCRIPTOR_ADDRESS, FRAM_SIZE, 64):
            if self.storage.read(address, 64) != b'\xff' * 64:
                raise ValueError('initial region not empty')
        self._write_verified(DESCRIPTOR_ADDRESS + 255, bytes((PENDING,)))
        for i in range(SLOT_COUNT):
            self._write_verified(slot_address(i), b'\xff' * 64)
        for offset in range(0, 255, 32):
            self._write_verified(DESCRIPTOR_ADDRESS + offset, pending[offset:min(offset+32,255)])
        data = self.storage.read(DESCRIPTOR_ADDRESS, 256)
        if data != pending or decode_descriptor(data, PENDING) != journal_id:
            raise OSError('descriptor validation failed')
        self._write_verified(DESCRIPTOR_ADDRESS + 255, bytes((COMMITTED,)))
        if decode_descriptor(self.storage.read(DESCRIPTOR_ADDRESS, 256)) != journal_id:
            raise OSError('descriptor commit failed')

    def recover(self):
        return scan(self.storage)

    def append(self, kind, payload):
        state = self.recover()
        if state['errors']:
            raise ValueError('unsafe journal: ' + str(state['errors']))
        index = state['next_slot']
        if index is None:
            raise ValueError('FULL')
        jid, seq = state['journal_id'], state['next_sequence']
        pending = encode_record(jid, seq, kind, payload, PENDING)
        address = slot_address(index)
        if self.storage.read(address, 64) != b'\xff' * 64:
            raise ValueError('target not empty')
        self._write_verified(address+63, bytes((PENDING,)))
        for offset in range(0,63,32):
            self._write_verified(address+offset, pending[offset:min(offset+32,63)])
        data = self.storage.read(address,64)
        if data != pending or not classify(jid,data).get('body_valid'):
            raise OSError('pending body validation failed')
        self._write_verified(address+63, bytes((COMMITTED,)))
        data = self.storage.read(address,64)
        if data != pending[:63]+bytes((COMMITTED,)) or classify(jid,data)['state'] != 'COMMITTED_VALID':
            raise OSError('commit validation failed')
        return (jid, seq)
