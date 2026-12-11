import struct
import binascii
from .layout import PENDING, COMMITTED

def crc32(data):
    return binascii.crc32(data)&0xffffffff

def validate_id(journal_id):
    if type(journal_id) is not bytes or len(journal_id)!=16 or journal_id==bytes(16): raise ValueError('journal ID')

def encode_descriptor(journal_id, marker=COMMITTED):
    validate_id(journal_id)
    if marker not in (PENDING,COMMITTED): raise ValueError('marker')
    prefix=struct.pack('>4sB16sHH',b'JNL3',1,journal_id,64,488)
    pad=bytes(226)
    return prefix+struct.pack('>I',crc32(prefix+pad))+pad+bytes((marker,))

def decode_descriptor(data, expected_marker=COMMITTED):
    if expected_marker not in (PENDING,COMMITTED) or len(data)!=256 or data[255]!=expected_marker: raise ValueError('descriptor size or marker')
    magic,v,jid,size,count=struct.unpack('>4sB16sHH',data[:25])
    if (magic,v,size,count)!=(b'JNL3',1,64,488): raise ValueError('descriptor format')
    validate_id(jid)
    if data[29:255]!=bytes(226) or struct.unpack('>I',data[25:29])[0]!=crc32(data[:25]+data[29:255]): raise ValueError('descriptor integrity')
    return jid
