"""One guarded append; never initialize, repair, or retry a write."""
def continuation_checked(readonly, writable_factory, baseline, jid, acquire_one, emit):
    def image():
        return b''.join(readonly.read(a,128) for a in range(0,32768,128))
    if len(baseline)!=32768 or image()!=baseline or baseline[1856:]!=b'\xff'*30912:
        raise ValueError('baseline mismatch')
    def check_state(count):
        state=scan(readonly)
        if (state['errors'] or state['journal_id']!=jid or state['frontier']!=count-1
            or state['next_slot']!=count or state['next_sequence']!=count+1
            or len(state['records'])!=count
            or any(s['state']!=('COMMITTED_VALID' if i<count else 'EMPTY') for i,s in enumerate(state['slots']))):
            raise ValueError('recovery mismatch')
    check_state(5)
    result=acquire_one()
    emit('CONT_ACQ',result)
    if result['status']!='ACCEPTED':
        raise ValueError('acquisition rejected')
    obs=result['observation']
    if obs['rtc_osf'] is not False or obs['sensor_rom']!='287eeed100000063':
        raise ValueError('acquisition policy mismatch')
    payload=encode_observation(obs)
    expected=baseline[:1856]+encode_record(jid,6,1,payload,COMMITTED)+baseline[1920:]
    if image()!=baseline:
        raise ValueError('pre-append mismatch')
    emit('CONT_ATTEMPT',{'sequence':6,'slot':5})
    if Journal(writable_factory()).append(1,payload)!=(jid,6):
        raise ValueError('append identity mismatch')
    if image()!=expected:
        raise ValueError('post-append mismatch')
    check_state(6)
    if image()!=expected:
        raise ValueError('final image mismatch')
    emit('CONT_PASS',{'sequence':6,'slot':5,'committed':6,'empty':482,'next_sequence':7,'next_slot':6,'observation':obs})

def device_main():
    import machine, onewire, ds18x20, time, json
    bus=machine.I2C(0,sda=machine.Pin(21),scl=machine.Pin(22),freq=100000)
    sensor=ds18x20.DS18X20(onewire.OneWire(machine.Pin(4)))
    def emit(tag,value):
        print(tag+' '+json.dumps(value))
    print('CONT_BEGIN')
    try:
        continuation_checked(Storage(Fram(bus)),lambda:Storage(Fram(bus,writable=True)),BASELINE_PREFIX+b'\xff'*30912,JOURNAL_ID,lambda:acquire(sensor,lambda:rtc_read(bus),time.sleep_ms),emit)
    except Exception as exc:
        print('CONT_STOP '+str(exc))
        raise
    print('CONT_END')
