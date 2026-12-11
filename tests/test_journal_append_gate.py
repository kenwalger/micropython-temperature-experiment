import unittest
from tools import fram_append_probe as probe
from firmware.journal import journal, descriptor, record, codec, layout, storage
from support.simulated_fram import SimulatedFRAM
for mod in (journal,descriptor,record,codec,layout,storage):
    for name in dir(mod):
        if not name.startswith('_'): setattr(probe,name,getattr(mod,name))
JID=bytes(range(1,17))
BASE=b'x'*1280+descriptor.encode_descriptor(JID)+b'\xff'*31232
OBS=dict(temperature_c=16.125,sensor_rom='287eeed100000063',read_at_utc='2026-12-11T16:49:18Z',timestamp_basis='rtc_after_conversion',rtc_osf=False)
OK=dict(status='ACCEPTED',observation=OBS,attempts=1,failures=[])
BAD=dict(status='REJECTED',observation=None,attempts=3,failures=[])
class Gate(unittest.TestCase):
    def run_gate(self,backend,results):
        events=[]
        probe.append_checked(storage.Storage(backend),lambda:storage.Storage(backend),BASE,JID,lambda:next(results),lambda tag,value:events.append((tag,value)))
        return events
    def test_three(self):
        b=SimulatedFRAM(BASE); events=self.run_gate(b,iter([OK]*3))
        self.assertEqual(events[-1][0],'APP_PASS')
        self.assertEqual(b.snapshot(),BASE[:1536]+b''.join(record.encode_record(JID,s,1,codec.encode_observation(OBS),layout.COMMITTED) for s in range(1,4))+b'\xff'*31040)
        count=b.write_count
        with self.assertRaises(ValueError): self.run_gate(b,iter([OK]*3))
        self.assertEqual(b.write_count,count)
    def test_changed_baseline(self):
        b=SimulatedFRAM(b'y'+BASE[1:])
        with self.assertRaises(ValueError): self.run_gate(b,iter([OK]*3))
        self.assertEqual(b.write_count,0)
    def test_rejected_first(self):
        b=SimulatedFRAM(BASE)
        with self.assertRaises(ValueError): self.run_gate(b,iter([BAD]))
        self.assertEqual(b.write_count,0)
    def test_rejected_second(self):
        b=SimulatedFRAM(BASE)
        with self.assertRaises(ValueError): self.run_gate(b,iter([OK,BAD]))
        self.assertEqual(b.snapshot()[1600:],BASE[1600:])
        self.assertEqual(journal.Journal(storage.Storage(b)).recover()['next_sequence'],2)
    def test_write_failure_no_retry(self):
        class Broken(SimulatedFRAM):
            def write(self,a,d):
                super().write(a,d)
                raise OSError('lost acknowledgement')
        b=Broken(BASE)
        with self.assertRaises(OSError): self.run_gate(b,iter([OK]*3))
        self.assertEqual(b.write_count,1)
        self.assertEqual(b.snapshot()[1599],layout.PENDING)
