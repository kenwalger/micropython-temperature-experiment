import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'/'experiments'))
from record_encoding_benchmark import CODECS,FIXTURES,observation,encode,decode

class CodecTests(unittest.TestCase):
    def test_roundtrip(self):
        for c in CODECS:
            for f in FIXTURES:
                with self.subTest(codec=c,fixture=f):
                    o=observation(f); self.assertEqual(decode(c,encode(c,o)),o)
    def test_invalid(self):
        for c in CODECS:
            for key,value in [('temperature_c',True),('temperature_c',85),('temperature_c',float('nan')),('temperature_c',126),('rtc_osf',1),('sensor_rom','g'*16),('timestamp_basis','other'),('read_at_utc','2100-02-29T00:00:00Z'),('read_at_utc','2026-01-01T24:00:00Z')]:
                with self.subTest(codec=c,key=key,value=value):
                    o=observation(FIXTURES[0]); o[key]=value
                    with self.assertRaises(ValueError): encode(c,o)
    def test_malformed(self):
        for c in CODECS:
            with self.assertRaises(ValueError): decode(c,b'')
        for c in CODECS[2:]:
            p=encode(c,observation(FIXTURES[0]))
            with self.assertRaises(ValueError): decode(c,p+b'\x00')
            with self.assertRaises(ValueError): decode(c,p[:15]+b'\x02'+p[16:])
        with self.assertRaises(ValueError): decode('variable_binary',encode('variable_binary',observation(FIXTURES[4]))[:16]+b'\x80\x00')
    def test_off_grid(self):
        o=observation(FIXTURES[0]); o['temperature_c']=18.1
        for c in CODECS[2:]:
            with self.assertRaises(ValueError): encode(c,o)
        for c in CODECS[:2]: self.assertEqual(decode(c,encode(c,o)),o)
    def test_schema(self):
        for c in CODECS:
            o=observation(FIXTURES[0]); o['extra']=1
            with self.assertRaises(ValueError): encode(c,o)
    def test_binary_sizes(self):
        self.assertEqual(len(encode('fixed_binary',observation(FIXTURES[0]))),18)
        self.assertEqual(len(encode('variable_binary',observation(FIXTURES[4]))),17)

if __name__=='__main__': unittest.main()
