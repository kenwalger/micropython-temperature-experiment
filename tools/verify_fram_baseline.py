"""Reconstruct two independent FRAM exports and preserve host evidence.

Usage: python tools/verify_fram_baseline.py READ1 READ2 OUTPUT_DIRECTORY
The output directory must not already exist. No device access is performed.
"""
import argparse
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path
from datetime import datetime, timezone

SIZE = 32768
CHUNK = 128


def parse_export(path: Path) -> bytes:
    raw = path.read_bytes()
    encoding = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
    lines = raw.decode(encoding).splitlines()
    data = bytearray()
    state = 'before'
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line == 'FRAM_BEGIN 32768 128' and state == 'before':
            state = 'reading'
        elif line == 'FRAM_END 32768' and state == 'reading' and len(data) == SIZE:
            state = 'done'
        elif state == 'reading':
            match = re.fullmatch(r'FRAM_DATA ([0-9a-fA-F]{4}) ([0-9a-fA-F]{256})', line)
            if not match or int(match[1], 16) != len(data) or len(data) >= SIZE:
                raise ValueError(f'{path}: malformed or out-of-order chunk at {len(data):04x}')
            data.extend(bytes.fromhex(match[2]))
        else:
            raise ValueError(f'{path}: unexpected output: {line[:80]}')
    if state != 'done' or len(data) != SIZE:
        raise ValueError(f'{path}: incomplete export')
    return bytes(data)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inspect_record(image: bytes, offset: int) -> dict:
    length, stored = struct.unpack_from('>HI', image, offset)
    result = {'address': hex(offset), 'length': length, 'stored_crc32': f'{stored:08x}'}
    if not 1 <= length <= 506:
        return dict(result, status='invalid_length')
    payload = image[offset+6:offset+6+length]
    actual = zlib.crc32(payload) & 0xffffffff
    result['calculated_crc32'] = f'{actual:08x}'
    if actual != stored:
        return dict(result, status='checksum_mismatch')
    try:
        observation = json.loads(payload.decode('utf-8'))
    except (UnicodeError, ValueError):
        return dict(result, status='invalid_json')
    return dict(result, status='checksum_and_json_valid', observation=observation)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('read1', type=Path)
    parser.add_argument('read2', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.read1.samefile(args.read2):
        parser.error('Provide two separate capture files')
    a, b = parse_export(args.read1), parse_export(args.read2)
    regions = {'full': (0, SIZE), 'reserved': (0, 0x500), 'scratch': (0, 0x100),
               'observation': (0x100, 0x300), 'fixture': (0x300, 0x500), 'future_journal': (0x500, SIZE)}
    report = {'verified_at_host_utc': datetime.now(timezone.utc).isoformat(),
              'byte_identical': a == b, 'capture_paths': [str(args.read1), str(args.read2)],
              'regions': {name: {'bytes': end-start, 'read1_sha256': sha(a[start:end]),
                                 'read2_sha256': sha(b[start:end])} for name,(start,end) in regions.items()},
              'records': []}
    for image in (a,b):
        original, fixture = inspect_record(image, 0x100), inspect_record(image, 0x300)
        report['records'].append({'original': original, 'fixture': fixture})
    report['baseline_pass'] = a == b and all(
        r['original']['status'] == 'checksum_and_json_valid' and r['original']['stored_crc32'] == '5cc90e2a'
        and r['fixture']['status'] == 'checksum_mismatch' and r['fixture']['stored_crc32'] == '5cc90e2a'
        and r['fixture']['calculated_crc32'] == '6bf9fca2' for r in report['records'])
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in [('read1.bin', a), ('read2.bin', b)]:
        with (args.output / name).open('xb') as f:
            f.write(data)
    with (args.output / 'verification.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    print('BASELINE PASS' if report['baseline_pass'] else 'BASELINE FAIL — investigate before writes')
    return 0 if report['baseline_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
