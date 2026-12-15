"""Build only; no device access. Do not execute until 3G.1 authorization."""
import argparse,ast,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXPECTED='d8898ad916ef16f83f74943ef342aaea5a7f8074bfa149d731be3026eed0325e'
def main():
    p=argparse.ArgumentParser()
    p.add_argument('baseline',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--limit',type=int,choices=range(1,13),default=12)
    a=p.parse_args()
    b=a.baseline.read_bytes()
    if len(b)!=32768 or hashlib.sha256(b).hexdigest()!=EXPECTED or b[1728:]!=b'\xff'*31040:
        raise ValueError('baseline invalid')
    chunks=[]
    for name in ('layout','codec','descriptor','record','storage','recovery','journal','fram'):
        source=(ROOT/'firmware/journal'/(name+'.py')).read_text(encoding='utf8')
        lines=source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if isinstance(node,ast.ImportFrom) and node.level:
                for i in range(node.lineno-1,node.end_lineno): lines[i]='\n'
        chunks.append(''.join(lines))
    chunks.extend(['BASELINE_PREFIX = '+repr(b[:1728]),'JOURNAL_ID = '+repr(bytes.fromhex('8c2ec099120c4d7c881d83b56ad0b7e3')),'LIMIT = '+repr(a.limit),(ROOT/'tools/fram_workload_probe.py').read_text(), 'if __name__ == "__main__":\n    device_main()\n'])
    source='\n'.join(chunks)
    compile(source,'bundle','exec')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf8') as f: f.write(source)
    print('WORKLOAD BUNDLE CREATED',a.output)
if __name__=='__main__': main()
