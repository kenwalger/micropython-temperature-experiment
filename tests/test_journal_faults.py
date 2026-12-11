import unittest
from support.fault_fram import FaultFRAM
from firmware.journal.journal import Journal
from firmware.journal.storage import Storage
from firmware.journal.layout import slot_address
from firmware.journal.codec import encode_diagnostic

ID = bytes(range(16))
P = encode_diagnostic(5)
PROTECTED = bytes(range(256))*5
A = slot_address(1)

# name, operation, address, length, occurrence, persisted prefix, expected state, body validity
CASES = [
    ('before pending', 'write', A+63, 1, 1, 0, 'EMPTY', None),
    ('after pending', 'write', A+63, 1, 1, 1, 'PENDING', False),
    ('partial first chunk', 'write', A, 32, 1, 13, 'PENDING', False),
    ('after first chunk', 'write', A, 32, 1, 32, 'PENDING', False),
    ('partial second chunk', 'write', A+32, 31, 1, 17, 'PENDING', False),
    ('after complete body', 'write', A+32, 31, 1, 31, 'PENDING', True),
    ('before commit', 'write', A+63, 1, 2, 0, 'PENDING', True),
    ('commit persisted without ack', 'write', A+63, 1, 2, 1, 'COMMITTED_VALID', True),
    ('final read fails', 'read', A, 64, 4, 0, 'COMMITTED_VALID', True),
]

def prepared():
    raw = FaultFRAM(PROTECTED+b'\xff'*31488)
    j = Journal(Storage(raw)); j.initialize(ID); j.append(2,P)
    return raw,j

class FaultTests(unittest.TestCase):
    def test_append_interruptions(self):
        for name,op,address,length,occ,prefix,expected,valid in CASES:
            with self.subTest(name=name):
                raw,j = prepared(); before = raw.snapshot()
                raw.arm(op,address,length,occ,prefix)
                with self.assertRaises(OSError): j.append(2,P)
                self.assertTrue(raw.fired)
                image = raw.snapshot()
                self.assertEqual(image[:A],before[:A])
                self.assertEqual(image[A+64:],before[A+64:])
                restarted = FaultFRAM(image); recovered = Journal(Storage(restarted))
                state = recovered.recover()
                self.assertEqual(state,recovered.recover())
                self.assertEqual(restarted.snapshot(),image)
                self.assertEqual(restarted.write_count,0)
                self.assertEqual(state['errors'],[])
                self.assertEqual(state['slots'][1]['state'],expected)
                self.assertEqual(state['slots'][1].get('body_valid'),valid)
                seq = 3 if expected=='COMMITTED_VALID' else 2
                self.assertEqual([r['sequence'] for r in state['records']],list(range(1,seq)))
                self.assertEqual(state['next_sequence'],seq)
                self.assertEqual(state['next_slot'],1 if expected=='EMPTY' else 2)
                self.assertEqual(recovered.append(2,P),(ID,seq))
                if expected!='EMPTY': self.assertEqual(restarted.snapshot()[A:A+64],image[A:A+64])
                self.assertEqual(restarted.snapshot()[:A],before[:A])
                print('PASS:',name,expected,'next sequence',seq)

    def test_unsafe_slots(self):
        for offset,value,expected in [(12,0,'COMMITTED_INVALID'),(63,0,'UNKNOWN'),(63,255,'UNKNOWN')]:
            with self.subTest(expected=expected,offset=offset,value=value):
                raw,j=prepared(); j.append(2,P); j.append(2,P)
                raw.data[A+offset]=value
                image=raw.snapshot(); state=j.recover()
                self.assertEqual(state['slots'][1]['state'],expected)
                self.assertEqual([r['sequence'] for r in state['records']],[1,3])
                with self.assertRaises(ValueError): j.append(2,P)
                self.assertEqual(raw.snapshot(),image)

    def test_unreadable_and_short_reads(self):
        for mode in ('raise','short'):
            with self.subTest(mode=mode):
                raw,j=prepared(); image=raw.snapshot()
                raw.arm('read',A,64,mode=mode)
                self.assertEqual(j.recover()['slots'][1]['state'],'UNREADABLE')
                raw.arm('read',A,64,mode=mode)
                with self.assertRaises(ValueError): j.append(2,P)
                self.assertEqual(raw.snapshot(),image)
                self.assertEqual(j.recover()['next_sequence'],2)

    def test_interrupted_initialization(self):
        for address,length,occ,prefix,ready in [(1535,1,1,0,False),(1535,1,1,1,False),(1536,64,1,17,False),(1280,32,1,13,False),(1535,1,2,0,False),(1535,1,2,1,True)]:
            with self.subTest(address=address,occ=occ,prefix=prefix):
                raw=FaultFRAM(PROTECTED+b'\xff'*31488); j=Journal(Storage(raw))
                raw.arm('write',address,length,occ,prefix)
                with self.assertRaises(OSError): j.initialize(ID)
                self.assertTrue(raw.fired)
                image=raw.snapshot(); fresh=FaultFRAM(image); j=Journal(Storage(fresh))
                self.assertEqual(image[:1280],PROTECTED)
                if ready:
                    self.assertEqual(j.recover()['next_sequence'],1)
                else:
                    with self.assertRaises(ValueError): j.recover()
                    with self.assertRaises(ValueError): j.append(2,P)
                self.assertEqual(fresh.snapshot(),image)
                self.assertEqual(fresh.write_count,0)
