"""Bundled initialization gate. No automatic execution when imported."""

def initialize_checked(readonly, writable_factory, baseline, jid):
    # Compare exact bytes, not merely a checksum, before enabling writes.
    before = readonly.read(0, FRAM_SIZE)
    if before != baseline or before[DESCRIPTOR_ADDRESS:] != b'\xff' * (FRAM_SIZE-DESCRIPTOR_ADDRESS):
        raise ValueError('baseline mismatch; no writes authorized')
    expected = baseline[:DESCRIPTOR_ADDRESS] + encode_descriptor(jid) + baseline[SLOT_START:]
    storage = writable_factory()
    Journal(storage).initialize(jid)
    after = readonly.read(0, FRAM_SIZE)
    if after != expected:
        raise ValueError('post-initialization image mismatch; do not retry')
    state = Journal(readonly).recover()
    if state['journal_id'] != jid or state['errors'] or state['next_sequence'] != 1 or state['next_slot'] != 0 or len(state['slots']) != 488 or any(s['state'] != 'EMPTY' for s in state['slots']):
        raise ValueError('recovery mismatch; do not retry')
    return after

def device_main():
    from machine import I2C, Pin
    bus = I2C(0, sda=Pin(21), scl=Pin(22), freq=100000)
    if 0x50 not in bus.scan():
        raise OSError('FRAM absent')
    readonly = Storage(Fram(bus))
    baseline = BASELINE_PREFIX + b'\xff' * (FRAM_SIZE-DESCRIPTOR_ADDRESS)
    print('INIT_BEGIN', binascii.hexlify(JOURNAL_ID).decode())
    after = initialize_checked(readonly, lambda: Storage(Fram(bus, writable=True)), baseline, JOURNAL_ID)
    print('INIT_PASS 488 EMPTY next_sequence=1 next_slot=0')
    print('FRAM_BEGIN 32768 128')
    for address in range(0, FRAM_SIZE, 128):
        print('FRAM_DATA %04x %s' % (address, binascii.hexlify(after[address:address+128]).decode()))
    print('FRAM_END 32768')
