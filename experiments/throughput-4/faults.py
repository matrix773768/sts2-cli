"""Use real frozen battle roots to test native admission and reply failures."""
from argparse import ArgumentParser
from time import sleep

from state import ROOT, open_pin, read, save
from stability_entry import TP0, output
from bench import query_for, p
from native21 import first_world_key
from pool_bridge import Engine, j


def world(case):
    return p.full(case["menu"]["seed"],infer=True,extended=True,outer_query=query_for(case),act2_chance=True,
                  open=True,search=True,transition_limit=96,audit_root=False,profile1=True,
                  chance_cached=True,chance_full=True,chance_track=False,chance_hard=True,chance_ordinary=True,
                  first_ordinary=True)


def run(exe, area):
    fixed = read(TP0/"panel/panel.json")["cases"]
    first, other = [case for case in fixed if case["expected"]["short_verified"]>=6][:2]
    job0, job1 = [j.dumps(world(case)) for case in (first,other)]
    outcomes = []

    def check(name, exercise, healthy=False):
        engine = Engine(exe,area/name,2,2,migrate=True)
        try:
            facts = exercise(engine)
        finally:
            report = engine.close()
            save(area/name/"receipt.json",report)
        assert (report["exit"]==0)==healthy, (name,report)
        if healthy:
            assert report["summary"]["completed"]==0 and report["unsettled"]==[]
        outcomes.append(dict(name=name,expected_healthy=healthy,evidence=facts,process=report))

    def pause(engine, payload=job0):
        ident,queue = engine.start(payload)
        kind,sequence,request = engine.receive(queue)
        assert kind==b"Q" and sequence==1
        return ident,queue,request

    def cancel(engine):
        first,queue0,q0 = pause(engine)
        sleep(.05)
        # Another battle reaches its own independent request while the first
        # has no result. The same dispatcher later empties both slots.
        second,queue1,q1 = pause(engine,job1)
        assert first!=second and q0!=q1
        for ident,queue in ((second,queue1),(first,queue0)):
            engine.cancel(ident)
            assert engine.receive(queue)==(b"X",0,b"")
            engine.release(ident)
        third,queue,_ = pause(engine)
        assert third>second
        engine.cancel(third)
        assert engine.receive(queue)==(b"X",0,b"")
        engine.release(third)
        return dict(ids=[first,second,third],peak=2,public_queries=len(q0)+len(q1))

    def reject(engine, kind):
        ident,queue,_ = pause(engine)
        with engine.lock:
            if kind=="truncated":
                engine.proc.stdin.write(f"R {ident} 1 9\n".encode()+b"1")
                engine.proc.stdin.close()
            elif kind=="wrong-sequence":
                engine.write("R",ident,2,b"0")
            elif kind=="wrong-result":
                engine.write("R",ident,1,b"{")
            elif kind=="repeated-identity":
                engine.write("S",ident,0,job0)
            elif kind=="unknown-identity":
                engine.write("R",ident+10,1,b"0")
            elif kind=="worker-exit":
                engine.proc.kill()
        try:
            engine.receive(queue)
        except RuntimeError as error:
            return str(error)
        raise AssertionError("unfinished or wrong native result became visible")

    def reverse(engine):
        pending=[(*pause(engine,payload),case["menu"]["seed"]) for payload,case in ((job0,first),(job1,other))]
        for ident,queue,raw,seed in reversed(pending):
            request=j.loads(raw)
            answer=(first_world_key(seed,request["chance_key_request"]) if "chance_key_request" in request
                    else None if "first_offer" in request else 0)
            engine.reply(ident,1,j.dumps(answer))
        for ident,queue,_,_ in pending:
            kind,sequence,_=engine.receive(queue)
            assert kind==b"Q" and sequence==2
            engine.cancel(ident)
            assert engine.receive(queue)==(b"X",0,b"")
            engine.release(ident)
        return dict(replied=[pending[1][0],pending[0][0]],verified_separate_next_request=True)

    check("delayed-peer-and-slot-reuse",cancel,True)
    check("valid-replies-in-reverse-battle-order",reverse,True)
    for kind in ("truncated","wrong-sequence","wrong-result","repeated-identity","unknown-identity","worker-exit"):
        check(kind,lambda engine,kind=kind:reject(engine,kind))
    engine=Engine(exe,area/"thirty-two-paused",4,32,migrate=True)
    try:
        cases=[case for case in fixed if case["expected"]["short_verified"]>=2][:32]
        waiting=[pause(engine,j.dumps(world(case))) for case in cases]
        assert len(waiting)==32 and len({body for _,_,body in waiting})>=16
        for ident,queue,_ in reversed(waiting):
            engine.cancel(ident)
            assert engine.receive(queue)==(b"X",0,b"")
            engine.release(ident)
    finally:
        report=engine.close()
        save(area/"thirty-two-paused"/"receipt.json",report)
    assert report["exit"]==0 and report["summary"]["max_live"]==32 and report["summary"]["completed"]==0,report
    outcomes.append(dict(name="thirty-two-paused",expected_healthy=True,evidence=dict(held=32,issued_full=0),process=report))
    return outcomes


def direct_foreign_channel(exe,area):
    from direct_pipe import BlockingPort, DirectPool
    cases=[case for case in read(TP0/"panel/panel.json")["cases"] if case["expected"]["short_verified"]>=6][:2]
    pool=DirectPool(exe,area/"foreign-channel",2,4,2)
    ports=[BlockingPort(*spec[:3]) for spec in pool.specs()]
    rejected=False
    try:
        for port,case in zip(ports,cases,strict=True):
            port.send_bytes(j.dumps(world(case)))
            assert port.poll(30) and port.recv_bytes(16*1024*1024).startswith(b"Q")
        alien, sender=ports
        sender.writer.write(f"R {alien.ident} {alien.sequence} 1\n0".encode("ascii"))
        sender.writer.flush()
        try:
            sender.poll(30)
        except (OSError, EOFError):
            rejected=True
    finally:
        for port in ports:
            port.close()
        closed=pool.close()
    assert rejected and closed["exit"]!=0 and "channel mismatch" in closed["error"],closed
    return [dict(name="foreign reply on another private pipe",rejected=True,process=closed)]


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("build")
    cli.add_argument("--direct-linked",action="store_true")
    args=cli.parse_args()
    from pathlib import Path
    artifact = ROOT/args.build/"artifact.json"
    assert artifact.resolve(strict=True).is_relative_to(ROOT.resolve(strict=True))
    executable=open_pin(read(artifact)["binary"])
    rows=(direct_foreign_channel if args.direct_linked else run)(executable,output()/"tmp")
    save(output()/"result.json",dict(cases=rows,count=len(rows)))
    print(len(rows),"native pool fault cases passed",flush=True)
