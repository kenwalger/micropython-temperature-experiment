"""Bounded synthetic workload; type 2/null means no reset cause asserted."""
def workload_checked(readonly, writable_factory, baseline, jid, limit, emit):
    if type(limit) is not int or not 1 <= limit <= 12:
        raise ValueError('limit must be 1..12')
    def image():
        return b''.join(readonly.read(a,128) for a in range(0,32768,128))
    if len(baseline)!=32768 or image()!=baseline:
        raise ValueError('baseline mismatch')
    state=scan(readonly)
    if (state['errors'] or state['journal_id']!=jid or state['next_slot']!=3
        or state['next_sequence']!=4 or len(state['records'])!=3
        or baseline[1728:]!=b'\xff'*31040):
        raise ValueError('unexpected initial state')
    payload=encode_diagnostic(None)
    journal=Journal(writable_factory())
    expected=baseline
    for seq in range(4,4+limit):
        if image()!=expected:
            raise ValueError('pre-append mismatch')
        emit('WORK_ATTEMPT',{'sequence':seq,'slot':seq-1})
        if journal.append(2,payload)!=(jid,seq):
            raise ValueError('identity mismatch')
        address=slot_address(seq-1)
        expected=expected[:address]+encode_record(jid,seq,2,payload,COMMITTED)+expected[address+64:]
        if image()!=expected:
            raise ValueError('post-append mismatch')
        emit('WORK_COMMIT',{'sequence':seq,'slot':seq-1})
    emit('WORK_END',{'count':limit})

def device_main():
    import machine,json
    bus=machine.I2C(0,sda=machine.Pin(21),scl=machine.Pin(22),freq=100000)
    def emit(tag,value):
        print(tag+' '+json.dumps(value))
    try:
        workload_checked(Storage(Fram(bus)),lambda:Storage(Fram(bus,writable=True)),BASELINE_PREFIX+b'\xff'*31040,JOURNAL_ID,LIMIT,emit)
    except Exception as exc:
        print('WORK_STOP '+str(exc))
        raise
