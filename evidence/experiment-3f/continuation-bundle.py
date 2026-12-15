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

"""Single-writer journal. No automatic initialization, retry or repair."""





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

EXPECTED_ROM = bytes.fromhex('287eeed100000063') if hasattr(bytes,'fromhex') else __import__('binascii').unhexlify('287eeed100000063')

def acquire(sensor, clock, sleep_ms, attempts=3):
    failures = []
    for attempt in range(1, attempts+1):
        stage = 'discover'
        try:
            if EXPECTED_ROM not in sensor.scan():
                raise ValueError('expected sensor absent')
            stage = 'conversion'
            sensor.convert_temp()
            sleep_ms(750)
            stage = 'temperature'
            try:
                t = sensor.read_temp(EXPECTED_ROM)
            except Exception as exc:
                # MicroPython ds18x20 raises a plain Exception for CRC errors.
                # Translate only the observed driver failure, not programming errors.
                if type(exc) is Exception and str(exc) == 'CRC error':
                    raise ValueError('CRC error')
                raise
            if type(t) not in (int,float) or not -55 <= t <= 125:
                raise ValueError('temperature range or type')
            if t == 85:
                raise ValueError('ambiguous 85 C')
            if int(t*16) != t*16:
                raise ValueError('temperature grid')
            stage = 'clock'
            stamp, osf = clock()
            calendar(stamp)
            if osf is not False:
                raise ValueError('RTC OSF set or unavailable')
            observation = dict(temperature_c=t, sensor_rom='287eeed100000063', read_at_utc=stamp, timestamp_basis='rtc_after_conversion', rtc_osf=False)
            stage = 'codec'
            encode_observation(observation)
            return dict(status='ACCEPTED', observation=observation, failures=failures, attempts=attempt)
        except (OSError, ValueError) as exc:
            failures.append(dict(attempt=attempt, stage=stage, reason=str(exc)))
        if attempt < attempts:
            sleep_ms(250)
    return dict(status='REJECTED', observation=None, failures=failures, attempts=attempts)

def bcd(value):
    if value >> 4 > 9 or value & 15 > 9:
        raise ValueError('invalid BCD')
    return (value >> 4)*10 + (value & 15)

def rtc_read(bus):
    before = bus.readfrom_mem(0x68, 0x0f, 1)
    r = bus.readfrom_mem(0x68, 0, 7)
    after = bus.readfrom_mem(0x68, 0x0f, 1)
    if len(before)!=1 or len(after)!=1 or len(r)!=7:
        raise OSError('short RTC read')
    if r[0]&0x80 or r[1]&0x80 or r[2]&0x80 or r[4]&0xc0 or r[5]&0x60:
        raise ValueError('reserved RTC bits')
    if r[2]&0x40:
        h=bcd(r[2]&0x1f)
        if not 1<=h<=12: raise ValueError('12 hour range')
        h=h%12 + (12 if r[2]&0x20 else 0)
    else:
        h=bcd(r[2]&0x3f)
    stamp='%04d-%02d-%02dT%02d:%02d:%02dZ'%(2000+100*bool(r[5]&0x80)+bcd(r[6]),bcd(r[5]&0x1f),bcd(r[4]),h,bcd(r[1]),bcd(r[0]))
    calendar(stamp)
    return stamp, bool((before[0]|after[0])&0x80)

BASELINE_PREFIX = b'MicroPython FRAM test\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\x00\x9f\\\xc9\x0e*{"temperature_c": 18.875, "sensor_rom": "287eeed100000063", "read_at_utc": "2026-12-04T20:39:53Z", "timestamp_basis": "rtc_after_conversion", "rtc_osf": false}\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\x00\x9f\\\xc9\x0e*z"temperature_c": 18.875, "sensor_rom": "287eeed100000063", "read_at_utc": "2026-12-04T20:39:53Z", "timestamp_basis": "rtc_after_conversion", "rtc_osf": false}\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xffJNL3\x01\x8c.\xc0\x99\x12\x0cM|\x88\x1d\x83\xb5j\xd0\xb7\xe3\x00@\x01\xe8\x91\xb3D\xb7\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00?OBS3\x01\x01\x00\x00\x00\x01\x00\x12\x07\xea\x0c\x0b\x11\r\x03(~\xee\xd1\x00\x00\x00c\x00\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00h\xed\x9f\xce?OBS3\x01\x01\x00\x00\x00\x02\x00\x12\x07\xea\x0c\x0b\x11\r\x0f(~\xee\xd1\x00\x00\x00c\x00\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x04\x0ba\x96?OBS3\x01\x01\x00\x00\x00\x03\x00\x12\x07\xea\x0c\x0b\x11\r\x1b(~\xee\xd1\x00\x00\x00c\x00\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xccw\x0ey?OBS3\x01\x02\x00\x00\x00\x04\x00\x06\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00,\x88\x1b\xd8?OBS3\x01\x02\x00\x00\x00\x05\x00\x06\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xa8\xb9\x02)?'
JOURNAL_ID = b'\x8c.\xc0\x99\x12\x0cM|\x88\x1d\x83\xb5j\xd0\xb7\xe3'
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

if __name__ == "__main__":
    device_main()
