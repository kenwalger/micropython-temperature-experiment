"""Appended to journal source bundle; never imports machine or accesses I2C."""
import sys
import gc

def require(condition, label):
    if not condition:
        raise RuntimeError('FAIL: '+label)
    print('PASS:', label)

class RAMBackend:
    def __init__(self, image):
        self.data = bytearray(image)
    def read(self, address, length):
        return bytes(self.data[address:address+length])
    def write(self, address, data):
        self.data[address:address+len(data)] = data

def compatibility_probe():
    print('COMPAT_BEGIN', sys.implementation)
    gc.collect()
    if hasattr(gc,'mem_free'):
        print('heap_free_before',gc.mem_free())
    jid = bytes(range(1,17))
    fixture = dict(temperature_c=18.875,sensor_rom='287eeed100000063',read_at_utc='2026-12-04T20:39:53Z',timestamp_basis='rtc_after_conversion',rtc_osf=False)
    payload = encode_observation(fixture)
    require(binascii.hexlify(payload)==b'07ea0c04142735287eeed10000006300012e','historical payload')
    require(decode_observation(payload)==fixture,'observation round trip')
    require(crc32(b'123456789')==0xcbf43926,'CRC known answer')
    record=encode_record(jid,1,1,payload,COMMITTED)
    require(len(record)==64 and binascii.hexlify(record[59:])==b'a1fd02013f','reference frame')
    require(classify(jid,record)['state']=='COMMITTED_VALID','record classification')
    require(decode_descriptor(encode_descriptor(jid))==jid,'descriptor round trip')
    require(decode_diagnostic(encode_diagnostic(5))==5,'diagnostic round trip')
    protected=bytes(range(256))*5
    raw=RAMBackend(protected+b'\xff'*31488)
    storage=Storage(raw)
    j=Journal(storage)
    j.initialize(jid)
    state=j.recover()
    require(not state['errors'] and len(state['slots'])==488 and all(s['state']=='EMPTY' for s in state['slots']),'488 empty slots')
    require(j.append(1,payload)==(jid,1),'first append')
    # Model a pending slot with a fully written body, not a physical interruption.
    storage.write(slot_address(1),encode_record(jid,2,1,payload,PENDING))
    raw=RAMBackend(bytes(raw.data))
    storage=Storage(raw)
    j=Journal(storage)
    state=j.recover()
    require(not state['errors'] and state['next_sequence']==2 and state['next_slot']==2 and state['slots'][1]['state']=='PENDING','restart with pending slot')
    pending=storage.read(slot_address(1),64)
    require(j.append(1,payload)==(jid,2),'append after pending')
    state=j.recover()
    require(not state['errors'] and state['next_sequence']==3 and len(state['records'])==2,'recovered committed sequence')
    require(storage.read(slot_address(1),64)==pending,'pending preserved')
    require(storage.read(0,1280)==protected,'protected RAM bytes unchanged')
    gc.collect()
    if hasattr(gc,'mem_free'):
        print('heap_free_at_end',gc.mem_free())
    print('COMPAT_PASS')

compatibility_probe()
