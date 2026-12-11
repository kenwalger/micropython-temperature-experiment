"""Compare a new capture with the verified 3A binary and known digest."""
import argparse
import json
from pathlib import Path
from verify_fram_baseline import parse_export, sha, inspect_record
EXPECTED = 'f52b318539cc5fcfe19d6f6fcc395f445fdbd4413921810430a6cb12bad4fe31'
def compare(baseline, image):
    regions = {'full':(0,32768),'protected':(0,0x500),'scratch':(0,0x100),'observation':(0x100,0x300),'fixture':(0x300,0x500),'future_journal':(0x500,32768)}
    original, fixture = inspect_record(image,0x100), inspect_record(image,0x300)
    result = {'baseline_sha256':sha(baseline),'capture_sha256':sha(image),'byte_identical':baseline==image,'regions':{n:{'match':baseline[a:b]==image[a:b],'sha256':sha(image[a:b])} for n,(a,b) in regions.items()},'original':original,'fixture':fixture,'future_journal_all_ff':image[0x500:]==b'\xff'*31488}
    result['pass'] = len(baseline)==len(image)==32768 and sha(baseline)==EXPECTED and baseline==image and original['status']=='checksum_and_json_valid' and original['stored_crc32']=='5cc90e2a' and fixture['status']=='checksum_mismatch' and fixture['stored_crc32']=='5cc90e2a' and fixture['calculated_crc32']=='6bf9fca2' and result['future_journal_all_ff']
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','capture','output'): p.add_argument(name,type=Path)
    a=p.parse_args()
    baseline=a.baseline.read_bytes()
    image=parse_export(a.capture)
    report=compare(baseline,image)
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/'read.bin').write_bytes(image)
    (a.output/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))
    print('ADAPTER PASS' if report['pass'] else 'ADAPTER FAIL — stop before writes')
    return 0 if report['pass'] else 1
if __name__=='__main__': raise SystemExit(main())
