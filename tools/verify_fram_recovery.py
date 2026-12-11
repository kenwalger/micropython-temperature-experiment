import argparse, hashlib, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.fram_recovery_probe import recovery_report
EXPECTED='d8898ad916ef16f83f74943ef342aaea5a7f8074bfa149d731be3026eed0325e'
class Image:
    def __init__(self,data): self.data=data
    def read(self,a,n): return self.data[a:a+n]
def parse(path):
    raw=path.read_bytes(); lines=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig').splitlines()
    if len(lines)!=3 or lines[0]!='REC_BEGIN' or lines[-1]!='REC_END' or not lines[1].startswith('REC_RESULT '): raise ValueError('capture framing')
    return json.loads(lines[1][11:])
def verify(data,first,second):
    if len(data)!=32768 or hashlib.sha256(data).hexdigest()!=EXPECTED: raise ValueError('3D reference mismatch')
    expected=recovery_report(Image(data))
    if expected['counts']!={'EMPTY':485,'PENDING':0,'COMMITTED_VALID':3,'COMMITTED_INVALID':0,'UNKNOWN':0,'UNREADABLE':0} or expected['errors'] or (expected['frontier'],expected['next_sequence'],expected['next_slot'])!=(2,4,3): raise ValueError('reference state')
    if first!=expected or second!=expected: raise ValueError('recovery mismatch')
    return dict(pass_=True,reference_sha256=EXPECTED,scans_match=True,recovery=expected)
def main():
    p=argparse.ArgumentParser()
    for n in ('reference','first','second','output'): p.add_argument(n,type=Path)
    a=p.parse_args(); report=verify(a.reference.read_bytes(),parse(a.first),parse(a.second)); report['pass']=report.pop('pass_')
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,indent=2)); print('RECOVERY VERIFICATION PASS')
if __name__=='__main__': main()
