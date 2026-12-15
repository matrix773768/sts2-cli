"""Read original full evidence once in chunks while owners run. No state mutation."""
from cradle import *
from rp_run import put,read
from collections import Counter
from rp_counts import accounted

def audit(path):
    d=read(path)
    r=read(open_pin(d["file"]))
    assert r["identity"]=="O96-SF8" and r["seed"]==d["seed"] and r["status"]==d["status"]
    if not r["verified"]:
        assert d["status"] in ("ProjectionRejected","NativeCRejected") and len(r["attempts"])==2
        return Counter(technical=1)
    w=r["world"]
    assert not r["result"]["invalid"]
    assert sig(w["tape"])==d["trace"] and r["prefix"]==d["prefix"]
    assert len(w["tape"])==w["steps"]==d["steps"] and d["actual"]==d["steps"]-d["prefix"]
    q=Counter(r["search"])
    assert d["o96"]==q["transitions"]
    accounted(q,r)
    q.update(verified=1)
    return q


def seal_pieces(tag):
    folder=JOB/"study"/tag
    finish=(folder/"done.json").exists()
    for home in sorted(folder.glob("*/*")):
        if home.parent.name not in ("A","C","H") or not home.is_dir():
            continue
        closed=home/"complete.json"
        all_rows=read(closed)["receipts"] if closed.exists() else None
        count=len(all_rows) if all_rows else len(list(home.glob("*.receipt.json")))
        for off in range(0,count,64):
            stop=min(off+64,count)
            if stop-off<64 and all_rows is None:
                break
            out=JOB/"audit"/tag/home.parent.name/home.name/f"{off:05}.json"
            if out.exists():
                continue
            check()
            counters=Counter()
            links=[]
            for i in range(off,stop):
                path=home/f"{i:05}.receipt.json"
                receipt=pin(path)
                if all_rows:
                    assert all_rows[i]==receipt
                counters.update(audit(path))
                links.append(receipt)
            data=dict(start=off,stop=stop,digest=sig(links),counters=dict(counters))
            if out.exists():
                assert read(out)==data
            else:
                put(out,data)
    return finish


def watch():
    verify_backend()
    seal_pieces("pilot")
    while True:
        check()
        if seal_pieces("paired"):
            print("all owners sealed")
            break
        if now()>END-timedelta(minutes=11):
            print("handoff")
            break
        print(now().isoformat(),"chunks",len(list((JOB/"audit/paired").glob("*/*/*.json"))),flush=True)
        time.sleep(55)


if __name__=="__main__":
    watch()
