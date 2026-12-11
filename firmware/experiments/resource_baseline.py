"""Experiment 3A: report hardware and managed heap; never set the RTC."""
import gc
import sys
import os
import machine


def bcd(value: int) -> int:
    """Decode a BCD byte, rejecting invalid digits."""
    if value & 15 > 9 or value >> 4 > 9:
        raise ValueError('Invalid BCD')
    return (value >> 4) * 10 + (value & 15)


def main() -> None:
    gc.collect()
    free, allocated = gc.mem_free(), gc.mem_alloc()
    print('Firmware:', sys.version)
    print('Platform:', os.uname())
    print('Reset cause (raw):', machine.reset_cause())
    print('Managed heap free bytes:', free)
    print('Managed heap allocated bytes:', allocated)
    i2c = machine.I2C(0, sda=machine.Pin(21), scl=machine.Pin(22), freq=100_000)
    devices = i2c.scan()
    print('I2C addresses:', [hex(a) for a in devices])
    if not all(a in devices for a in (0x50, 0x57, 0x68)):
        raise RuntimeError('Expected I2C address missing')
    before = i2c.readfrom_mem(0x68, 0x0f, 1)[0]
    raw = i2c.readfrom_mem(0x68, 0, 7)
    after = i2c.readfrom_mem(0x68, 0x0f, 1)[0]
    print('RTC raw registers:', raw.hex())
    print('RTC status before/after:', hex(before), hex(after))
    print('RTC oscillator-stop flag:', bool((before | after) & 0x80))
    if raw[2] & 0x40:
        raise ValueError('Unexpected RTC 12-hour mode')
    y = 2000 + bcd(raw[6]) + (100 if raw[5] & 0x80 else 0)
    m, d = bcd(raw[5] & 31), bcd(raw[4] & 63)
    h, minute, s = bcd(raw[2] & 63), bcd(raw[1] & 127), bcd(raw[0] & 127)
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    days = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if not (1 <= m <= 12 and 1 <= d <= days[m-1] and h < 24 and minute < 60 and s < 60):
        raise ValueError('RTC fields out of range')
    print('RTC reported UTC (not independently verified): %04d-%02d-%02dT%02d:%02d:%02dZ' % (y,m,d,h,minute,s))
    gc.collect()
    print('Managed heap free after diagnostics:', gc.mem_free())
    print('RESOURCE_END')


main()
