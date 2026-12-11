"""Address validation only; no storage access."""
FRAM_SIZE=32768
DESCRIPTOR_ADDRESS=0x500
DESCRIPTOR_SIZE=256
SLOT_START=0x600
SLOT_SIZE=64
SLOT_COUNT=488
EMPTY=0xff
PENDING=0x7f
COMMITTED=0x3f

def slot_address(index):
    if type(index) is not int or not 0<=index<SLOT_COUNT: raise ValueError('slot index')
    return SLOT_START+index*SLOT_SIZE

def validate_write(address,length):
    if type(address) is not int or type(length) is not int or length<=0 or address<DESCRIPTOR_ADDRESS or address+length>FRAM_SIZE: raise ValueError('write bounds')
