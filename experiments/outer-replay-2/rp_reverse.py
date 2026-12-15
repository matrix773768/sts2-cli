"""Complement the forward review in reverse order using the sealed JSON field order.

All trials already passed the ordinary game-side and independent proofs at generation.
Read the exact compressed evidence hash, result, FULL counts, O96 counters and actual
action sequence for a second accounting. Fall back to the forward decoder on schema changes.
"""
from rp_reconcile import *
from rp_counts import accounted
import gzip
import orjson


def compact(path):
    d=read(path)
    data=(ASSET/d["file"]["path"]).read_bytes()
    assert sha256(data).hexdigest()==d["file"]["sha256"]
    raw=gzip.decompress(data)
    end=raw.find(b',"verified":true,"world":{')
    at=raw.rfind(b',"tape":[')
    if end<0 or at<end:
        return audit(path)
    row=orjson.loads(raw[:end]+b',"verified":true}')
    counts=row["proof"]["counts"]
    assert row["identity"]=="O96-SF8" and row["seed"]==d["seed"] and row["status"]==d["status"]
    assert row["prefix"]==d["prefix"] and not row["result"]["invalid"]
    if not raw[:at].endswith(b',"steps":'+str(d["steps"]).encode()):
        return audit(path)
    tape=orjson.loads(raw[at+8:raw.index(b']',at)+1])
    assert sig(tape)==d["trace"] and len(tape)==d["steps"]==d["actual"]+d["prefix"]
    q=Counter(row["search"])
    assert q["transitions"]==d["o96"]
    accounted(q,row)
    q.update(verified=1)
    return q


def backlog():
    tag="paired"
    folder=JOB/"study"/tag
    out=[]
    for home in sorted(folder.glob("*/*")):
        if home.parent.name not in ("C","H") or not home.is_dir():
            continue
        final=(home/"complete.json").exists()
        count=len(list(home.glob("*.receipt.json")))
        for off in range(0,count,64):
            stop=min(off+64,count)
            if stop-off<64 and not final:
                break
            dst=JOB/"audit"/tag/home.parent.name/home.name/f"{off:05}.json"
            if not dst.exists():
                out.append((home,off,stop,dst))
    return out


def supplement(finish=False):
    n=0
    todo=backlog()
    # Keep a wide gap from the forward pass. Rescan every four blocks.
    while now()<END-timedelta(minutes=8 if finish else 13):
        if not todo:
            if not finish or (JOB/"study/paired/done.json").exists():
                break
            time.sleep(50)
            todo=backlog()
            continue
        if len(todo)<=10 and not finish:
            break
        for home,off,stop,dst in reversed(todo[-4:]):
            if dst.exists():
                continue
            check()
            links=[]
            counters=Counter()
            for i in range(off,stop):
                p=home/f"{i:05}.receipt.json"
                links.append(pin(p))
                q=compact(p)
                if n==0 or (i==off and off==0):
                    assert q==audit(p)
                counters.update(q)
                n+=1
            obj=dict(start=off,stop=stop,digest=sig(links),counters=dict(counters))
            if dst.exists():
                assert obj==read(dst)
            else:
                put(dst,obj)
        print("reverse",n,"remaining",len(todo),now().isoformat(),flush=True)
        todo=backlog()
    print(n,len(todo),flush=True)


if __name__=="__main__":
    check()
    supplement("finish" in sys.argv)
