"""Read-only scan; never repair or infer emptiness from failed reads."""
from .layout import *
from .descriptor import decode_descriptor
from .record import classify

def scan(storage):
    jid = decode_descriptor(storage.read(DESCRIPTOR_ADDRESS, DESCRIPTOR_SIZE))
    slots, errors, records = [], [], []
    frontier, expected, empty_seen = -1, 1, False
    for i in range(SLOT_COUNT):
        try:
            data = storage.read(slot_address(i), SLOT_SIZE)
        except OSError:
            data = None
        result = classify(jid, data)
        result['index'] = i
        slots.append(result)
        state = result['state']
        if state == 'EMPTY':
            empty_seen = True
            continue
        frontier = i
        if empty_seen:
            errors.append((i, 'occupied after empty slot'))
        if state == 'COMMITTED_VALID':
            record = result['record']
            records.append(record)
            seq = record['sequence']
            if seq != expected:
                errors.append((i, 'committed sequence discontinuity'))
            expected = seq + 1
        elif state != 'PENDING':
            errors.append((i, state))
    if expected > 0xffffffff:
        errors.append((-1, 'sequence exhausted'))
    return {'journal_id': jid, 'slots': slots, 'records': records,
            'errors': errors, 'frontier': frontier,
            'next_sequence': None if errors else expected,
            'next_slot': None if errors or frontier + 1 == SLOT_COUNT else frontier + 1}
