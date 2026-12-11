"""Validate benchmark captures and report candidate capacity (no writes)."""
import argparse
import json
import statistics
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'/'experiments'))
from record_encoding_benchmark import CODECS, FIXTURES, decode, observation

def analyze(path):
    raw=Path(path).read_bytes()
    text=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
    lines=text.splitlines()
    if len(lines)!=26 or not lines[0].startswith('BENCH_BEGIN ') or lines[-1]!='BENCH_END 24': raise ValueError('incomplete capture')
    meta=json.loads(lines[0][12:]); print(json.dumps(meta))
    rows={}
    for line in lines[1:-1]:
        if not line.startswith('BENCH_DATA '): raise ValueError('unexpected line')
        r=json.loads(line[11:]); key=(r['codec'],r['fixture'])
        if key in rows or key[0] not in CODECS or type(key[1]) is not int or not 0<=key[1]<len(FIXTURES): raise ValueError('invalid row')
        p=bytes.fromhex(r['payload_hex'])
        if len(p)!=r['payload_bytes'] or decode(key[0],p)!=observation(FIXTURES[key[1]]): raise ValueError('payload mismatch')
        for mode in ('encode','decode'):
            m=r[mode]
            if m['iterations']!=100 or len(m['batch_us'])!=10 or any(type(t) is not int or t<0 for t in m['batch_us']): raise ValueError('invalid timings')
        rows[key]=r
    if len(rows)!=24: raise ValueError('missing rows')
    for c in CODECS:
        group=[rows[c,i] for i in range(len(FIXTURES))]; sizes=[r['payload_bytes'] for r in group]
        total=max(sizes)+17
        slot=next((s for s in (32,64,128,256,512) if s>=total),None)
        print(f'\n{c}: payload sizes={sizes}; max tested record={total} B; candidate slot={slot} B')
        if slot: print(f'  capacity={31232//slot}; padding at max tested size={slot-total}; minutes={31232//slot*5}')
        print(f'  hypothetical packed capacity at max tested size={31232//total} (no resync overhead)')
        for r in group:
            print('  fixture',r['fixture'],end=' ')
            for mode in ('encode','decode'):
                m=r[mode]; v=[t/m['iterations'] for t in m['batch_us']]
                print(f'{mode} us/batch-operation min/median/max={min(v):.2f}/{statistics.median(v):.2f}/{max(v):.2f}; retained heap delta={m["retained_heap_delta_bytes"]}',end='; ')
            print()
    print('\nCAPTURE PASS; capacities are fixture-based estimates, not proven schema maxima.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('capture'); analyze(p.parse_args().capture)
