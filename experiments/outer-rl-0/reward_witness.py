"""Independent rational return-to-go reconstruction on the entire engineering panel."""
from fractions import Fraction as Q
from types import SimpleNamespace
from math import isclose
import gzip
import orjson

from rl_natural import JOB, read, open_pin, write_gzip, p
from native22 import Proof
from paths22 import configure
from act2_proof import actual_tape


def calculate(replay,audit,world):
    first={}
    states={}
    for row in replay["outside"]:
        for t,s in ((row["step"],row["pre"]),(row["step"]+1,row["post"])):
            states[t]=s
            if s["phase"]=="MapChoice" and s["pos"] and s["pos"][1]>0:
                key=s["act"],s["pos"][1]
                first[key]=min(t,first.get(key,t))
    states[world["steps"]]=replay["end"]
    entries={r["step"]:r["entry"] for r in replay["natural"]}
    damage=[]
    kills=[]
    for (entry,_,_,room,b,hin),(last,hout) in zip(audit["entries"],audit["settlements"],strict=True):
        s=entries[entry]
        t=last+1
        if room in ("Normal","Weak","Ordinary"):
            damage.append((t,max(Q(0),Q(max(0,hin-hout),s["max"])-Q(3,20))))
        if hout>0 and b:
            kills.append(t)
        if hout>0 and s["pos"] and (b or states.get(t,{}).get("phase") in ("Rewards","MapChoice")):
            key=s["act"],s["pos"][1]
            first[key]=min(t,first.get(key,t))
    depth=[max(pos[1] for pos,room,_ in m if room=="Boss") for m in world["maps"]]
    opening=states[0]
    start_u=sum(c["level"]>0 for c in opening["deck"])
    def balance(t):
        state=states[t]
        f=sum((Q(1,depth[a-1]) for (a,y),when in first.items() if y>0 and when<=t),Q(0))
        b=sum(when<=t for when in kills)
        u=max(0,sum(c["level"]>0 for c in state["deck"])-start_u)
        n=max(0,len(state["relics"])-len(opening["relics"]))
        d=sum((value for when,value in damage if when<=t),Q(0))
        progress=f+b
        growth=progress+(min(u,5)+min(n,6))*Q(1,50)-min(d,Q(3,2))*Q(1,10)
        return (progress,growth),dict(F=float(f),B=b,U=u,N=n,D=float(d))
    return balance


def main():
    folder=JOB/"panels/pilot"
    backend=read(JOB/"backend.json")
    configure(JOB/"reward-oracle-runtime")
    verifier=Proof(open_pin(backend["proof"]),False)
    records=[]
    try:
        for seed in read(folder/"plan.json")["seeds"]:
            src=read(folder/f"{seed}.receipt.json")["file"]
            record=orjson.loads(gzip.decompress(open_pin(src).read_bytes()))
            w=record["world"]
            book=record["reward"]
            tape=actual_tape(SimpleNamespace(act_proof=verifier),seed,w)
            response,=verifier.check([p.full(seed,ov_transcript=w["tape"])])
            native=response["ov_transcript"]
            assert native["end"]==w["ov_end"] and native["steps"]==w["steps"]
            balance=calculate(native,tape,w)
            terminal,parts=balance(w["steps"])
            def matches(a,b):
                assert len(a)==len(b) and all(isclose(float(x),float(y),abs_tol=2.e-8) for x,y in zip(a,b))
            matches(terminal,book["R"])
            matches(parts.values(),[book[k] for k in parts])
            steps=[r["step"] for r in record["model_requests"] if r["reason"]=="sample"]
            matches(book["prefix"],balance(steps[0] if steps else w["steps"])[0])
            stamped=[]
            for t,nxt,stored in zip(steps,steps[1:]+[w["steps"]] if steps else [],book["transitions"],strict=True):
                at,_=balance(t)
                after,_=balance(nxt)
                immediate=[y-x for x,y in zip(at,after)]
                future=[y-x for x,y in zip(at,terminal)]
                assert t==stored["step"]
                matches(immediate,stored["reward"])
                matches(future,stored["G"])
                stamped.append([t,*map(float,immediate),*map(float,future)])
            records.append(dict(seed=seed,source=src,components=parts,total=list(map(float,terminal)),steps=stamped))
    finally:
        verifier.close()
    write_gzip(JOB/"reward-witness.json.gz",dict(verifier=backend["proof"],worlds=records))


if __name__=="__main__":
    main()
