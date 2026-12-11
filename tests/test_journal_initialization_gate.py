import unittest, importlib.util, pathlib
from firmware.journal.layout import *
from firmware.journal.descriptor import encode_descriptor
from firmware.journal.journal import Journal
from firmware.journal.storage import Storage
from tests.support.simulated_fram import SimulatedFRAM
from tools import fram_initialize_probe as probe
for name in ('FRAM_SIZE','DESCRIPTOR_ADDRESS','SLOT_START','encode_descriptor','Journal'):
    setattr(probe,name,globals()[name])
class InitializationGateTests(unittest.TestCase):
    def setUp(self):
        self.baseline=b'x'*1280+b'\xff'*31488
        self.backend=SimulatedFRAM(self.baseline)
        self.storage=Storage(self.backend)
        self.jid=bytes(range(1,17))
    def run_gate(self):
        return probe.initialize_checked(self.storage,lambda:self.storage,self.baseline,self.jid)
    def test_success(self):
        self.assertEqual(self.run_gate(),self.baseline[:1280]+encode_descriptor(self.jid)+self.baseline[1536:])
    def test_changed_protected(self):
        self.backend.data[0]=0
        with self.assertRaises(ValueError): self.run_gate()
        self.assertEqual(self.backend.write_count,0)
    def test_nonempty(self):
        self.backend.data[1536]=0
        with self.assertRaises(ValueError): self.run_gate()
        self.assertEqual(self.backend.write_count,0)
    def test_repeat_refused(self):
        self.run_gate(); count=self.backend.write_count
        with self.assertRaises(ValueError): self.run_gate()
        self.assertEqual(self.backend.write_count,count)
