"""Rerun only the final boss from a fixed, actually reached map state.

The actor key and every non-shuffle stream at the fork are the original ones.
The shuffle stream also handles later reshuffles and some random insertions.
"""
from rp_credit import *
from rp_shuffle_build import ISOLATED

CACHE=None


def worker():
    global CACHE
    if CACHE is None:
        CACHE=Lab2(AREA/"workers"/f"{os.getpid()}-{time.time_ns()}",chain=True,version=ISOLATED)
        Finalize(None,CACHE.close,exitpriority=5)
    return CACHE


def entry(w):
    f=next(t for t in w["settled"] if t["boss"]==4)
    row=next(t for t in w["rows"] if t["step"]==f["entry_step"]-1)
    assert row["ov_pre"]["phase"]=="MapChoice" and row["menu"][row["action"]].startswith("Move {")
    assert row["ov_pre"]["floor"]>point(w)["ov_pre"]["floor"]
    return row


def draw(spec,r,tag,k,home,control=False):
    lab=worker()
    seed=r["seed"]
    assert seed==spec["seed"] and r["verified"] and r["status"] in ("Death","Victory")
    w=r["world"]
    q=entry(w)
    step=q["step"]
    s=q["ov_pre"]
    assert w["rows"][-1]["step"]==step
    key=stream("last-"+tag,seed,k)[0]
    lab.who=STOCK
    lab.draw=(seed,9999 if control else s["floor"],key)
    lab.actor=seed
    try:
        fresh=lab.play(seed,prefix_choice(w,step+1),w["tape"][:step])
    finally:
        lab.draw=None
    v=fresh["world"]
    assert fresh["verified"] and not fresh["result"]["invalid"] and fresh["status"] in ("Death","Victory")
    assert v["tape"][:step+1]==w["tape"][:step+1]
    assert v["settled"][:-1]==w["settled"][:-1]
    assert entry(v)["ov_pre"]==s and entry(v)["rp_rng"]==q["rp_rng"]
    assert v["ov_fights"][-1]["entry"]==w["ov_fights"][-1]["entry"]
    assert v["settled"][-1]["enc"]==w["settled"][-1]["enc"]
    assert v["settled"][-1]["entry"]==w["settled"][-1]["entry"]
    marks=label(fresh)
    assert len(marks)==2 and marks[0]["won"]
    if control:
        assert trace_state(v)==trace_state(w)
    raw=put(home/f"{k}.json.gz",fresh)
    record=dict(origin=spec["ref"],seed=seed,tag=tag,index=k,key=str(key),actor=seed,cut=step,
        state=sig(s),prefix=sig(v["tape"][:step+1]),start=resources(s),mark=marks[-1],
        win=marks[-1]["won"],trace=trace_state(v),cpu=fresh["cpu_run"]+fresh["cpu_proof"],
        proof=fresh["cpu_proof"],wall=fresh["total_s"],steps=v["steps"]-step,
        profile=fresh["search"],ref=raw,control=control)
    return put(home/f"{k}.json",record)


def test(tag):
    path=AREA/tag
    ref=freeze_roots()["second"]["positive"]
    raw=old_record(ref)
    rows=[draw(dict(seed=raw["seed"],ref=ref),raw,tag,k,path/str(i),control=i==0)
          for i,k in enumerate([0,0,1,0])]
    a,b,c,d=[read(open_pin(f)) for f in rows]
    assert a["win"] and b["trace"]==d["trace"]!=c["trace"]
    assert len({r["state"] for r in [a,b,c,d]})==len({r["prefix"] for r in [a,b,c,d]})==1
    print(put(path/"passed.json",dict(rows=rows,source=sha(HERE/"rp_shuffle.py"),
          instrument=pin(JOB/ISOLATED/"instrument.json"))),flush=True)


def block_last(task):
    tag,t,ix=task
    r=old_record(t["ref"])
    root=AREA/tag/t["key"]
    out=[]
    for k in ix:
        check()
        dst=root/f"{k}.json"
        if dst.exists():
            out.append(pin(dst))
        else:
            out.append(draw(t,r,tag,k,root))
    print(tag,t["key"],ix.stop,flush=True)
    return out


def run_last(tag,count,probe):
    src,n={"discover":("design",8),"verify":("selected",24)}[tag]
    source=AREA/(src+".json")
    settings=read(source)["settings"]
    out=AREA/tag
    checkfile=AREA/probe/"passed.json"
    code=sha(HERE/"rp_shuffle.py")
    assert read(checkfile)["source"]==code
    keys={(t["seed"],k):stream("last-"+tag,t["seed"],k)[0] for t in settings for k in range(n)}
    assert len(set(keys.values()))==len(keys)
    if not (out/"plan.json").exists():
        print(put(out/"plan.json",dict(protocol="only run_rng.shuffle; original actor; actual map predecessor",
          source=pin(source),identity=STOCK,proof=pin(checkfile),n=n,tag=tag,code=code)),flush=True)
    assert read(out/"plan.json")["code"]==code and read(out/"plan.json")["source"]==pin(source)
    todo=[(tag,t,range(j,j+4)) for j in range(0,n,4) for t in settings]
    with ProcessPoolExecutor(max_workers=count) as pool:
        files=sum(pool.map(block_last,todo),[])
    print(put(out/"complete.json",dict(plan=pin(out/"plan.json"),rows=files)))


if __name__=="__main__":
    check()
    verify_backend()
    if sys.argv[1].startswith("probe"):
        test(sys.argv[1])
    else:
        run_last(sys.argv[1],int(sys.argv[2]),sys.argv[3])
