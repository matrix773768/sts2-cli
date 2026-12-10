"""Read-only Windows counters. Frequency policy, cycles and residency remain distinct."""
import ctypes as c
from ctypes import wintypes as w
import os
import shutil
import struct
import subprocess
import time


def api(library, name, result, *args):
    method = getattr(library, name)
    method.restype, method.argtypes = result, args
    return method


K = c.WinDLL("kernel32", use_last_error=True)
N = c.WinDLL("ntdll")
P = c.WinDLL("powrprof")
current = api(K,"GetCurrentProcess",w.HANDLE)
process_times = api(K,"GetProcessTimes",w.BOOL,w.HANDLE,*([c.POINTER(c.c_uint64)]*4))
process_cycles = api(K,"QueryProcessCycleTime",w.BOOL,w.HANDLE,c.POINTER(c.c_uint64))
affinity = api(K,"GetProcessAffinityMask",w.BOOL,w.HANDLE,c.POINTER(c.c_size_t),c.POINTER(c.c_size_t))
set_affinity = api(K,"SetProcessAffinityMask",w.BOOL,w.HANDLE,c.c_size_t)
open_process = api(K,"OpenProcess",w.HANDLE,w.DWORD,w.BOOL,w.DWORD)
close = api(K,"CloseHandle",w.BOOL,w.HANDLE)


def own_account(handle=None):
    handle = current() if handle is None else int(handle)
    stamps = [c.c_uint64() for _ in range(4)]
    valid = process_times(handle,*(c.byref(x) for x in stamps))
    cycles = c.c_uint64()
    return ((stamps[2].value+stamps[3].value)*100 if valid else None,
            cycles.value if process_cycles(handle,c.byref(cycles)) else None)


def affinity_mask(handle=None):
    mask, system = c.c_size_t(), c.c_size_t()
    if affinity(current() if handle is None else int(handle),c.byref(mask),c.byref(system)):
        return mask.value
    return None


def topology():
    topology_api = api(K,"GetLogicalProcessorInformationEx",w.BOOL,c.c_int,c.c_void_p,c.POINTER(w.DWORD))
    size = w.DWORD()
    topology_api(0,None,c.byref(size))
    if not size.value:
        return []
    buf = c.create_string_buffer(size.value)
    if not topology_api(0,buf,c.byref(size)):
        return []
    data = buf.raw[:size.value]
    index = 0
    rows = []
    while index<len(data):
        relation, length = struct.unpack_from("<II",data,index)
        if length<32 or index+length>len(data) or relation!=0:
            return []
        efficiency = data[index+9]
        groups, = struct.unpack_from("<H",data,index+30)
        cores = [struct.unpack_from("<QH",data,index+32+16*i) for i in range(groups)]
        rows.append(dict(efficiency_class=efficiency, masks=cores))
        index += length
    return rows


def pin_lane(kind):
    initial = affinity_mask()
    if kind == "default":
        return initial
    if isinstance(kind,int):
        assert initial and kind>0 and kind.bit_count()==1 and initial&kind==kind
        if not set_affinity(current(),kind) or affinity_mask()!=kind:
            raise c.WinError(c.get_last_error())
        return kind
    cores = topology()
    classes = sorted({x["efficiency_class"] for x in cores})
    assert len(classes)>1 and initial
    desired = classes[-1] if kind == "p" else classes[0]
    chosen = [m & initial for core in cores if core["efficiency_class"]==desired
              for m,g in core["masks"] if g==0 and m & initial]
    assert chosen, (kind, cores, initial)
    mask = chosen[0] & -chosen[0]
    if not set_affinity(current(),mask) or affinity_mask()!=mask:
        raise c.WinError(c.get_last_error())
    return mask


class Proc(c.Structure):
    _fields_ = [("size",w.DWORD),("use",w.DWORD),("pid",w.DWORD),("heap",c.c_size_t),("module",w.DWORD),
                ("threads",w.DWORD),("parent",w.DWORD),("base",w.LONG),("flags",w.DWORD),("name",w.WCHAR*260)]


class IO(c.Structure):
    _fields_ = [("counts",c.c_uint64*6)]


class Thread(c.Structure):
    _fields_=[("size",w.DWORD),("use",w.DWORD),("tid",w.DWORD),("owner",w.DWORD),
              ("base",w.LONG),("delta",w.LONG),("flags",w.DWORD)]


def thread_accounts(pids):
    # Endpoint samples on owned benchmark processes only. A thread that terminates
    # between endpoints is represented in process CPU, but not matched here.
    snapshot=api(K,"CreateToolhelp32Snapshot",w.HANDLE,w.DWORD,w.DWORD)(4,0)
    if not snapshot or snapshot==c.c_void_p(-1).value:
        return {}
    query=api(K,"OpenThread",w.HANDLE,w.DWORD,w.BOOL,w.DWORD)
    times=api(K,"GetThreadTimes",w.BOOL,w.HANDLE,*([c.POINTER(c.c_uint64)]*4))
    first=api(K,"Thread32First",w.BOOL,w.HANDLE,c.POINTER(Thread))
    step=api(K,"Thread32Next",w.BOOL,w.HANDLE,c.POINTER(Thread))
    info=Thread()
    info.size=c.sizeof(info)
    result={role:{} for role in pids.values()}
    try:
        more=first(snapshot,c.byref(info))
        while more:
            if info.owner in pids:
                handle=query(0x0800,False,info.tid)
                if handle:
                    try:
                        stamps=[c.c_uint64() for _ in range(4)]
                        if times(handle,*(c.byref(x) for x in stamps)):
                            result[pids[info.owner]][(info.tid,stamps[0].value)]=(stamps[2].value+stamps[3].value)*100
                    finally:
                        close(handle)
            more=step(snapshot,c.byref(info))
    finally:
        close(snapshot)
    return result


def visible_processes():
    snapshot = api(K,"CreateToolhelp32Snapshot",w.HANDLE,w.DWORD,w.DWORD)(2,0)
    if not snapshot or snapshot == c.c_void_p(-1).value:
        return []
    first = api(K,"Process32FirstW",w.BOOL,w.HANDLE,c.POINTER(Proc))
    step = api(K,"Process32NextW",w.BOOL,w.HANDLE,c.POINTER(Proc))
    counter = api(K,"GetProcessIoCounters",w.BOOL,w.HANDLE,c.POINTER(IO))
    rows = []
    data = Proc()
    data.size = c.sizeof(data)
    try:
        ok = first(snapshot,c.byref(data))
        while ok:
            handle = open_process(0x1000,False,data.pid) if data.pid else None
            user_cpu, iobytes = None, None
            if handle:
                try:
                    user_cpu,_ = own_account(handle)
                    io = IO()
                    if counter(handle,c.byref(io)):
                        iobytes = list(io.counts[3:5])
                finally:
                    close(handle)
            rows.append(dict(pid=data.pid,parent=data.parent,name=data.name,threads=data.threads,cpu_ns=user_cpu,io=iobytes))
            ok = step(snapshot,c.byref(data))
    finally:
        close(snapshot)
    return rows


class PowerStatus(c.Structure):
    _fields_=[("ac",c.c_ubyte),("flags",c.c_ubyte),("percent",c.c_ubyte),("saver",c.c_ubyte),
              ("remaining",w.DWORD),("duration",w.DWORD)]


class Mem(c.Structure):
    _fields_=[("size",w.DWORD),("load",w.DWORD),("total",c.c_uint64),("free",c.c_uint64),
              ("commit_limit",c.c_uint64),("commit_free",c.c_uint64),("virtual",c.c_uint64),
              ("virtual_free",c.c_uint64),("extended",c.c_uint64)]


class CPU(c.Structure):
    _fields_=[("idle",c.c_int64),("kernel",c.c_int64),("user",c.c_int64),("dpc",c.c_int64),
              ("interrupt",c.c_int64),("count",w.DWORD)]


class Formatted(c.Structure):
    _fields_=[("status",w.DWORD),("value",c.c_double)]


class Pdh:
    PATHS = {"processor_performance":r"\Processor Information(_Total)\% Processor Performance",
             "pages_input_per_s":r"\Memory\Pages Input/sec",
             "page_reads_per_s":r"\Memory\Page Reads/sec",
             "disk_reads_per_s":r"\PhysicalDisk(_Total)\Disk Read Bytes/sec",
             "disk_writes_per_s":r"\PhysicalDisk(_Total)\Disk Write Bytes/sec"}

    def __init__(self):
        dll = c.WinDLL("pdh")
        self.query = w.HANDLE()
        self.open = api(dll,"PdhOpenQueryW",w.LONG,w.LPCWSTR,c.c_size_t,c.POINTER(w.HANDLE))
        self.add = api(dll,"PdhAddEnglishCounterW",w.LONG,w.HANDLE,w.LPCWSTR,c.c_size_t,c.POINTER(w.HANDLE))
        self.collect = api(dll,"PdhCollectQueryData",w.LONG,w.HANDLE)
        self.format = api(dll,"PdhGetFormattedCounterValue",w.LONG,w.HANDLE,w.DWORD,c.c_void_p,c.POINTER(Formatted))
        self.finish = api(dll,"PdhCloseQuery",w.LONG,w.HANDLE)
        self.handles = {}
        self.status = {}
        status = self.open(None,0,c.byref(self.query))
        if status:
            self.status["query"] = hex(status & 0xffffffff)
            return
        for name,path in self.PATHS.items():
            handle = w.HANDLE()
            result = self.add(self.query,path,0,c.byref(handle))
            self.status[name] = hex(result & 0xffffffff)
            if result==0:
                self.handles[name] = handle
        self.collect(self.query)

    def sample(self):
        if not self.handles or self.collect(self.query):
            return {}
        out = {}
        for name,handle in self.handles.items():
            value = Formatted()
            if self.format(handle,0x200,None,c.byref(value))==0 and value.status in (0,1):
                out[name] = value.value
        return out

    def close(self):
        if self.query:
            self.finish(self.query)


class SystemMonitor:
    def __init__(self):
        self.pdh = Pdh()
        self.next_process = 0
        self.cpus = os.cpu_count()
        self.query_cpu = api(N,"NtQuerySystemInformation",c.c_long,c.c_int,c.c_void_p,w.ULONG,c.POINTER(w.ULONG))
        self.power = api(K,"GetSystemPowerStatus",w.BOOL,c.POINTER(PowerStatus))
        self.memory = api(K,"GlobalMemoryStatusEx",w.BOOL,c.POINTER(Mem))
        self.power_info = api(P,"CallNtPowerInformation",c.c_long,c.c_int,c.c_void_p,w.ULONG,c.c_void_p,w.ULONG)

        self.cpu_sets = api(K,"GetSystemCpuSetInformation",w.BOOL,c.c_void_p,w.ULONG,c.POINTER(w.ULONG),w.HANDLE,w.ULONG)
        length = w.ULONG()
        self.cpu_sets(None,0,c.byref(length),None,0)
        self.cpu_sets_buffer = c.create_string_buffer(length.value) if length.value else None

    def cpu_set_flags(self):
        length = w.ULONG()
        buffer = self.cpu_sets_buffer
        if buffer is None or not self.cpu_sets(buffer,len(buffer),c.byref(length),None,0):
            return None
        result = []
        offset = 0
        header = struct.Struct("<IIIHBBBBBB")
        while offset + header.size <= length.value:
            size, kind, _, group, cpu, _, _, _, efficiency, flags = header.unpack_from(buffer,offset)
            if size < header.size or offset + size > length.value:
                return None
            if kind == 0:
                result.append((group,cpu,efficiency,flags))
            offset += size
        return result if offset == length.value else None

    def inventory(self):
        result = subprocess.run(["powercfg.exe","/getactivescheme"],capture_output=True,check=False,timeout=10,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        return dict(plan_raw_hex=result.stdout.hex(), plan_return=result.returncode, logical_cpus=self.cpus,
                    topology=topology(), allowed_mask=affinity_mask(), pdh_status=self.pdh.status,
                    cpu_temperature=None, cpu_package_power=None, cpu_limit_reasons=None,
                    thread_residency_and_migration=None,
                    process_scope="Toolhelp visible processes; missing handles are kept as null")

    def sample(self):
        begin = time.perf_counter_ns()
        power, mem = PowerStatus(), Mem()
        mem.size = c.sizeof(mem)
        status = (CPU*self.cpus)()
        received = w.ULONG()
        valid = self.query_cpu(8,status,c.sizeof(status),c.byref(received))==0
        mhz = (c.c_uint32*(6*self.cpus))()
        perf = self.power_info(11,None,0,mhz,c.sizeof(mhz))==0
        value = dict(qpc=begin, free_bytes=shutil.disk_usage("C:/").free, pdh=self.pdh.sample(),
            per_cpu=[[s.idle,s.kernel,s.user,s.dpc,s.interrupt] for s in status] if valid else None,
            cpu_set_flags=self.cpu_set_flags(),
            reported_mhz=list(mhz[2::6]) if perf else None, maximum_mhz=list(mhz[1::6]) if perf else None,
            policy_limit_mhz=list(mhz[3::6]) if perf else None,
            power=dict(ac=power.ac,percent=power.percent,flags=power.flags,saver=power.saver) if self.power(c.byref(power)) else None,
            mem=dict(load=mem.load,total=mem.total,free=mem.free,commit_limit=mem.commit_limit,
                     commit_free=mem.commit_free) if self.memory(c.byref(mem)) else None)
        if time.monotonic() >= self.next_process:
            value["processes"] = visible_processes()
            self.next_process = time.monotonic()+12
        value["sampler_cost_ns"] = time.perf_counter_ns()-begin
        return value

    def close(self):
        self.pdh.close()
