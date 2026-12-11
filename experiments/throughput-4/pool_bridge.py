"""Route bounded native continuations to the frozen per-battle host controller."""
from collections import Counter
import ctypes
from multiprocessing import Pipe
import os
from queue import Queue, Empty
import shutil
import subprocess
from threading import Lock, Thread
from time import perf_counter_ns

from pipeline import j, p, REPO
from monitoring import affinity_mask, set_affinity, topology
from stability_entry import output, save

LIMIT = 16 * 1024 * 1024
WAIT_S = 120


def qpc():
    count = ctypes.c_int64()
    if not ctypes.windll.kernel32.QueryPerformanceCounter(ctypes.byref(count)):
        raise OSError("QueryPerformanceCounter")
    return count.value


def save_lifecycle(lane, seed, native, local):
    stamps = ("request_ready", "queued", "send_start", "host_received", "host_taken",
              "score_start", "score_end", "reply_start", "reply_received", "resume_queued", "resumed")
    result = []
    frequency = ctypes.c_int64()
    assert ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(frequency))
    for left, right in zip(native, local, strict=True):
        assert left["sequence"] == right["sequence"]
        row = left | right
        ticks = [row[key] for key in stamps]
        assert 0 < ticks[0] and ticks == sorted(ticks), row
        result.append(row)
    with (output() / f"tp6-lifecycle-{lane:02}.jsonl").open("ab") as stream:
        stream.write(j.dumps(dict(seed=seed, qpc_hz=frequency.value, requests=result), option=j.OPT_APPEND_NEWLINE))


def bind_performance(process):
    cores=topology()
    high=max(row["efficiency_class"] for row in cores)
    assert any(row["efficiency_class"]!=high for row in cores)
    mask=0
    for row in cores:
        if row["efficiency_class"]==high:
            bits,group=row["masks"][0]
            assert group==0 and len(row["masks"])==1
            mask |= bits
    mask &= affinity_mask(process._handle)
    assert mask and set_affinity(process._handle,mask) and affinity_mask(process._handle)==mask
    return mask


def exact(stream, count):
    data = stream.read(count)
    if len(data) != count:
        raise EOFError("truncated native pool frame")
    return data


class Engine:
    def __init__(self, exe, work, executors, slots, *, migrate=False, shadow=False):
        work.mkdir()
        for name in ("capacity.json", "capacity.bin"):
            shutil.copyfile(p.native.W / name, work / name)
        self.work = work
        self.stderr = (work / "stderr.log").open("xb", buffering=0)
        env = dict(os.environ, REP6B_OUTSIDE=str(p.native.OUTSIDE))
        if migrate:
            env["TP4_FORCE_MIGRATION"] = "1"
        if shadow:
            env["TP2_SHADOW"] = "1"
            env["TP2_DIFF_DIR"] = str(work)
        self.proc = subprocess.Popen([exe, "pool", REPO/"experiments", work, str(executors), str(slots)],
            cwd=REPO, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.stderr,
            creationflags=subprocess.CREATE_NO_WINDOW)
        self.clock = Counter()
        self.width = slots
        self.slots = {}
        self.lock = Lock()
        self.error = None
        self.done = None
        self.sent = 0
        self.reader = Thread(target=self.read, name="native-pool-reader", daemon=True)
        self.reader.start()

    def read(self):
        try:
            source = self.proc.stdout
            while True:
                line = source.readline(129)
                if not line.endswith(b"\n") or len(line) > 128:
                    raise EOFError("native pool exited or returned a truncated header")
                kind, ident, sequence, length = line.split()
                ident, sequence, length = int(ident), int(sequence), int(length)
                if not 0 <= length <= LIMIT:
                    raise ValueError("native pool returned an invalid frame length")
                raw = exact(source, length)
                if kind == b"Z" and ident == sequence == 0:
                    self.done = j.loads(raw)
                    return
                if kind == b"E":
                    raise RuntimeError(raw.decode("utf-8", "replace"))
                with self.lock:
                    if ident not in self.slots or kind not in (b"Q", b"D", b"X"):
                        raise ValueError("unrouted native pool frame")
                    self.clock[kind.decode()+"_bytes"] += len(raw)+len(line)
                    self.slots[ident].put_nowait((kind, sequence, raw))
        except Exception as error:
            self.error = error
            with self.lock:
                for queue in self.slots.values():
                    if queue.empty():
                        queue.put_nowait((b"E", 0, str(error).encode()))

    def write(self, kind, ident, sequence, body):
        if self.error is not None:
            raise RuntimeError("native collector failed") from self.error
        if len(body) > LIMIT:
            raise ValueError("native pool frame exceeds the length ceiling")
        header = f"{kind} {ident} {sequence} {len(body)}\n".encode("ascii")
        self.proc.stdin.write(header)
        self.proc.stdin.write(body)
        self.proc.stdin.flush()
        self.clock[kind+"_bytes"] += len(header)+len(body)

    def start(self, job):
        with self.lock:
            if len(self.slots) >= self.width:
                raise RuntimeError("native pool submission exceeded the negotiated bound")
            self.sent += 1
            ident = self.sent
            queue = self.slots[ident] = Queue(maxsize=1)
            self.clock["peak_active"] = max(self.clock["peak_active"],len(self.slots))
            self.write("S", ident, 0, job)
        return ident, queue

    def receive(self, queue):
        try:
            kind, sequence, raw = queue.get(timeout=WAIT_S)
        except Empty as error:
            raise TimeoutError("native pool stage deadline") from error
        if kind == b"E":
            raise RuntimeError(raw.decode("utf-8", "replace")) from self.error
        return kind, sequence, raw

    def reply(self, ident, sequence, body):
        with self.lock:
            self.write("R", ident, sequence, body)

    def cancel(self, ident):
        with self.lock:
            self.write("X", ident, 0, b"")

    def release(self, ident):
        with self.lock:
            self.slots.pop(ident)

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait()
        finally:
            self.reader.join(5)
            self.proc.stdout.close()
            self.stderr.close()
        return dict(exit=self.proc.returncode, summary=self.done, pipe=dict(self.clock),
                    error=None if self.error is None else str(self.error), unsettled=list(self.slots))


class Broker:
    def __init__(self, exe, work, executors, slots, lanes, *, migrate=False, shadow=False):
        assert slots >= lanes
        self.engine = Engine(exe,work,executors,slots,migrate=migrate,shadow=shadow)
        self.peers = []
        self.handlers = []
        self.errors = []
        self.mask = affinity_mask(self.engine.proc._handle)
        for _ in range(lanes):
            server, client = Pipe(duplex=True)
            self.peers.append(client)
            thread = Thread(target=self.serve,args=(server,),name="pool-host-broker",daemon=True)
            self.handlers.append(thread)
            thread.start()

    def specs(self):
        return [(peer,self.engine.proc.pid,self.mask) for peer in self.peers]

    def serve(self, connection):
        try:
            with connection:
                while request := connection.recv_bytes(LIMIT):
                    ident, queue = self.engine.start(request)
                    try:
                        expected = 1
                        while True:
                            kind, sequence, body = self.engine.receive(queue)
                            if kind == b"D" and sequence == 0:
                                connection.send_bytes(b"D"+body)
                                break
                            if kind != b"Q" or sequence != expected:
                                raise RuntimeError("unexpected query order in a battle")
                            connection.send_bytes(b"Q"+body)
                            if not connection.poll(WAIT_S):
                                raise TimeoutError("battle host did not reply by the lookup deadline")
                            reply = connection.recv_bytes(LIMIT)
                            if not reply:
                                raise EOFError("battle host closed inside a lookup")
                            self.engine.reply(ident,sequence,reply)
                            expected += 1
                    finally:
                        self.engine.release(ident)
        except Exception as error:
            self.errors.append(str(error))

    def close(self):
        for peer in self.peers:
            peer.close()
        for thread in self.handlers:
            thread.join(5)
        receipt = self.engine.close()
        receipt["broker_errors"] = self.errors
        receipt["active_handlers"] = sum(t.is_alive() for t in self.handlers)
        save(output()/"pool-control.json",receipt)
        return receipt


class PoolNative:
    """Adapter for the existing RouteSession, which still owns B/C decisions."""
    proc = None

    def __init__(self, spec):
        self.conn, self.pid, self.mask = spec
        self.metrics = None

    def run(self, job, score, outer, clock, *, capture=False):
        started = perf_counter_ns()
        indexed_rows = os.environ.get("TP6_SCORE_ROWS")
        trace = os.environ.get("TP6_TRACE")
        lifecycle = []
        self.conn.send_bytes(j.dumps(job))
        menus, public = [], []
        while True:
            wait = perf_counter_ns()
            if not self.conn.poll(WAIT_S):
                raise TimeoutError("battle pool response deadline")
            frame = self.conn.recv_bytes(LIMIT+1)
            clock["pipe_read_and_native_ns"] += perf_counter_ns()-wait
            kind, raw = frame[:1], frame[1:]
            if kind == b"D":
                final = j.loads(raw)
                self.metrics = final["metrics"]
                if trace:
                    save_lifecycle(self.conn.lane, job["seed"], self.metrics.pop("tp6_requests", []), lifecycle)
                world = final["episode"]
                clock["episode_bytes"] += len(raw)
                clock["tp4_native_wall_ns"] += perf_counter_ns()-started
                break
            if kind != b"Q":
                raise RuntimeError("unexpected host frame")
            if trace:
                host_received, host_taken, sequence = self.conn.arrival, qpc(), self.conn.sequence
            began = perf_counter_ns()
            query = j.loads(raw)
            clock["decode_ns"] += perf_counter_ns()-began
            clock["request_bytes"] += len(raw)
            if "fast1_cards" in query:
                from row_fast import host_cards
                began = perf_counter_ns()
                if indexed_rows and query["fast1_cards"]:
                    from score_rows import native_rows
                    query["_tp6_native_rows"] = native_rows(query)
                host_cards(query)
                clock["expand_cards_ns"] += perf_counter_ns()-began
            if trace:
                score_start = qpc()
            if "c_menu" in query:
                response, values = score(query)
                menus.append((query["c_menu"],response,values))
            else:
                response = outer(query)
            if trace:
                score_end = qpc()
            if capture:
                public.append((query,response))
            began = perf_counter_ns()
            payload = j.dumps(response)
            if trace:
                label = "c_menu" if "c_menu" in query else next(iter(query))
                lifecycle.append(dict(sequence=sequence, type=label, bytes=len(raw), host_received=host_received,
                                      host_taken=host_taken, score_start=score_start, score_end=score_end,
                                      reply_start=qpc()))
            self.conn.send_bytes(payload)
            clock["reply_bytes"] += len(payload)
            clock["reply_ns"] += perf_counter_ns()-began
        logged = [entry for entry in world["search_log"] if "chosen" in entry or "score_only" in entry]
        for entry,(options,answer,values) in zip(logged,menus,strict=True):
            if entry.pop("fast1_echoed_options",False):
                entry["options"] = options
            else:
                assert entry["options"] == options
            assert len(entry["options"]) == len(values) == entry["count"]
            assert answer == entry.get("chosen",entry.get("score_only"))
        return world,menus,public

    def close(self):
        try:
            self.conn.send_bytes(b"")
        finally:
            self.conn.close()
