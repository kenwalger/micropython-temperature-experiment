import unittest
from pathlib import Path
from tools import fram_workload_probe as probe
from firmware.journal import journal,descriptor,record,codec,layout,storage,recovery
from support.simulated_fram import SimulatedFRAM
for mod in (journal,descriptor,record,codec,layout,storage,recovery):
    for name in dir(mod):
        if not name.startswith('_'): setattr(probe,name,getattr(mod,name))
BASE=(Path(__file__).resolve().parents[1]/'evidence/experiment-3d/verified/read.bin').read_bytes()
JID=descriptor.decode_descriptor(BASE[1280:1536])
class Workload(unittest.TestCase):
    def run_work(self,b,limit=12):
        events=[]
        probe.workload_checked(storage.Storage(b),lambda:storage.Storage(b),BASE,JID,limit,lambda t,v:events.append((t,v)))
        return events
    def test_bounded_exact_image(self):
        b=SimulatedFRAM(BASE); events=self.run_work(b)
        expected=BASE[:1728]+b''.join(record.encode_record(JID,s,2,codec.encode_diagnostic(None),layout.COMMITTED) for s in range(4,16))+b'\xff'*(31040-768)
        self.assertEqual(b.snapshot(),expected)
        self.assertEqual(events[-1],('WORK_END',{'count':12}))
        self.assertEqual(journal.Journal(storage.Storage(b)).recover()['next_sequence'],16)
    def test_limit(self):
        for n in (0,13,True):
            b=SimulatedFRAM(BASE)
            with self.assertRaises(ValueError): self.run_work(b,n)
            self.assertEqual(b.write_count,0)
    def test_changed_baseline(self):
        b=SimulatedFRAM(bytes([BASE[0]^1])+BASE[1:])
        with self.assertRaises(ValueError): self.run_work(b)
        self.assertEqual(b.write_count,0)
    def test_repeat_refused(self):
        b=SimulatedFRAM(BASE); self.run_work(b,1); count=b.write_count
        with self.assertRaises(ValueError): self.run_work(b)
        self.assertEqual(b.write_count,count)
    def test_write_failure(self):
        class Broken(SimulatedFRAM):
            def write(self,a,d):
                super().write(a,d)
                raise OSError('lost acknowledgement')
        b=Broken(BASE)
        with self.assertRaises(OSError): self.run_work(b)
        self.assertEqual(b.write_count,1)
        self.assertEqual(b.snapshot()[1791],layout.PENDING)
        self.assertEqual(b.snapshot()[:1728],BASE[:1728])
