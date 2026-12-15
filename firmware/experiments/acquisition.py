EXPECTED_ROM = bytes.fromhex('287eeed100000063') if hasattr(bytes,'fromhex') else __import__('binascii').unhexlify('287eeed100000063')

def acquire(sensor, clock, sleep_ms, attempts=3):
    failures = []
    for attempt in range(1, attempts+1):
        stage = 'discover'
        try:
            if EXPECTED_ROM not in sensor.scan():
                raise ValueError('expected sensor absent')
            stage = 'conversion'
            sensor.convert_temp()
            sleep_ms(750)
            stage = 'temperature'
            try:
                t = sensor.read_temp(EXPECTED_ROM)
            except Exception as exc:
                # MicroPython ds18x20 raises a plain Exception for CRC errors.
                # Translate only the observed driver failure, not programming errors.
                if type(exc) is Exception and str(exc) == 'CRC error':
                    raise ValueError('CRC error')
                raise
            if type(t) not in (int,float) or not -55 <= t <= 125:
                raise ValueError('temperature range or type')
            if t == 85:
                raise ValueError('ambiguous 85 C')
            if int(t*16) != t*16:
                raise ValueError('temperature grid')
            stage = 'clock'
            stamp, osf = clock()
            calendar(stamp)
            if osf is not False:
                raise ValueError('RTC OSF set or unavailable')
            observation = dict(temperature_c=t, sensor_rom='287eeed100000063', read_at_utc=stamp, timestamp_basis='rtc_after_conversion', rtc_osf=False)
            stage = 'codec'
            encode_observation(observation)
            return dict(status='ACCEPTED', observation=observation, failures=failures, attempts=attempt)
        except (OSError, ValueError) as exc:
            failures.append(dict(attempt=attempt, stage=stage, reason=str(exc)))
        if attempt < attempts:
            sleep_ms(250)
    return dict(status='REJECTED', observation=None, failures=failures, attempts=attempts)

def bcd(value):
    if value >> 4 > 9 or value & 15 > 9:
        raise ValueError('invalid BCD')
    return (value >> 4)*10 + (value & 15)

def rtc_read(bus):
    before = bus.readfrom_mem(0x68, 0x0f, 1)
    r = bus.readfrom_mem(0x68, 0, 7)
    after = bus.readfrom_mem(0x68, 0x0f, 1)
    if len(before)!=1 or len(after)!=1 or len(r)!=7:
        raise OSError('short RTC read')
    if r[0]&0x80 or r[1]&0x80 or r[2]&0x80 or r[4]&0xc0 or r[5]&0x60:
        raise ValueError('reserved RTC bits')
    if r[2]&0x40:
        h=bcd(r[2]&0x1f)
        if not 1<=h<=12: raise ValueError('12 hour range')
        h=h%12 + (12 if r[2]&0x20 else 0)
    else:
        h=bcd(r[2]&0x3f)
    stamp='%04d-%02d-%02dT%02d:%02d:%02dZ'%(2000+100*bool(r[5]&0x80)+bcd(r[6]),bcd(r[5]&0x1f),bcd(r[4]),h,bcd(r[1]),bcd(r[0]))
    calendar(stamp)
    return stamp, bool((before[0]|after[0])&0x80)
