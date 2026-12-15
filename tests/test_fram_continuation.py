import unittest, hashlib
from pathlib import Path
from tools import fram_continuation_probe as probe
from firmware.journal import journal,descriptor,record,codec,layout,storage,recovery
from support.simulated_fram import SimulatedFRAM
for mod in (journal,descriptor,record,codec,layout,storage,recovery):
    for name in dir(mod):
        if not name.startswith('_'): setattr(probe,name,getattr(mod,name))
ORIGINAL=(Path(__file__).resolve().parents[1]/'evidence/experiment-3d/verified/read.bin').read_bytes()
JID=descriptor.decode_descriptor(ORIGINAL[1280:1536])
BASE=ORIGINAL[:1728]+b''.join(record.encode_record(JID,s,2,codec.encode_diagnostic(None),layout.COMMITTED) for s in (4,5))+ORIGINAL[1856:]
OBS=dict(read_at_utc='2026-12-15T16:22:05Z',timestamp_basis='rtc_after_conversion',rtc_osf=False,sensor_rom='287eeed100000063',temperature_c=15.4375)
def accepted(): return dict(status='ACCEPTED',observation=OBS)
class Continuation(unittest.TestCase):
    def run_case(self,b,acq=accepted):
        events=[]
        probe.continuation_checked(storage.Storage(b),lambda:storage.Storage(b),BASE,JID,acq,lambda t,v:events.append((t,v)))
        return events
    def test_success(self):
        self.assertEqual(hashlib.sha256(BASE).hexdigest(),'18b7f7fe818c1aebfe573c657925fc151e2708a8f450501cde9509bf31e6cde8')
        b=SimulatedFRAM(BASE); events=self.run_case(b)
        self.assertEqual(b.snapshot(),BASE[:1856]+record.encode_record(JID,6,1,codec.encode_observation(OBS),layout.COMMITTED)+BASE[1920:])
        self.assertEqual(events[-1][0],'CONT_PASS')
    def test_repeat(self):
        b=SimulatedFRAM(BASE); self.run_case(b); n=b.write_count
        with self.assertRaises(ValueError): self.run_case(b)
        self.assertEqual(b.write_count,n)
    def test_changed_baseline(self):
        b=SimulatedFRAM(bytes([BASE[0]^1])+BASE[1:])
        with self.assertRaises(ValueError): self.run_case(b)
        self.assertEqual(b.write_count,0)
    def test_rejected(self):
        b=SimulatedFRAM(BASE)
        with self.assertRaises(ValueError): self.run_case(b,lambda:dict(status='REJECTED',observation=None))
        self.assertEqual(b.write_count,0); self.assertEqual(b.snapshot(),BASE)
    def test_changed_during_acquisition(self):
        b=SimulatedFRAM(BASE)
        def acq():
            b.data[0]^=1
            return accepted()
        with self.assertRaises(ValueError): self.run_case(b,acq)
        self.assertEqual(b.write_count,0)
    def test_interrupted(self):
        class Broken(SimulatedFRAM):
            def write(self,a,d):
                super().write(a,d)
                raise OSError('lost acknowledgement')
        b=Broken(BASE)
        with self.assertRaises(OSError): self.run_case(b)
        self.assertEqual(b.write_count,1)
        self.assertEqual(b.snapshot(),BASE[:1919]+bytes([layout.PENDING])+BASE[1920:])
