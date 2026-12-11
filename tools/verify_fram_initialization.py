import argparse, hashlib, json, re, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from firmware.journal.descriptor import encode_descriptor
from build_fram_initialization import EXPECTED

def verify(baseline,image,jid):
    return len(baseline)==32768 and hashlib.sha256(baseline).hexdigest()==EXPECTED and image==baseline[:0x500]+encode_descriptor(jid)+baseline[0x600:]

def main():
    p=argparse.ArgumentParser()
    for n in ('baseline','capture','manifest','output'): p.add_argument(n,type=Path)
    a=p.parse_args(); raw=a.capture.read_bytes(); lines=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig').splitlines()
    jid=bytes.fromhex(json.loads(a.manifest.read_text())['journal_id'])
    if len(lines)!=260 or lines[:3]!=['INIT_BEGIN '+jid.hex(),'INIT_PASS 488 EMPTY next_sequence=1 next_slot=0','FRAM_BEGIN 32768 128'] or lines[-1]!='FRAM_END 32768': raise ValueError('capture framing')
    image=bytearray()
    for line in lines[3:-1]:
        m=re.fullmatch(r'FRAM_DATA ([0-9a-f]{4}) ([0-9a-f]{256})',line)
        if not m or int(m[1],16)!=len(image): raise ValueError('capture chunk')
        image.extend(bytes.fromhex(m[2]))
    b=a.baseline.read_bytes(); ok=verify(b,bytes(image),jid)
    a.output.mkdir(parents=True,exist_ok=False); (a.output/'read.bin').write_bytes(image)
    report={'pass':ok,'journal_id':jid.hex(),'protected_identical':image[:0x500]==b[:0x500],'slots_all_ff':image[0x600:]==b'\xff'*31232,'sha256':hashlib.sha256(image).hexdigest()}
    (a.output/'verification.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2)); print('INITIALIZATION PASS' if ok else 'INITIALIZATION FAIL'); return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
