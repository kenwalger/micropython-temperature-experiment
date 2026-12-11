def device_main():
    import machine, onewire, ds18x20, time, json
    sensor = ds18x20.DS18X20(onewire.OneWire(machine.Pin(4)))
    bus = machine.I2C(0,sda=machine.Pin(21),scl=machine.Pin(22),freq=100000)
    print('ACQ_BEGIN')
    print('ACQ_RESULT '+json.dumps(acquire(sensor,lambda:rtc_read(bus),time.sleep_ms)))
    print('ACQ_END')
