import argparse, ast, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXPECTED='d8898ad916ef16f83f74943ef342aaea5a7f8074bfa149d731be3026eed0325e'
RECOVERED='18b7f7fe818c1aebfe573c657925fc151e2708a8f450501cde9509bf31e6cde8'
JID=bytes.fromhex('8c2ec099120c4d7c881d83b56ad0b7e3')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('baseline',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--authorize',required=True,choices=['APPEND-ONE-OBSERVATION'])
    a=p.parse_args()
    b=a.baseline.read_bytes()
    if len(b)!=32768 or hashlib.sha256(b).hexdigest()!=EXPECTED or b[1728:]!=b'\xff'*31040:
        raise ValueError('baseline invalid')
    from sys import path
    path.insert(0,str(ROOT))
    from firmware.journal.record import encode_record
    from firmware.journal.codec import encode_diagnostic
    from firmware.journal.layout import COMMITTED
    b=b[:1728]+b''.join(encode_record(JID,s,2,encode_diagnostic(None),COMMITTED) for s in (4,5))+b[1856:]
    if hashlib.sha256(b).hexdigest()!=RECOVERED:
        raise ValueError('reconstructed baseline hash mismatch')
    chunks=[]
    for name in ('layout','codec','descriptor','record','storage','recovery','journal','fram'):
        source=(ROOT/'firmware/journal'/(name+'.py')).read_text(encoding='utf8')
        lines=source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if isinstance(node,ast.ImportFrom) and node.level:
                for i in range(node.lineno-1,node.end_lineno): lines[i]='\n'
        chunks.append(''.join(lines))
    chunks.extend([(ROOT/'firmware/experiments/acquisition.py').read_text(), 'BASELINE_PREFIX = '+repr(b[:1856]),'JOURNAL_ID = '+repr(JID),(ROOT/'tools/fram_continuation_probe.py').read_text(), 'if __name__ == "__main__":\n    device_main()\n'])
    source='\n'.join(chunks)
    compile(source,'bundle','exec')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf8') as f: f.write(source)
    print('CONTINUATION BUNDLE CREATED',a.output)
if __name__=='__main__': main()
