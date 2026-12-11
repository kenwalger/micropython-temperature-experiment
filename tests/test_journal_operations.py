import unittest
from support.simulated_fram import SimulatedFRAM
from firmware.journal.storage import Storage
from firmware.journal.journal import Journal
from firmware.journal.layout import slot_address
from firmware.journal.record import encode_record
from firmware.journal.codec import encode_diagnostic

ID = bytes(range(16))
P = encode_diagnostic(5)
class Operations(unittest.TestCase):
    def setUp(self):
        self.raw = SimulatedFRAM(bytes(range(256))*5+b'\xff'*31488)
        self.s = Storage(self.raw)
        self.j = Journal(self.s)
        self.before = self.raw.snapshot()[:1280]
    def init(self):
        self.j.initialize(ID)
    def fixture(self,i,seq,marker=0x3f):
        self.s.write(slot_address(i),encode_record(ID,seq,2,P,marker))
    def test_requires_init(self):
        with self.assertRaises(ValueError): self.j.append(2,P)
        self.assertEqual(self.raw.write_count,0)
    def test_init_and_protection(self):
        self.init(); self.assertEqual(self.j.recover()['next_slot'],0)
        self.assertEqual(self.raw.snapshot()[:1280],self.before)
        before=self.raw.snapshot()
        with self.assertRaises(ValueError): self.init()
        self.assertEqual(self.raw.snapshot(),before)
    def test_unexpected_initial_bytes(self):
        self.s.write(2000,b'X'); before=self.raw.snapshot()
        with self.assertRaises(ValueError): self.init()
        self.assertEqual(self.raw.snapshot(),before)
    def test_restart(self):
        self.init()
        for i in range(1,4): self.assertEqual(self.j.append(2,P),(ID,i))
        before=self.raw.snapshot(); self.j=Journal(Storage(SimulatedFRAM(before)))
        self.assertEqual(self.j.recover()['next_sequence'],4)
        self.assertEqual(self.j.append(2,P),(ID,4))
        self.assertEqual(self.j.storage.backend.snapshot()[:1728],before[:1728])
    def test_pending_not_reused(self):
        self.init(); self.fixture(0,1,0x7f); before=self.raw.snapshot()
        self.assertEqual(self.j.append(2,P),(ID,1))
        self.assertEqual(self.raw.snapshot()[1536:1600],before[1536:1600])
    def test_duplicate(self):
        self.init(); self.fixture(0,1); self.fixture(1,1); self.blocked()
    def test_gap(self):
        self.init(); self.fixture(0,2); self.blocked()
    def test_nonmonotonic(self):
        self.init(); self.fixture(0,1); self.fixture(1,2); self.fixture(2,1); self.blocked()
    def test_hole(self):
        self.init(); self.fixture(1,1); self.blocked()
    def test_invalid_descriptor(self):
        self.init(); self.s.write(1280,b'X'); self.blocked()
    def test_unknown_and_later_valid(self):
        self.init(); self.s.write(slot_address(0)+63,b'X'); self.fixture(1,1)
        self.assertEqual(len(self.j.recover()['records']),1); self.blocked()
    def test_bounds(self):
        for a in (0,1279,32768):
            with self.assertRaises(ValueError): self.s.write(a,b'X')
        self.assertEqual(self.raw.write_count,0)
    def test_full(self):
        self.init()
        for i in range(488): self.fixture(i,i+1)
        before=self.raw.snapshot(); count=self.raw.write_count
        with self.assertRaisesRegex(ValueError,'FULL'): self.j.append(2,P)
        self.assertEqual(self.raw.snapshot(),before); self.assertEqual(self.raw.write_count,count)
    def blocked(self):
        before=self.raw.snapshot(); count=self.raw.write_count
        with self.assertRaises(ValueError): self.j.append(2,P)
        self.assertEqual(self.raw.snapshot(),before); self.assertEqual(self.raw.write_count,count)
