def append_checked(readonly, writable_factory, baseline, jid, acquire_one, emit):
    def image():
        return b''.join(readonly.read(a,128) for a in range(0,32768,128))
    if image() != baseline or baseline[0x600:] != b'\xff'*31232:
        raise ValueError('initial image mismatch')
    if decode_descriptor(baseline[0x500:0x600]) != jid:
        raise ValueError('journal identity mismatch')
    journal = Journal(writable_factory())
    expected = baseline
    for seq in range(1,4):
        result = acquire_one()
        emit('APP_ACQ', {'sequence':seq,'result':result})
        if result['status'] != 'ACCEPTED':
            raise ValueError('acquisition rejected; stop')
        obs = result['observation']
        if obs['rtc_osf'] is not False or obs['sensor_rom'] != '287eeed100000063':
            raise ValueError('acquisition policy mismatch')
        payload = encode_observation(obs)
        if image() != expected:
            raise ValueError('pre-append image mismatch')
        if journal.append(1,payload) != (jid,seq):
            raise ValueError('append identity mismatch')
        address = slot_address(seq-1)
        expected = expected[:address]+encode_record(jid,seq,1,payload,COMMITTED)+expected[address+64:]
        if image() != expected:
            raise ValueError('post-append image mismatch')
        emit('APP_COMMIT', {'sequence':seq,'slot':seq-1,'observation':obs})
    state = Journal(readonly).recover()
    if state['errors'] or state['journal_id'] != jid or state['next_sequence'] != 4 or state['next_slot'] != 3 or len(state['records']) != 3:
        raise ValueError('final recovery mismatch')
    emit('APP_PASS', {'committed':3,'empty':485,'next_sequence':4,'next_slot':3})


def device_main():
    import machine, onewire, ds18x20, time, json, binascii
    bus = machine.I2C(0,sda=machine.Pin(21),scl=machine.Pin(22),freq=100000)
    sensor = ds18x20.DS18X20(onewire.OneWire(machine.Pin(4)))
    def emit(tag,value):
        print(tag+' '+json.dumps(value))
    print('APP_BEGIN '+binascii.hexlify(JOURNAL_ID).decode())
    try:
        append_checked(Storage(Fram(bus)),lambda:Storage(Fram(bus,writable=True)),BASELINE_PREFIX+b'\xff'*31232,JOURNAL_ID,lambda:acquire(sensor,lambda:rtc_read(bus),time.sleep_ms),emit)
    except Exception as exc:
        print('APP_STOP '+str(exc))
        raise
    print('APP_END')
