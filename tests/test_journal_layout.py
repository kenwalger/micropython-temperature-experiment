import unittest
from firmware.journal.layout import *
class LayoutTests(unittest.TestCase):
    def test_addresses(self):
        self.assertEqual(slot_address(0),0x600)
        self.assertEqual(slot_address(487),0x7fc0)
        self.assertEqual(slot_address(487)+64,32768)
        for i in (-1,488,True):
            with self.assertRaises(ValueError): slot_address(i)
    def test_write_bounds(self):
        validate_write(0x500,0x7b00)
        for a,n in ((0x4ff,1),(32768,1),(32767,2),(0x500,0),(0x500,-1)):
            with self.assertRaises(ValueError): validate_write(a,n)
