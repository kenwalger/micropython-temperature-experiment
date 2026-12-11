import struct
from .layout import EMPTY,PENDING,COMMITTED
from .descriptor import crc32,validate_id
from .codec import decode_observation,decode_diagnostic

def decode_payload(kind,payload):
    if kind==1: return decode_observation(payload)
    if kind==2: return decode_diagnostic(payload)
    raise ValueError('record type')

def encode_record(journal_id,sequence,kind,payload,marker=PENDING):
    validate_id(journal_id)
    if type(sequence) is not int or not 1<=sequence<=0xffffffff: raise ValueError('sequence')
    if type(kind) is not int or type(payload) is not bytes or marker not in (PENDING,COMMITTED): raise ValueError('record arguments')
    decode_payload(kind,payload)
    body=struct.pack('>4sBBIH',b'OBS3',1,kind,sequence,len(payload))+payload+bytes(47-len(payload))
    return body+struct.pack('>I',crc32(journal_id+body))+bytes((marker,))

def decode_body(journal_id,data):
    validate_id(journal_id)
    if len(data)!=64: raise ValueError('slot size')
    magic,v,kind,seq,n=struct.unpack('>4sBBIH',data[:12])
    if magic!=b'OBS3' or v!=1 or seq==0 or n>47: raise ValueError('header')
    if struct.unpack('>I',data[59:63])[0]!=crc32(journal_id+data[:59]): raise ValueError('CRC')
    if data[12+n:59]!=bytes(47-n): raise ValueError('padding')
    return {'sequence':seq,'type':kind,'payload':decode_payload(kind,data[12:12+n])}

def classify(journal_id,data):
    """None denotes a failed read supplied by caller, not a storage operation."""
    validate_id(journal_id)
    if data is None or len(data)!=64: return {'state':'UNREADABLE'}
    if data==b'\xff'*64: return {'state':'EMPTY'}
    marker=data[63]
    if marker not in (PENDING,COMMITTED): return {'state':'UNKNOWN'}
    try:
        decoded=decode_body(journal_id,data)
    except ValueError as exc:
        return {'state':'PENDING' if marker==PENDING else 'COMMITTED_INVALID','body_valid':False,'reason':str(exc)}
    return {'state':'PENDING' if marker==PENDING else 'COMMITTED_VALID','body_valid':True,'record':decoded}
