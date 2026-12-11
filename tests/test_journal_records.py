import unittest,struct
from firmware.journal.record import *
from firmware.journal.codec import encode_diagnostic
JID=bytes(range(1,17)); P=bytes.fromhex('07ea0c04142735287eeed10000006300012e')
class RecordTests(unittest.TestCase):
    def test_known_answer(self):
        r=encode_record(JID,1,1,P,COMMITTED)
        self.assertEqual(len(r),64); self.assertEqual(r[59:63].hex(),'a1fd0201')
        self.assertEqual(r[30:59],bytes(29))
        self.assertEqual(classify(JID,r)['record']['payload']['temperature_c'],18.875)
        self.assertEqual(classify(b'x'*16,r)['state'],'COMMITTED_INVALID')
    def test_states(self):
        for data,state in ((None,'UNREADABLE'),(b'', 'UNREADABLE'),(b'\xff'*64,'EMPTY'),(b'\xff'*63+b'\x7f','PENDING'),(b'\xff'*63+b'\x3f','COMMITTED_INVALID'),(b'\xff'*63+b'\x00','UNKNOWN'),(b'\x00'+b'\xff'*63,'UNKNOWN'),(encode_record(JID,1,1,P),'PENDING'),(encode_record(JID,1,1,P,COMMITTED),'COMMITTED_VALID')):
            self.assertEqual(classify(JID,data)['state'],state)
    def test_corruption(self):
        r=encode_record(JID,1,1,P,COMMITTED)
        for i in range(63):
            b=bytearray(r); b[i]^=1
            self.assertEqual(classify(JID,bytes(b))['state'],'COMMITTED_INVALID')
    def test_schema_even_with_valid_crc(self):
        r=encode_record(JID,1,1,P,COMMITTED)
        for i,value in ((4,2),(5,3),(9,0),(11,17),(27,2),(30,1)):
            b=bytearray(r); b[i]=value; b[59:63]=struct.pack('>I',crc32(JID+bytes(b[:59])))
            self.assertEqual(classify(JID,bytes(b))['state'],'COMMITTED_INVALID')
    def test_sequence_and_diagnostic(self):
        for s in (0,-1,0x100000000,True):
            with self.assertRaises(ValueError): encode_record(JID,s,1,P)
        r=encode_record(JID,0xffffffff,2,encode_diagnostic(5),COMMITTED)
        self.assertEqual(decode_body(JID,r),dict(sequence=0xffffffff,type=2,payload=5))
