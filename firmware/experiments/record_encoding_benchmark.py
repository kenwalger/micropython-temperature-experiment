"""In-memory observation codec comparison; no device storage or I/O.
Binary formats use calendar fields, raw ROM, signed temperature in 1/16 C,
and flags (bit 0 OSF; timestamp basis implicit in codec version).
Variable binary uses zigzag unsigned LEB128 for temperature only.
Binary candidates reject off-grid temperatures rather than round them.
"""
import json
import struct
import binascii
import gc
import time

KEYS = ('temperature_c','sensor_rom','read_at_utc','timestamp_basis','rtc_osf')
SHORT = ('t','r','u','b','o')
BASIS = 'rtc_after_conversion'
CODECS = ('json','compact_json','fixed_binary','variable_binary')
FIXTURES = (
    (18.875,'287eeed100000063','2026-12-04T20:39:53Z',False),
    (-55,'0000000000000000','2000-02-29T00:00:00Z',True),
    (125,'ffffffffffffffff','2199-12-31T23:59:59Z',False),
    (-0.0625,'287eeed100000063','2100-03-01T00:00:00Z',True),
    (0,'287eeed100000063','2026-01-01T00:00:00Z',False),
    (84.9375,'287eeed100000063','2026-01-01T00:00:00Z',False),
)

def observation(f):
    return dict(zip(KEYS,(f[0],f[1],f[2],BASIS,f[3])))

def calendar(s):
    if type(s) is not str or len(s)!=20 or any(s[i]!=c for i,c in ((4,'-'),(7,'-'),(10,'T'),(13,':'),(16,':'),(19,'Z'))):
        raise ValueError('timestamp syntax')
    parts = (s[:4],s[5:7],s[8:10],s[11:13],s[14:16],s[17:19])
    if any(not p.isdigit() or any(c not in '0123456789' for c in p) for p in parts):
        raise ValueError('timestamp digits')
    y,m,d,h,n,sec = map(int,parts)
    if not 1<=y<=9999 or not 1<=m<=12:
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

def encode(codec,o):
    o=validate(o)
    if codec=='json':
        return json.dumps(o).encode('utf-8')
    if codec=='compact_json':
        return json.dumps(dict(zip(SHORT,(o[KEYS[0]],o[KEYS[1]],o[KEYS[2]],0,o[KEYS[4]])))).encode('utf-8')
    if codec not in CODECS: raise ValueError('codec')
    t=o['temperature_c']*16
    if int(t)!=t: raise ValueError('not DS18B20 grid')
    t=int(t)
    base=struct.pack('>HBBBBB8sB',*calendar(o['read_at_utc']),binascii.unhexlify(o['sensor_rom']),int(o['rtc_osf']))
    if codec=='fixed_binary': return base+struct.pack('>h',t)
    z=2*t if t>=0 else -2*t-1
    return base+(bytes((z,)) if z<128 else bytes(((z&127)|128,z>>7)))

def decode(codec,p):
    if codec in ('json','compact_json'):
        o=json.loads(p.decode('utf-8'))
        if codec=='compact_json':
            if type(o) is not dict or set(o)!=set(SHORT) or type(o['b']) is not int or o['b']!=0: raise ValueError('compact schema')
            o=dict(zip(KEYS,(o['t'],o['r'],o['u'],BASIS,o['o'])))
        return validate(o)
    if codec not in CODECS or len(p) not in ((18,) if codec=='fixed_binary' else (17,18)):
        raise ValueError('binary length or codec')
    y,m,d,h,n,s,r,flag=struct.unpack('>HBBBBB8sB',p[:16])
    if flag not in (0,1): raise ValueError('flags')
    if codec=='fixed_binary': t=struct.unpack('>h',p[16:])[0]
    else:
        a=p[16]
        if len(p)==17:
            if a>=128: raise ValueError('truncated varint')
            z=a
        else:
            b=p[17]
            if a<128 or not 1<=b<128: raise ValueError('noncanonical varint')
            z=(a&127)|(b<<7)
        t=z//2 if z%2==0 else -(z//2)-1
    return validate(observation((t/16,binascii.hexlify(r).decode(),'%04d-%02d-%02dT%02d:%02d:%02dZ'%(y,m,d,h,n,s),bool(flag))))

def ticks():
    return time.ticks_us() if hasattr(time,'ticks_us') else time.perf_counter_ns()//1000

def elapsed(start):
    end=ticks()
    return time.ticks_diff(end,start) if hasattr(time,'ticks_diff') else end-start

def measure(fn,arg,iterations=100,batches=10):
    times=[]
    fn(arg)
    for _ in range(batches):
        gc.collect()
        start=ticks()
        for _ in range(iterations): fn(arg)
        times.append(elapsed(start))
    gc.collect()
    before=gc.mem_free() if hasattr(gc,'mem_free') else None
    result=fn(arg)
    gc.collect()
    after=gc.mem_free() if before is not None else None
    return {'batch_us':times,'iterations':iterations,'retained_heap_delta_bytes':None if before is None else before-after}

def main():
    import sys
    print('BENCH_BEGIN '+json.dumps({'implementation':str(sys.implementation),'fixtures':len(FIXTURES),'method':'10 batches of 100 operations; GC before each; retained result heap, not peak'}))
    for codec in CODECS:
        for i,f in enumerate(FIXTURES):
            o=observation(f); p=encode(codec,o)
            if decode(codec,p)!=o: raise ValueError('round trip')
            print('BENCH_DATA '+json.dumps({'codec':codec,'fixture':i,'payload_bytes':len(p),'payload_hex':binascii.hexlify(p).decode(),'encode':measure(lambda x:encode(codec,x),o),'decode':measure(lambda x:decode(codec,x),p)}))
    print('BENCH_END 24')

if __name__=='__main__': main()
