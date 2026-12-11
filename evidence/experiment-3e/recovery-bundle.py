"""Address validation only; no storage access."""
FRAM_SIZE=32768
DESCRIPTOR_ADDRESS=0x500
DESCRIPTOR_SIZE=256
SLOT_START=0x600
SLOT_SIZE=64
SLOT_COUNT=488
EMPTY=0xff
PENDING=0x7f
COMMITTED=0x3f

def slot_address(index):
    if type(index) is not int or not 0<=index<SLOT_COUNT: raise ValueError('slot index')
    return SLOT_START+index*SLOT_SIZE

def validate_write(address,length):
    if type(address) is not int or type(length) is not int or length<=0 or address<DESCRIPTOR_ADDRESS or address+length>FRAM_SIZE: raise ValueError('write bounds')

import struct
import binascii
KEYS = ('temperature_c', 'sensor_rom', 'read_at_utc', 'timestamp_basis', 'rtc_osf')
BASIS = "rtc_after_conversion"
def calendar(s):
    if type(s) is not str or len(s)!=20 or any(s[i]!=c for i,c in ((4,'-'),(7,'-'),(10,'T'),(13,':'),(16,':'),(19,'Z'))):
        raise ValueError('timestamp syntax')
    parts = (s[:4],s[5:7],s[8:10],s[11:13],s[14:16],s[17:19])
    if any(not p.isdigit() or any(c not in '0123456789' for c in p) for p in parts):
        raise ValueError('timestamp digits')
    y,m,d,h,n,sec = map(int,parts)
    if not 2000<=y<=2199 or not 1<=m<=12:
        raise ValueError('calendar bounds')
    leap = y%4==0 and (y%100!=0 or y%400==0)
    if not 1<=d<=(31,28+leap,31,30,31,30,31,31,30,31,30,31)[m-1] or not 0<=h<24 or not 0<=n<60 or not 0<=sec<60:
        raise ValueError('calendar bounds')
    return y,m,d,h,n,sec

def validate(o):
    if type(o) is not dict or set(o)!=set(KEYS):
        raise ValueError('schema')
    t,r,u,b,osf = (o[k] for k in KEYS)
    if type(t) not in (int,float) or not -55<=t<=125 or t==85:
        raise ValueError('temperature')
    if type(r) is not str or len(r)!=16 or any(c not in '0123456789abcdefABCDEF' for c in r):
        raise ValueError('ROM')
    if b!=BASIS or type(osf) is not bool:
        raise ValueError('basis or OSF')
    calendar(u)
    return dict(zip(KEYS,(t,r.lower(),u,b,osf)))

def encode_observation(o):
    o=validate(o)
    t=o['temperature_c']*16
    if int(t)!=t: raise ValueError('temperature grid')
    return struct.pack('>HBBBBB8sBh', *calendar(o['read_at_utc']), binascii.unhexlify(o['sensor_rom']), int(o['rtc_osf']), int(t))

def decode_observation(p):
    if len(p)!=18: raise ValueError('observation length')
    y,m,d,h,n,s,r,f,t=struct.unpack('>HBBBBB8sBh',p)
    if f not in (0,1): raise ValueError('flags')
    return validate(dict(zip(KEYS,(t/16,binascii.hexlify(r).decode(),'%04d-%02d-%02dT%02d:%02d:%02dZ'%(y,m,d,h,n,s),BASIS,bool(f)))))

def encode_diagnostic(cause):
    if cause is not None and (type(cause) is not int or not 0<=cause<=0xffffffff): raise ValueError('reset cause')
    return struct.pack('>BBI',1,int(cause is not None),cause if cause is not None else 0)

def decode_diagnostic(p):
    if len(p)!=6: raise ValueError('diagnostic length')
    v,f,c=struct.unpack('>BBI',p)
    if v!=1 or f not in (0,1) or (not f and c): raise ValueError('diagnostic schema')
    return c if f else None

import struct
import binascii


def crc32(data):
    return binascii.crc32(data)&0xffffffff

def validate_id(journal_id):
    if type(journal_id) is not bytes or len(journal_id)!=16 or journal_id==bytes(16): raise ValueError('journal ID')

def encode_descriptor(journal_id, marker=COMMITTED):
    validate_id(journal_id)
    if marker not in (PENDING,COMMITTED): raise ValueError('marker')
    prefix=struct.pack('>4sB16sHH',b'JNL3',1,journal_id,64,488)
    pad=bytes(226)
    return prefix+struct.pack('>I',crc32(prefix+pad))+pad+bytes((marker,))

def decode_descriptor(data, expected_marker=COMMITTED):
    if expected_marker not in (PENDING,COMMITTED) or len(data)!=256 or data[255]!=expected_marker: raise ValueError('descriptor size or marker')
    magic,v,jid,size,count=struct.unpack('>4sB16sHH',data[:25])
    if (magic,v,size,count)!=(b'JNL3',1,64,488): raise ValueError('descriptor format')
    validate_id(jid)
    if data[29:255]!=bytes(226) or struct.unpack('>I',data[25:29])[0]!=crc32(data[:25]+data[29:255]): raise ValueError('descriptor integrity')
    return jid

import struct




def decode_payload(kind,payload):
    if kind==1: return decode_observation(payload)
    if kind==2: return decode_diagnostic(payload)
    raise ValueError('record type')

def encode_record(journal_id,sequence,kind,payload,marker=PENDING):
    validate_id(journal_id)
    if type(sequence) is not int or not 1<=sequence<=0xffffffff: raise ValueError('sequence')
    if type(kind) is not int or type(payload) is not bytes or marker not in (PENDING,COMMITTED): raise ValueError('record arguments')
    decode_payload(kind,payload)
    body=struct.pack('>4sBBIH',b'OBS3',1,kind,sequence,len(payload))+payload+bytes(47-len(payload))
    return body+struct.pack('>I',crc32(journal_id+body))+bytes((marker,))

def decode_body(journal_id,data):
    validate_id(journal_id)
    if len(data)!=64: raise ValueError('slot size')
    magic,v,kind,seq,n=struct.unpack('>4sBBIH',data[:12])
    if magic!=b'OBS3' or v!=1 or seq==0 or n>47: raise ValueError('header')
    if struct.unpack('>I',data[59:63])[0]!=crc32(journal_id+data[:59]): raise ValueError('CRC')
    if data[12+n:59]!=bytes(47-n): raise ValueError('padding')
    return {'sequence':seq,'type':kind,'payload':decode_payload(kind,data[12:12+n])}

def classify(journal_id,data):
    """None denotes a failed read supplied by caller, not a storage operation."""
    validate_id(journal_id)
    if data is None or len(data)!=64: return {'state':'UNREADABLE'}
    if data==b'\xff'*64: return {'state':'EMPTY'}
    marker=data[63]
    if marker not in (PENDING,COMMITTED): return {'state':'UNKNOWN'}
    try:
        decoded=decode_body(journal_id,data)
    except ValueError as exc:
        return {'state':'PENDING' if marker==PENDING else 'COMMITTED_INVALID','body_valid':False,'reason':str(exc)}
    return {'state':'PENDING' if marker==PENDING else 'COMMITTED_VALID','body_valid':True,'record':decoded}

"""Bounded storage adapter; backend must implement read and write."""


class Storage:
    def __init__(self, backend):
        self.backend = backend

    def read(self, address, length):
        if type(address) is not int or type(length) is not int or address < 0 or length <= 0 or address + length > FRAM_SIZE:
            raise ValueError('read bounds')
        data = self.backend.read(address, length)
        if not isinstance(data, bytes) or len(data) != length:
            raise OSError('short or invalid read')
        return data

    def write(self, address, data):
        if type(data) is not bytes:
            raise ValueError('write data')
        validate_write(address, len(data))
        self.backend.write(address, data)

"""Read-only scan; never repair or infer emptiness from failed reads."""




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

"""MB85RC256V backend. Writes disabled by default."""


class Fram:
    def __init__(self, i2c, address=0x50, writable=False):
        if type(address) is not int or not 0x50 <= address <= 0x57:
            raise ValueError('FRAM address')
        if type(writable) is not bool:
            raise ValueError('writable must be bool')
        self.i2c = i2c
        self.address = address
        self.writable = writable

    def read(self, address, length):
        if type(address) is not int or type(length) is not int or address < 0 or length <= 0 or address + length > FRAM_SIZE:
            raise ValueError('read bounds')
        result = bytearray()
        for offset in range(0, length, 128):
            count = min(128, length-offset)
            data = self.i2c.readfrom_mem(self.address, address+offset, count, addrsize=16)
            if not isinstance(data, bytes) or len(data) != count:
                raise OSError('invalid FRAM read')
            result.extend(data)
        return bytes(result)

    def write(self, address, data):
        if not self.writable:
            raise OSError('FRAM writes disabled')
        if type(data) is not bytes:
            raise ValueError('write data')
        validate_write(address, len(data))
        for offset in range(0, len(data), 32):
            self.i2c.writeto_mem(self.address, address+offset, data[offset:offset+32], addrsize=16)

"""Read-only recovery and full-image fingerprint, with no append code invoked."""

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

if __name__ == "__main__":
    device_main()
