import unittest
from firmware.journal.codec import *
OBS=dict(temperature_c=18.875,sensor_rom='287eeed100000063',read_at_utc='2026-12-04T20:39:53Z',timestamp_basis=BASIS,rtc_osf=False)
PAYLOAD=bytes.fromhex('07ea0c04142735287eeed10000006300012e')
class CodecTests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(encode_observation(OBS),PAYLOAD)
        self.assertEqual(decode_observation(PAYLOAD),OBS)
    def test_boundaries(self):
        for t in (-55,125,-0.0625,0,84.9375):
            o=dict(OBS,temperature_c=t,rtc_osf=True,read_at_utc='2000-02-29T00:00:00Z')
            self.assertEqual(decode_observation(encode_observation(o)),o)
    def test_invalid(self):
        for changes in (dict(temperature_c=85),dict(temperature_c=0.1),dict(temperature_c=float('nan')),dict(temperature_c=126),dict(read_at_utc='2100-02-29T00:00:00Z'),dict(read_at_utc='2200-01-01T00:00:00Z'),dict(rtc_osf=1),dict(sensor_rom='x'*16)):
            with self.assertRaises(ValueError): encode_observation(dict(OBS,**changes))
        with self.assertRaises(ValueError): decode_observation(PAYLOAD[:15]+b'\x02'+PAYLOAD[16:])
    def test_diagnostics(self):
        for c in (None,0,5,0xffffffff): self.assertEqual(decode_diagnostic(encode_diagnostic(c)),c)
        for c in (-1,True,0x100000000):
            with self.assertRaises(ValueError): encode_diagnostic(c)
        with self.assertRaises(ValueError): decode_diagnostic(bytes.fromhex('010000000001'))
