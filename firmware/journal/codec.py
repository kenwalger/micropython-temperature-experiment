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
