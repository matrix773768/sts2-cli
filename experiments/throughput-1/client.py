"""Measure the current file RPC and the isolated framed proof transport."""
from hashlib import sha256
import ctypes
import os
import struct
import subprocess
from time import perf_counter_ns as clock, thread_time_ns

from tp1_entry import REPO
from chance_runtime import Proof
from native22 import p


VERSION = "throughput-1/full/v1"
MAX_FRAME = 32 << 20
JSON = p.orjson


class ProofTransportError(RuntimeError):
    pass


def exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ProofTransportError(f"truncated proof response ({len(data)}/{size})")
    return data


def request(jobs, compact=False, window=0):
    if compact:
        query = jobs[0]["outer_query"]
        if any(j["outer_query"] != query for j in jobs):
            raise ValueError("compact request needs a common query")
        jobs = [{k: v for k, v in row.items() if k != "outer_query"} for row in jobs]
    else:
        query = None
    return JSON.dumps(dict(version=VERSION, compact=compact, window=window, jobs=jobs, query=query),
                      option=JSON.OPT_SORT_KEYS)


def request_frame(payload):
    if not 0 < len(payload) <= MAX_FRAME:
        raise ValueError("proof request size outside bound")
    request_id = sha256(payload).digest()
    return request_id, struct.pack("<I", len(payload)) + request_id + payload


def response(stream, request_id, meters):
    start = clock()
    header = exact(stream, 68)
    meters["response_wait_ns"] = clock() - start
    length, = struct.unpack_from("<I", header)
    if not 4 <= length <= MAX_FRAME or header[4:36] != request_id:
        raise ProofTransportError("invalid proof response length or request identity")
    start = clock()
    raw = exact(stream, length)
    trailer = exact(stream, 24)
    meters["response_read_ns"] = clock() - start
    meters["response_pipe_bytes"] = 92 + length
    start = clock()
    if sha256(raw).digest() != header[36:68]:
        raise ProofTransportError("proof response digest mismatch")
    meters["response_hash_ns"] = clock() - start
    meters["response_sha256"] = header[36:68].hex()
    start = clock()
    n, = struct.unpack_from("<I", raw)
    if not 0 < n < length - 4:
        raise ProofTransportError("invalid proof metadata length")
    version, shared, native = JSON.loads(raw[4:4+n])
    if version != VERSION:
        raise ProofTransportError("wrong proof protocol version")
    rows = JSON.loads(memoryview(raw)[4+n:])
    meters["result_parse_ns"] = clock() - start
    start = clock()
    if shared is not None:
        root, indices = shared
        if not isinstance(root, dict) or len(set(indices)) != len(indices):
            raise ProofTransportError("invalid shared proof roots")
        for i in indices:
            if type(i) is not int or not 0 <= i < len(rows) or "outer_root" in rows[i]:
                raise ProofTransportError("invalid shared proof root index")
            rows[i]["outer_root"] = root
    meters["result_expand_ns"] = clock() - start
    hashed, sent, cpu = struct.unpack("<QQQ", trailer)
    native["wire"].update(response_hash_ns=hashed, send_ns=sent, process_cpu_ns=cpu)
    return rows, native


class Client(Proof):
    def __init__(self, binary, mode="worker"):
        super().__init__(binary, False)
        self.mode = mode
        self.compact = False
        self.window = 0
        self.profile = True
        self.receipts = []

    def start(self):
        if self.proc is not None:
            if self.proc.poll() is not None:
                raise ProofTransportError("proof worker already exited")
            return
        self.proc = subprocess.Popen(
            [self.exe, self.mode, REPO / "experiments", self.work], cwd=REPO,
            env=dict(os.environ, REP6B_OUTSIDE=str(p.native.OUTSIDE)), stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=self.err, creationflags=subprocess.CREATE_NO_WINDOW,
        )

    def file_exchange(self, prepared, meters):
        start = clock()
        raw = JSON.dumps(prepared)
        meters["request_serialize_ns"] = clock() - start
        meters["request_file_bytes"] = len(raw)
        start = clock()
        (self.work / "jobs.json").write_bytes(raw)
        meters["request_file_write_ns"] = clock() - start
        meters["command_send_ns"] = self.send(b"run\n")
        start = clock()
        if self.proc.stdout.readline().strip() != b"done":
            raise ProofTransportError("proof worker closed before completing file request")
        meters["response_wait_ns"] = clock() - start
        if self.mode == "tp1-file":
            sent, cpu = struct.unpack("<QQ", exact(self.proc.stdout, 16))
        start = clock()
        raw = (self.work / "episodes.json").read_bytes()
        meters["result_file_read_ns"] = clock() - start
        meters["result_file_bytes"] = len(raw)
        start = clock()
        rows = JSON.loads(raw)
        meters["result_parse_ns"] = clock() - start
        start = clock()
        native = JSON.loads((self.work / "perf21.json").read_bytes()) if self.profile else {}
        meters["meter_read_parse_ns"] = clock() - start
        if self.mode == "tp1-file":
            native["wire"].update(send_ns=sent, process_cpu_ns=cpu)
        return rows, native

    def send(self, raw):
        start = clock()
        self.proc.stdin.write(raw)
        self.proc.stdin.flush()
        return clock() - start

    def memory(self):
        if self.proc is None or self.proc.poll() is not None:
            return None

        class Counters(ctypes.Structure):
            _fields_ = [("length", ctypes.c_uint32), ("faults", ctypes.c_uint32),
                        ("values", ctypes.c_size_t * 9)]

        counters = Counters()
        counters.length = ctypes.sizeof(counters)
        query = ctypes.WinDLL("psapi").GetProcessMemoryInfo
        query.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_uint32]
        if query(int(self.proc._handle), ctypes.byref(counters), counters.length):
            return dict(peak_working_set_bytes=counters.values[0], working_set_bytes=counters.values[1],
                        private_bytes=counters.values[8])
        return None

    def pipe_exchange(self, prepared, meters):
        start = clock()
        raw = request(prepared, self.compact, self.window)
        meters["request_serialize_ns"] = clock() - start
        start = clock()
        request_id, frame = request_frame(raw)
        meters["request_hash_frame_ns"] = clock() - start
        meters["request_pipe_bytes"] = len(frame)
        meters["request_id"] = request_id.hex()
        meters["command_send_ns"] = self.send(frame)
        return response(self.proc.stdout, request_id, meters)

    def check(self, jobs):
        if not jobs:
            return []
        wall0, cpu0 = clock(), thread_time_ns()
        start = clock()
        prepared = [job | {"perf21_cache": True, "perf21_profile": self.profile} for job in jobs]
        meters = dict(request_prepare_ns=clock()-start, jobs=len(jobs))
        start = clock()
        self.start()
        meters["process_launch_ns"] = clock() - start
        if self.mode == "tp1-pipe":
            rows, native = self.pipe_exchange(prepared, meters)
        else:
            rows, native = self.file_exchange(prepared, meters)
        if not isinstance(rows, list) or len(rows) != len(jobs):
            raise ProofTransportError("proof response row count mismatch")
        meters["roundtrip_ns"] = clock() - wall0
        meters["host_thread_cpu_ns"] = thread_time_ns() - cpu0
        self.receipts.append(dict(host=meters, **native))
        return rows
