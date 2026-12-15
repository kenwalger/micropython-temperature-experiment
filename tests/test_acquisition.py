import unittest
from firmware.experiments import acquisition as a
from firmware.journal.codec import calendar, encode_observation
a.calendar=calendar
a.encode_observation=encode_observation
STAMP='2026-12-11T12:00:00Z'
class Sensor:
    def __init__(self,values,absent=False): self.values=iter(values); self.absent=absent; self.conversions=0
    def scan(self): return [] if self.absent else [a.EXPECTED_ROM]
    def convert_temp(self): self.conversions+=1
    def read_temp(self,rom):
        v=next(self.values)
        if isinstance(v,Exception): raise v
        return v
class Tests(unittest.TestCase):
    def run_case(self,values,clock=lambda:(STAMP,False),absent=False):
        s=Sensor(values,absent); waits=[]; r=a.acquire(s,clock,waits.append); return r,s,waits
    def test_normal(self):
        r,s,w=self.run_case([18.875]); self.assertEqual(r['observation']['temperature_c'],18.875); self.assertEqual(w,[750])
    def test_85_then_valid(self):
        r,s,w=self.run_case([85,18]); self.assertEqual(r['status'],'ACCEPTED'); self.assertEqual(s.conversions,2); self.assertEqual(w,[750,250,750])
    def test_85_repeated(self):
        r,s,w=self.run_case([85]*3); self.assertIsNone(r['observation']); self.assertEqual(len(r['failures']),3)
    def test_absent(self):
        r,s,w=self.run_case([],absent=True); self.assertEqual(s.conversions,0); self.assertEqual(r['status'],'REJECTED')
    def test_io(self):
        r,s,w=self.run_case([OSError('CRC'),18]); self.assertEqual(r['status'],'ACCEPTED'); self.assertEqual(len(r['failures']),1)
    def test_invalid(self):
        for v in [True,None,float('nan'),126,-56,18.1]:
            with self.subTest(v=v): self.assertIsNone(self.run_case([v]*3)[0]['observation'])
    def test_osf(self): self.assertIsNone(self.run_case([18]*3,lambda:(STAMP,True))[0]['observation'])
    def test_calendar(self): self.assertIsNone(self.run_case([18]*3,lambda:('2026-02-30T00:00:00Z',False))[0]['observation'])
    def test_clock_io(self):
        def clock(): raise OSError('RTC')
        self.assertIsNone(self.run_case([18]*3,clock)[0]['observation'])
    def test_rtc(self):
        class Bus:
            def readfrom_mem(self,addr,reg,n): return bytes.fromhex('00591205111226') if reg==0 else b'\x00'
        self.assertEqual(a.rtc_read(Bus()),('2026-12-11T12:59:00Z',False))
    def test_bcd(self):
        with self.assertRaises(ValueError): a.bcd(0x1a)

    def test_generic_crc_then_valid(self):
        r,s,w=self.run_case([Exception('CRC error'),18])
        self.assertEqual(r['status'],'ACCEPTED')
        self.assertEqual(r['attempts'],2)
        self.assertEqual(r['failures'],[dict(attempt=1,stage='temperature',reason='CRC error')])
        self.assertEqual(s.conversions,2)
        self.assertEqual(w,[750,250,750])

    def test_generic_crc_repeated(self):
        def clock(): self.fail('clock must not be called after CRC failure')
        r,s,w=self.run_case([Exception('CRC error') for _ in range(3)],clock)
        self.assertEqual(r,dict(status='REJECTED',observation=None,attempts=3,
            failures=[dict(attempt=i,stage='temperature',reason='CRC error') for i in range(1,4)]))
        self.assertEqual(s.conversions,3)
        self.assertEqual(w,[750,250,750,250,750])

    def test_generic_crc_then_invalid_clock(self):
        r,s,w=self.run_case([Exception('CRC error'),18,18],lambda:(STAMP,True))
        self.assertEqual(r['status'],'REJECTED')
        self.assertIsNone(r['observation'])
        self.assertEqual(r['attempts'],3)
        self.assertEqual(r['failures'],[dict(attempt=1,stage='temperature',reason='CRC error'),
            dict(attempt=2,stage='clock',reason='RTC OSF set or unavailable'),
            dict(attempt=3,stage='clock',reason='RTC OSF set or unavailable')])

    def test_unexpected_exception_propagates(self):
        for exc in (Exception('unexpected'), RuntimeError('CRC error')):
            with self.subTest(exc=exc):
                with self.assertRaises(type(exc)) as caught:
                    self.run_case([exc])
                self.assertIs(caught.exception,exc)

    def test_rtc_observed_invalid_hour(self):
        class Bus:
            def readfrom_mem(self,addr,reg,n):
                return bytes.fromhex('21084001010100') if reg==0 else b'\x8b'
        with self.assertRaisesRegex(ValueError,'12 hour range'):
            a.rtc_read(Bus())
        r,s,w=self.run_case([18]*3,lambda:a.rtc_read(Bus()))
        self.assertEqual(r,dict(status='REJECTED',observation=None,attempts=3,
            failures=[dict(attempt=i,stage='clock',reason='12 hour range') for i in range(1,4)]))
