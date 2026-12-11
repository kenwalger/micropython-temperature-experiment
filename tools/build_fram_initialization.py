import argparse, ast, hashlib, uuid, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
EXPECTED = 'f52b318539cc5fcfe19d6f6fcc395f445fdbd4413921810430a6cb12bad4fe31'
ORDER = ('layout','codec','descriptor','record','storage','recovery','journal','fram')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('baseline',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--authorize',required=True,choices=['INITIALIZE-EMPTY-JOURNAL'])
    a=p.parse_args()
    b=a.baseline.read_bytes()
    if len(b)!=32768 or hashlib.sha256(b).hexdigest()!=EXPECTED or b[0x500:]!=b'\xff'*31488:
        raise ValueError('baseline invalid')
    jid=uuid.uuid4().bytes
    chunks=[]
    for name in ORDER:
        source=(ROOT/'firmware/journal'/ (name+'.py')).read_text(encoding='utf8')
        lines=source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if isinstance(node,ast.ImportFrom) and node.level:
                for i in range(node.lineno-1,node.end_lineno): lines[i]='\n'
        chunks.append(''.join(lines))
    chunks.append('BASELINE_PREFIX = '+repr(b[:0x500]))
    chunks.append('JOURNAL_ID = '+repr(jid))
    chunks.append((ROOT/'tools/fram_initialize_probe.py').read_text(encoding='utf8'))
    chunks.append('if __name__ == "__main__":\n    device_main()\n')
    a.output.mkdir(parents=True,exist_ok=False)
    source='\n'.join(chunks)
    compile(source,'bundle','exec')
    (a.output/'initialize-bundle.py').write_text(source,encoding='utf8')
    (a.output/'manifest.json').write_text(json.dumps({'journal_id':jid.hex(),'baseline_sha256':EXPECTED},indent=2),encoding='utf8')
    print('INIT BUNDLE CREATED',jid.hex())
if __name__=='__main__': main()
