import unittest
from firmware.journal.descriptor import *
JID=bytes(range(1,17))
class DescriptorTests(unittest.TestCase):
    def test_known_answer(self):
        self.assertEqual(crc32(b'123456789'),0xcbf43926)
        d=encode_descriptor(JID)
        self.assertEqual(len(d),256)
        self.assertEqual(d[25:29].hex(),'35636aff')
        self.assertEqual(decode_descriptor(d),JID)
    def test_pending(self):
        d=encode_descriptor(JID,PENDING)
        self.assertEqual(decode_descriptor(d,PENDING),JID)
        with self.assertRaises(ValueError): decode_descriptor(d)
    def test_corruption(self):
        d=encode_descriptor(JID)
        for i in range(256):
            b=bytearray(d); b[i]^=1
            with self.assertRaises(ValueError): decode_descriptor(bytes(b))
    def test_id(self):
        for j in (bytes(16),b'a',None):
            with self.assertRaises(ValueError): encode_descriptor(j)
