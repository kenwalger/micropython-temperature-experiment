"""Synthetic host demonstration; no device access."""
import sys
from pathlib import Path
from collections import Counter
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root/'tests')]
from support.simulated_fram import SimulatedFRAM
from firmware.journal.storage import Storage
from firmware.journal.journal import Journal
from firmware.journal.codec import encode_observation

protected = bytes(range(256))*5
raw = SimulatedFRAM(protected+b'\xff'*31488)
j = Journal(Storage(raw))
j.initialize(bytes(range(16)))
fixture = dict(temperature_c=18.875,sensor_rom='287eeed100000063',read_at_utc='2026-12-04T20:39:53Z',timestamp_basis='rtc_after_conversion',rtc_osf=False)
print('SIMULATION ONLY — historical payload replay, not new observations')
for _ in range(3):
    print('Committed sequence:',j.append(1,encode_observation(fixture))[1])
raw = SimulatedFRAM(raw.snapshot())
j = Journal(Storage(raw))
print('Recovered next sequence:',j.recover()['next_sequence'])
print('Committed sequence:',j.append(1,encode_observation(fixture))[1])
state=j.recover()
print('Slot counts:',dict(Counter(s['state'] for s in state['slots'])))
print('Next sequence:',state['next_sequence'])
print('Protected region unchanged:',raw.snapshot()[:1280]==protected)
assert not state['errors'] and state['next_sequence']==5 and raw.snapshot()[:1280]==protected
print('DEMONSTRATION PASS')
