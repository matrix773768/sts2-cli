"""Multiplex a bounded set of state generations on one inherited Rust route."""
import msvcrt
import os
from queue import Queue
from threading import Thread
from time import perf_counter_ns

from pool_bridge import LIMIT


class Wire:
    def __init__(self, spec, quota):
        reader, writer, self.lane, self.pid, self.mask=spec
        self.incoming=Queue(maxsize=quota+1)
        self.reader=os.fdopen(msvcrt.open_osfhandle(reader.detach(),os.O_RDONLY|os.O_BINARY),"rb")
        self.writer=os.fdopen(msvcrt.open_osfhandle(writer.detach(),os.O_WRONLY|os.O_BINARY),"wb")
        self.sequence=0
        self.thread=Thread(target=self._listen,name="unified-pipe",daemon=True)
        self.thread.start()

    def _listen(self):
        try:
            with self.reader as stream:
                while line:=stream.readline(129):
                    if len(line)>128 or not line.endswith(b"\n"):
                        raise EOFError("invalid pipe header")
                    kind,identity,sequence,size=line.split()
                    identity,sequence,size=int(identity),int(sequence),int(size)
                    if not 0<=size<=LIMIT or kind not in (b"Q",b"D",b"X"):
                        raise ValueError("invalid pipe frame")
                    body=stream.read(size)
                    if len(body)!=size:
                        raise EOFError("native pipe frame truncated")
                    self.incoming.put((kind,identity,sequence,body,perf_counter_ns()))
        except Exception as error:
            self.incoming.put(error)
        else:
            self.incoming.put(EOFError("native pipe closed"))

    def send(self, kind, identity, sequence, payload=b""):
        if len(payload)>LIMIT:
            raise ValueError("native pipe frame too large")
        self.writer.write(f"{kind} {identity} {sequence} {len(payload)}\n".encode("ascii"))
        self.writer.write(payload)
        self.writer.flush()

    def next_identity(self):
        self.sequence+=1
        return 64*self.sequence+self.lane+1

    def close(self):
        self.writer.close()


class Slots:
    """Wire numbers never repeat, even when the corresponding local slot is recycled."""
    def __init__(self, quota):
        self.free=list(reversed(range(quota)))
        self.generation=[0]*quota
        self.live={}

    def add(self, identity, task):
        if identity in self.live or not self.free:
            raise ValueError("invalid or full task admission")
        slot=self.free.pop()
        self.generation[slot]+=1
        binding=(slot,self.generation[slot])
        self.live[identity]=(binding,task)
        return binding

    def match(self, identity, sequence, kind):
        if identity not in self.live:
            raise ValueError("response for an expired or unknown battle")
        (slot,generation),task=self.live[identity]
        if generation!=self.generation[slot]:
            raise ValueError("response for an expired slot generation")
        if kind==b"Q" and sequence==task.sequence+1:
            task.sequence=sequence
        elif kind not in (b"D",b"X") or sequence!=0:
            raise ValueError("response sequence does not match the battle")
        return task

    def release(self, identity):
        (slot,_),task=self.live.pop(identity)
        self.free.append(slot)
        return task
