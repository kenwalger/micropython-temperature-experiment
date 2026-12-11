import unittest
from firmware.journal.fram import Fram
from firmware.journal.storage import Storage

class Bus:
    def __init__(self):
        self.data=bytearray(b'\xff'*32768)
        self.calls=[]
        self.short=False
        self.fail=False
    def readfrom_mem(self, dev, addr, count, addrsize):
        self.calls.append(('read',dev,addr,count,addrsize))
        if self.fail: raise OSError('bus failure')
        return bytes(self.data[addr:addr+count-int(self.short)])
    def writeto_mem(self,dev,addr,data,addrsize):
        self.calls.append(('write',dev,addr,len(data),addrsize))
        self.data[addr:addr+len(data)]=data

class FramTests(unittest.TestCase):
    def setUp(self):
        self.bus=Bus(); self.fram=Fram(self.bus)
    def test_read_chunks(self):
        self.assertEqual(Storage(self.fram).read(0x500,256),b'\xff'*256)
        self.assertEqual(self.bus.calls,[('read',0x50,0x500,128,16),('read',0x50,0x580,128,16)])
    def test_edges(self):
        self.assertEqual(self.fram.read(0,1),b'\xff')
        self.assertEqual(self.fram.read(32767,1),b'\xff')
    def test_invalid_reads(self):
        for addr,n in [(-1,1),(32768,1),(32767,2),(0,0),(True,1),(0,True)]:
            with self.assertRaises(ValueError): self.fram.read(addr,n)
        self.assertEqual(self.bus.calls,[])
    def test_read_only(self):
        with self.assertRaises(OSError): self.fram.write(0x500,b'x')
        self.assertEqual(self.bus.calls,[])
    def test_write_bounds(self):
        f=Fram(self.bus,writable=True)
        for addr,data in [(0x4ff,b'xx'),(32767,b'xx'),(0x500,b''),(0x500,bytearray(b'x'))]:
            with self.assertRaises(ValueError): f.write(addr,data)
        self.assertEqual(self.bus.calls,[])
    def test_write_chunks(self):
        f=Fram(self.bus,writable=True); before=bytes(self.bus.data[:0x500]); data=bytes(range(65))
        Storage(f).write(0x500,data)
        self.assertEqual(self.bus.calls,[('write',0x50,0x500,32,16),('write',0x50,0x520,32,16),('write',0x50,0x540,1,16)])
        self.assertEqual(f.read(0x500,65),data)
        self.assertEqual(bytes(self.bus.data[:0x500]),before)
    def test_short(self):
        self.bus.short=True
        with self.assertRaises(OSError): self.fram.read(0,128)
    def test_error(self):
        self.bus.fail=True
        with self.assertRaises(OSError): self.fram.read(0,128)
    def test_address_and_mode(self):
        for addr in (0x49,0x58,True):
            with self.assertRaises(ValueError): Fram(self.bus,addr)
        with self.assertRaises(ValueError): Fram(self.bus,writable=1)
