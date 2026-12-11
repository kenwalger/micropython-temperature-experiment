"""Read-only recovery and full-image fingerprint, with no append code invoked."""
from firmware.journal.recovery import scan
def fingerprint(storage):
    import hashlib, binascii
    h=hashlib.sha256()
    for address in range(0,32768,128):
        h.update(storage.read(address,128))
    return binascii.hexlify(h.digest()).decode()

def recovery_report(storage):
    import binascii
    before=fingerprint(storage)
    state=scan(storage)
    after=fingerprint(storage)
    if before!=after:
        raise ValueError('image changed during scan')
    counts={k:0 for k in ('EMPTY','PENDING','COMMITTED_VALID','COMMITTED_INVALID','UNKNOWN','UNREADABLE')}
    for slot in state['slots']:
        counts[slot['state']]+=1
    records=[dict(slot=s['index'],sequence=s['record']['sequence'],type=s['record']['type'],payload=s['record']['payload']) for s in state['slots'] if s['state']=='COMMITTED_VALID']
    return dict(journal_id=binascii.hexlify(state['journal_id']).decode(),sha256_before=before,sha256_after=after,counts=counts,errors=state['errors'],frontier=state['frontier'],next_sequence=state['next_sequence'],next_slot=state['next_slot'],records=records)

def device_main():
    import machine, json
    print('REC_BEGIN')
    try:
        bus=machine.I2C(0,sda=machine.Pin(21),scl=machine.Pin(22),freq=100000)
        report=recovery_report(Storage(Fram(bus)))
        print('REC_RESULT '+json.dumps(report))
    except Exception as exc:
        print('REC_STOP '+str(exc))
        raise
    print('REC_END')
