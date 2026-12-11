import argparse, hashlib, json, re, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from firmware.journal.codec import encode_observation
from firmware.journal.record import encode_record, classify
from firmware.journal.layout import COMMITTED
from firmware.journal.descriptor import decode_descriptor
from build_fram_append import EXPECTED,JID

def lines(path):
    raw=path.read_bytes()
    return raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig').splitlines()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def verify(b,log,capture):
    require(len(b)==32768 and hashlib.sha256(b).hexdigest()==EXPECTED,'baseline')
    require(decode_descriptor(b[1280:1536])==JID,'descriptor')
    require(len(log)==9 and log[0]=='APP_BEGIN '+JID.hex() and log[-1]=='APP_END','append framing')
    records=[]; frames=[]
    for seq in range(1,4):
        a,c=log[2*seq-1:2*seq+1]
        require(a.startswith('APP_ACQ ') and c.startswith('APP_COMMIT '),'event order')
        a=json.loads(a[8:]); c=json.loads(c[11:]); r=a['result']; o=r['observation']
        require(a['sequence']==seq and r['status']=='ACCEPTED' and c==dict(sequence=seq,slot=seq-1,observation=o),'event mismatch')
        require(o['rtc_osf'] is False and o['sensor_rom']=='287eeed100000063','policy')
        frames.append(encode_record(JID,seq,1,encode_observation(o),COMMITTED)); records.append(c)
    require(log[-2].startswith('APP_PASS ') and json.loads(log[-2][9:])==dict(committed=3,empty=485,next_sequence=4,next_slot=3),'final state')
    require(len(capture)==258 and capture[0]=='FRAM_BEGIN 32768 128' and capture[-1]=='FRAM_END 32768','capture framing')
    image=bytearray()
    for line in capture[1:-1]:
        m=re.fullmatch(r'FRAM_DATA ([0-9a-f]{4}) ([0-9a-f]{256})',line)
        require(m is not None and int(m[1],16)==len(image),'capture chunk')
        image.extend(bytes.fromhex(m[2]))
    image=bytes(image)
    require(image==b[:1536]+b''.join(frames)+b[1728:],'exact image mismatch')
    require(all(classify(JID,image[a:a+64])['state']=='COMMITTED_VALID' for a in range(1536,1728,64)),'record integrity')
    return image,dict(pass_=True,journal_id=JID.hex(),sha256=hashlib.sha256(image).hexdigest(),protected_identical=True,descriptor_identical=True,committed=3,empty=485,next_sequence=4,next_slot=3,records=records)
def main():
    p=argparse.ArgumentParser()
    for name in ('baseline','append_log','capture','output'): p.add_argument(name,type=Path)
    a=p.parse_args(); image,report=verify(a.baseline.read_bytes(),lines(a.append_log),lines(a.capture)); report['pass']=report.pop('pass_')
    a.output.mkdir(exist_ok=False,parents=True)
    (a.output/'read.bin').write_bytes(image)
    (a.output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2)); print('APPEND VERIFICATION PASS')
if __name__=='__main__': main()
