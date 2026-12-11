"""Isolated slot, native protocol, queue, and recovery acceptance fixtures."""
from runpy import run_path
import subprocess
import sys
from threading import Event
from types import SimpleNamespace

from tp5_config import ASSET, HERE, ROOT, open_pin, read, save
from stability_entry import TP0, output
from bench import p
from direct_pipe import DirectPool
from native21 import first_world_key
from tp5_wire import Slots, Wire

sys.path.insert(0,str(HERE.with_name("throughput-3")))
import recovery
request_for=run_path(str(HERE.with_name("throughput-4")/"faults.py"))["world"]


def deny(name, fn, admitted=(ValueError,EOFError,OSError)):
    try:
        fn()
    except admitted as error:
        return dict(name=name,error=str(error),rejected=True)
    raise AssertionError(name)


def python_slots():
    slots=Slots(1)
    first=SimpleNamespace(sequence=0)
    assert slots.add(65,first)==(0,1)
    tests=[deny("full Python slot",lambda:slots.add(129,first))]
    assert slots.match(65,1,b"Q") is first
    tests.append(deny("repeated response sequence",lambda:slots.match(65,1,b"Q")))
    slots.release(65)
    second=SimpleNamespace(sequence=0)
    assert slots.add(129,second)==(0,2)
    tests.append(deny("stale response after slot reuse",lambda:slots.match(65,2,b"Q")))
    assert slots.match(129,1,b"Q") is second
    return tests


def direct(exe, root, kill=False):
    engine=DirectPool(exe,root,2,4,1,migrate=True)
    wire=Wire(engine.specs()[0],4)
    cases=[case for case in read(TP0/"panel/panel.json")["cases"] if case["expected"]["short_verified"]>=6][:2]
    launched={}
    def submit(case):
        ident=wire.next_identity()
        launched[ident]=case
        wire.send("S",ident,0,p.orjson.dumps(request_for(case)))
        return ident
    def recv():
        packet=wire.incoming.get(timeout=30)
        if isinstance(packet,Exception):
            raise packet
        return packet
    try:
        pair=[submit(case) for case in cases]
        pending=[recv(),recv()]
        assert {frame[1] for frame in pending}==set(pair) and all(frame[0]==b"Q" and frame[2]==1 for frame in pending)
        if kill:
            engine.proc.kill()
            return deny("collector exit with two pending states",recv)
        for _,ident,_,raw,_ in reversed(pending):
            query=p.orjson.loads(raw)
            seed=launched[ident]["menu"]["seed"]
            value=first_world_key(seed,query["chance_key_request"]) if "chance_key_request" in query else None if "first_offer" in query else 0
            wire.send("R",ident,1,p.orjson.dumps(value))
        more=[recv(),recv()]
        assert {frame[1] for frame in more}==set(pair) and all(frame[0]==b"Q" and frame[2]==2 for frame in more)
        for ident in reversed(pair):
            wire.send("X",ident,0)
            assert recv()[:4]==(b"X",ident,0,b"")
        admitted=submit(cases[0])
        assert recv()[:3]==(b"Q",admitted,1)
        wire.send("R",pair[0],2,b"0")
        return dict(name="real reverse-order replies, cancellation, and late reply",healthy_frames=len(more),
                    rejected=deny("late Rust response",recv)["rejected"],old=pair,new=admitted)
    finally:
        wire.close()
        control=engine.close()
        assert control["exit"]!=0
        save(root/"control.json",control)


def proof_backpressure():
    import unified
    active,release=Event(),Event()
    original=unified.prove
    def gated(*args):
        active.set()
        assert release.wait(10)
    unified.prove=gated
    queue=unified.ProofQueue(None,None,None,{},None)
    try:
        assert queue.try_put(SimpleNamespace()) and active.wait(5)
        assert queue.try_put(SimpleNamespace()) and queue.try_put(SimpleNamespace())
        assert not queue.try_put(SimpleNamespace()) and queue.done==0
    finally:
        release.set()
        queue.close()
        unified.prove=original
    assert queue.done==3
    return dict(name="two-entry proof backpressure",waiting_peak=queue.peak,over_capacity_rejected=True,full_published=0)


def publisher_checks(area):
    recovery.ROOT=ROOT
    original=ASSET/"experiment-logs/throughput-4/fixed-baseline/p00-00000.json.gz"
    item,_=recovery.verify_file(original)
    expected=recovery.identity(item)
    tests=[]
    for scenario in ("interrupted-write","after-rename"):
        folder=area/scenario
        folder.mkdir()
        proc=subprocess.run([sys.executable,"-B",__file__,"--crash",scenario,str(folder),str(original)],
                            capture_output=True,timeout=30)
        assert proc.returncode==37,proc.stderr
        ledger=folder/"lane-00.jsonl"
        found=recovery.scan(folder,{(0,2):expected},[ledger])
        assert found["committed"]==0
        if scenario=="after-rename":
            orphan,=found["orphans"]
            assert not orphan["counted"] and not found["interrupted"]
            line=p.orjson.dumps(dict(orphan,recovered=True))+b"\n"
            with ledger.open("ab") as stream:
                stream.write(line)
            assert recovery.scan(folder,{(0,2):expected},[ledger])["committed"]==1
            with ledger.open("ab") as stream:
                stream.write(line)
            tests.append(deny("duplicate task on recovery",lambda:recovery.scan(folder,{(0,2):expected},[ledger])))
        else:
            assert len(found["interrupted"])==1 and not found["orphans"]
        tests.append(dict(name=scenario,recovered=found))
    return tests


if __name__=="__main__":
    if sys.argv[1:2]==["--crash"]:
        from pathlib import Path
        recovery.ROOT=ROOT
        recovery.crash(sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]).read_bytes())
    area=output()
    study=read(ROOT/"study.json")
    exe=open_pin(read(open_pin(study["upstream"]["pool"]))["binary"])
    evidence=[*python_slots(),proof_backpressure(),direct(exe,area/"reverse"),
              direct(exe,area/"exit",kill=True),*publisher_checks(area)]
    save(area/"result.json",dict(count=len(evidence),cases=evidence))
    print(len(evidence),"fault cases passed",flush=True)
