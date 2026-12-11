import unittest
from firmware.journal.descriptor import encode_descriptor
from firmware.journal.record import encode_record
from firmware.journal.codec import encode_observation
from firmware.journal.layout import COMMITTED
from tools.fram_recovery_probe import recovery_report
from tools.verify_fram_recovery import Image, verify
JID=bytes.fromhex('8c2ec099120c4d7c881d83b56ad0b7e3')
def fixture():
    b=bytearray(b'\xff'*32768); b[1280:1536]=encode_descriptor(JID)
    for i in range(3):
        o=dict(temperature_c=16.0625,sensor_rom='287eeed100000063',read_at_utc='2026-12-11T17:13:03Z',timestamp_basis='rtc_after_conversion',rtc_osf=False)
        b[1536+i*64:1600+i*64]=encode_record(JID,i+1,1,encode_observation(o),COMMITTED)
    return bytes(b)
class RecoveryProbeTests(unittest.TestCase):
    def test_fresh_scans(self):
        b=fixture(); a=recovery_report(Image(b)); self.assertEqual(a,recovery_report(Image(b))); self.assertEqual(a['counts']['COMMITTED_VALID'],3); self.assertEqual(a['counts']['EMPTY'],485); self.assertEqual((a['frontier'],a['next_sequence'],a['next_slot']),(2,4,3)); self.assertEqual(a['sha256_before'],a['sha256_after'])
    def test_corrupt_record(self):
        b=bytearray(fixture()); b[1550]^=1; a=recovery_report(Image(bytes(b))); self.assertEqual(a['counts']['COMMITTED_INVALID'],1); self.assertIsNone(a['next_sequence']); self.assertTrue(a['errors'])
    def test_changed_image(self):
        class Changing(Image):
            calls=0
            def read(self,a,n):
                self.calls+=1
                if self.calls>256 and a==0: return b'\x00'+self.data[1:n]
                return super().read(a,n)
        with self.assertRaisesRegex(ValueError,'image changed'): recovery_report(Changing(fixture()))
    def test_wrong_reference(self):
        with self.assertRaisesRegex(ValueError,'reference mismatch'): verify(fixture(),{}, {})
