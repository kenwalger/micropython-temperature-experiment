import argparse, ast, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXPECTED='222e2eb4ae6c2237e681b705d4dee6e52d898b2d7f6778ec081d0b963d38d7bc'
JID=bytes.fromhex('8c2ec099120c4d7c881d83b56ad0b7e3')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('baseline',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--authorize',required=True,choices=['APPEND-THREE-OBSERVATIONS'])
    a=p.parse_args()
    b=a.baseline.read_bytes()
    if len(b)!=32768 or hashlib.sha256(b).hexdigest()!=EXPECTED or b[0x600:]!=b'\xff'*31232:
        raise ValueError('baseline invalid')
    chunks=[]
    for name in ('layout','codec','descriptor','record','storage','recovery','journal','fram'):
        source=(ROOT/'firmware/journal'/(name+'.py')).read_text(encoding='utf8')
        lines=source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if isinstance(node,ast.ImportFrom) and node.level:
                for i in range(node.lineno-1,node.end_lineno): lines[i]='\n'
        chunks.append(''.join(lines))
    chunks.extend([(ROOT/'firmware/experiments/acquisition.py').read_text(), 'BASELINE_PREFIX = '+repr(b[:0x600]),'JOURNAL_ID = '+repr(JID),(ROOT/'tools/fram_append_probe.py').read_text(), 'if __name__ == "__main__":\n    device_main()\n'])
    source='\n'.join(chunks)
    compile(source,'bundle','exec')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf8') as f: f.write(source)
    print('APPEND BUNDLE CREATED',a.output)
if __name__=='__main__': main()
