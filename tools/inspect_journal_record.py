"""Inspect a supplied slot or generate a historical reference fixture in RAM."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from firmware.journal.record import encode_record,classify,COMMITTED

def main():
    p=argparse.ArgumentParser(); p.add_argument('--journal-id',default='0102030405060708090a0b0c0d0e0f10'); p.add_argument('--hex',dest='slot'); a=p.parse_args()
    jid=bytes.fromhex(a.journal_id)
    r=bytes.fromhex(a.slot) if a.slot is not None else encode_record(jid,1,1,bytes.fromhex('07ea0c04142735287eeed10000006300012e'),COMMITTED)
    for i in range(0,len(r),16): print('%02x: %s'%(i,r[i:i+16].hex(' ')))
    print(json.dumps(classify(jid,r),indent=2))
if __name__=='__main__': main()
