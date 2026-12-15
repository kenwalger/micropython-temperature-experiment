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


def device_main():
    import machine, onewire, ds18x20, time, json
    sensor = ds18x20.DS18X20(onewire.OneWire(machine.Pin(4)))
    bus = machine.I2C(0,sda=machine.Pin(21),scl=machine.Pin(22),freq=100000)
    print('ACQ_BEGIN')
    print('ACQ_RESULT '+json.dumps(acquire(sensor,lambda:rtc_read(bus),time.sleep_ms)))
    print('ACQ_END')

if __name__ == "__main__": device_main()
