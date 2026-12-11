"""Private inherited byte pipes between each scoring lane and the same Rust pool."""
from multiprocessing.reduction import DupHandle
import _winapi
import msvcrt
import os
from queue import Empty, Queue
import shutil
import subprocess
from threading import Thread
from time import monotonic, sleep

from pipeline import j, p, REPO
from monitoring import affinity_mask
from stability_entry import output, save
from pool_bridge import LIMIT, PoolNative, qpc


class DirectPool:
    def __init__(self, exe, work, executors, slots, lanes, *, migrate=False, shadow=False):
        work.mkdir()
        for name in ("capacity.json","capacity.bin"):
            shutil.copyfile(p.native.W/name,work/name)
        self.stderr=(work/"stderr.log").open("xb",buffering=0)
        self.peers=[]
        inherited=[]
        declarations=[]
        try:
            for _ in range(lanes):
                native_read,host_write=os.pipe()
                host_read,native_write=os.pipe()
                inherited.extend((native_read,native_write))
                self.peers.append((host_read,host_write))
                a,b=(msvcrt.get_osfhandle(fd) for fd in (native_read,native_write))
                declarations.append(f"{a}:{b}")
            handles=[msvcrt.get_osfhandle(fd) for fd in inherited]
            for handle in handles:
                os.set_handle_inheritable(handle,True)
            startup=subprocess.STARTUPINFO(lpAttributeList={"handle_list":handles})
            env=dict(os.environ, REP6B_OUTSIDE=str(p.native.OUTSIDE))
            if migrate:
                env["TP4_FORCE_MIGRATION"]="1"
            if shadow:
                env["TP2_SHADOW"]="1"
                env["TP2_DIFF_DIR"]=str(work)
            self.proc=subprocess.Popen([exe,"pool",REPO/"experiments",work,str(executors),str(slots),",".join(declarations)],
                stdout=subprocess.PIPE,stderr=self.stderr,cwd=REPO,env=env,startupinfo=startup,close_fds=True,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self.mask=affinity_mask(self.proc._handle)
        except BaseException:
            for pair in self.peers:
                for fd in pair:
                    os.close(fd)
            self.stderr.close()
            raise
        finally:
            for fd in inherited:
                os.close(fd)

    def specs(self):
        return [(DupHandle(msvcrt.get_osfhandle(r),_winapi.FILE_GENERIC_READ),
                 DupHandle(msvcrt.get_osfhandle(w),_winapi.FILE_GENERIC_WRITE),lane,self.proc.pid,self.mask)
                for lane,(r,w) in enumerate(self.peers)]

    def close(self):
        for pair in self.peers:
            for fd in pair:
                os.close(fd)
        try:
            raw,_=self.proc.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            raw,_=self.proc.communicate()
        header,_,body=raw.partition(b"\n")
        clean=self.proc.returncode==0 and header.startswith(b"Z 0 0 ") and int(header.split()[-1])==len(body)
        receipt=dict(exit=self.proc.returncode,summary=j.loads(body) if clean else None,
                     pipe="direct private lane endpoints",error=None if clean else raw.decode(errors="replace"),
                     broker_errors=[],active_handlers=0)
        save(output()/"pool-control.json",receipt)
        self.stderr.close()
        return receipt


class Port:
    def __init__(self,reader,writer,lane):
        read_handle=reader.detach()
        self.fd=msvcrt.open_osfhandle(read_handle,os.O_RDONLY|os.O_BINARY)
        self.handle=read_handle
        self.writer=os.fdopen(msvcrt.open_osfhandle(writer.detach(),os.O_WRONLY|os.O_BINARY),"wb")
        self.lane=lane
        self.counter=0
        self.ident=0
        self.sequence=0
        self.next=None
        self.buffer=bytearray()

    def send_bytes(self,raw):
        if not raw:
            self.writer.close()
            return
        if self.ident:
            kind,sequence="R",self.sequence
            assert sequence>0
        else:
            self.counter+=1
            self.ident=64*self.counter+self.lane+1
            kind,sequence="S",0
        self.writer.write(f"{kind} {self.ident} {sequence} {len(raw)}\n".encode("ascii"))
        self.writer.write(raw)
        self.writer.flush()

    def poll(self,timeout):
        deadline=monotonic()+timeout
        header=None
        while True:
            if header is None:
                ending=self.buffer.find(b"\n",0,129)
                if ending>=0:
                    kind,ident,sequence,length=self.buffer[:ending].split()
                    ident,sequence,length=int(ident),int(sequence),int(length)
                    if ident!=self.ident or not 0<=length<=LIMIT:
                        raise ValueError("native direct frame has a foreign identity or invalid length")
                    header=(kind,sequence,ending+1,length)
                elif len(self.buffer)>128:
                    raise ValueError("invalid native direct header")
            if header is not None:
                kind,sequence,begin,length=header
                if len(self.buffer)>=begin+length:
                    if kind==b"D" and sequence==0:
                        self.ident=self.sequence=0
                    elif kind==b"Q" and sequence==self.sequence+1:
                        self.sequence=sequence
                    else:
                        raise ValueError("native direct reply order changed")
                    self.next=kind+bytes(self.buffer[begin:begin+length])
                    del self.buffer[:begin+length]
                    return True
            available=_winapi.PeekNamedPipe(self.handle)[0]
            if available:
                added=os.read(self.fd,min(available,128*1024))
                if not added:
                    raise EOFError("closed native direct pipe")
                self.buffer.extend(added)
            elif monotonic()>=deadline:
                return False
            else:
                sleep(.0005)

    def recv_bytes(self,limit):
        packet,self.next=self.next,None
        if packet is None or len(packet)>limit:
            raise ValueError("native direct body not available")
        return packet

    def close(self):
        self.writer.close()
        os.close(self.fd)


class DirectNative(PoolNative):
    def __init__(self,spec,blocking=False):
        r,w,lane,self.pid,self.mask=spec
        transport=BlockingPort if blocking else Port
        self.conn=transport(r,w,lane)
        self.metrics=None


class BlockingPort(Port):
    """One bounded reader removes readiness polling from the inference hot path."""
    def __init__(self,reader,writer,lane):
        super().__init__(reader,writer,lane)
        self.trace = bool(os.environ.get("TP6_TRACE"))
        self.arrival = 0
        self.ready=Queue(maxsize=1)
        self.reader=Thread(target=self.read_loop,daemon=True)
        self.reader.start()

    def read_loop(self):
        try:
            with os.fdopen(self.fd,"rb") as stream:
                while line:=stream.readline(129):
                    if not line.endswith(b"\n") or len(line)>128:
                        raise EOFError("truncated native direct header")
                    kind, ident, sequence, size=line.split()
                    size=int(size)
                    if not 0<=size<=LIMIT:
                        raise ValueError("native direct packet length")
                    payload=stream.read(size)
                    if len(payload)!=size:
                        raise EOFError("truncated native direct packet")
                    arrived = qpc() if self.trace and kind == b"Q" else 0
                    self.ready.put((kind,int(ident),int(sequence),payload,arrived))
        except Exception as error:
            self.ready.put(error)
        else:
            self.ready.put(EOFError("native direct pipe closed"))

    def poll(self,timeout):
        try:
            packet=self.ready.get(timeout=timeout)
        except Empty:
            return False
        if isinstance(packet,Exception):
            raise packet
        kind,ident,sequence,payload,self.arrival=packet
        if ident!=self.ident:
            raise ValueError("native direct response belongs to another battle")
        if kind==b"D" and sequence==0:
            self.ident=self.sequence=0
        elif kind==b"Q" and sequence==self.sequence+1:
            self.sequence=sequence
        else:
            raise ValueError("native direct response is out of sequence")
        self.next=kind+payload
        return True

    def close(self):
        # The reader owns the read fd. After the pool sees all lane EOFs, its
        # writer closes and releases this daemon reader without a cross-thread lock.
        self.writer.close()
