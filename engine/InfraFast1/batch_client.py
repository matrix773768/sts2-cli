"""Length-framed messages on private inherited Windows pipes. One outstanding menu per lane."""
import struct
import time

import numpy as np

HEADER = struct.Struct('<5I')


def compact(table, indices):
    idx = indices.numpy()
    used, inverse = np.unique(np.append(np.int32(0), idx.ravel()), return_inverse=True)
    return table.numpy()[used], inverse[1:].astype('<i4').reshape(idx.shape)


def packet(serial, table, idx, groups):
    assert table.shape[1]==16 and table.dtype==np.float32 and idx.dtype==np.int32
    return HEADER.pack(serial,len(table),*idx.shape,groups) + table.tobytes() + idx.tobytes()


def unpack(payload):
    serial,n,rows,width,groups = HEADER.unpack_from(payload)
    assert len(payload)==HEADER.size + 4*(n*16 + rows*width)
    table = np.frombuffer(payload,'<f4',n*16,HEADER.size).reshape(n,16)
    idx = np.frombuffer(payload,'<i4',rows*width,HEADER.size+n*64).reshape(rows,width)
    return serial,table,idx,groups


class Client:
    def __init__(self, connection):
        self.conn = connection
        self.serial = 0
        self.calls = []

    def forward(self, table, idx, groups, reference=None):
        started = time.perf_counter_ns()
        self.serial += 1
        payload = packet(self.serial,table,idx,groups)
        self.conn.send_bytes(payload)
        result = self.conn.recv_bytes()
        serial, = struct.unpack_from('<I',result)
        assert serial==self.serial and len(result)==4+4*len(idx)
        pred = np.frombuffer(result,'<f4',offset=4)
        self.calls.append(dict(ns=time.perf_counter_ns()-started,bytes=len(payload)+len(result),
                               max_abs=0 if reference is None else float(max(abs(pred-reference)))))
        return pred

    def close(self):
        self.conn.send_bytes(b'')
        self.conn.close()
