"""Atomic, recoverable native blocks. No look at outcomes in scheduling."""
from domain5 import *
from rp_pool5 import put5
from rp_design5 import spec,DESIGN,MODES,BOSS
from rp_single5 import Lab2,BUILD,FIX,measure,old_record,point,belt
from rp_history5 import extract,movements
from rp_chain import execute,stream
from rp_check4 import accounted
from rp_features3 import public,digest,structure,metrics
from native22 import Proof
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from multiprocessing.util import Finalize
from collections import Counter,defaultdict
from statistics import fmean
import traceback
import guard

TRAIN=JOB/"batches"
BANK={}
def laboratory(role):
    if role not in BANK:
        if role=="trace":
            obj=Proof(open_pin(read(JOB/BUILD/"backend.json")["proof3"]),False)
        else:
            root=JOB/"workers"/f"{role}-{os.getpid()}-{time.time_ns()}"
            if role=="single":
                obj=Lab2(root,FIX,False,BUILD)
            elif role=="chain":
                obj=Lab2(root,FIX,True)
            else:
                raise ValueError(role)
        BANK[role]=obj
        Finalize(None,obj.close,exitpriority=5)
    return BANK[role]


def origin(t):
    d=old_record(t["ref"])
    assert d["seed"]==t["seed"] and d["verified"] and d["status"]==t["original"]
    assert d["status"] in ("Death","Victory") and t["id"]==d["identity"]==FIX
    w=d["world"]
    q=point(w)
    assert t["cut"]==q["step"] and sig(q["ov_pre"])==t["state"]
    if "public_hash" in t:
        x=public(q["ov_pre"],w["rows"],q["step"])
        assert digest(x)==t["public_hash"] and structure(x)==t["mechanism"]
    return d


def run_single(inp):
    t,enemy,modes,n,tag=inp
    target=TRAIN/"single"/t["key"]
    dst=target/(enemy+".json.gz")
    receipt=target/(enemy+".receipt.json.gz")
    if receipt.exists():
        oldref=read(receipt)
        assert oldref["payload"]==pin(dst) and oldref["source"]==t["ref"]
        assert oldref["modes"]==list(modes) and len(oldref["rows"])==len(modes)*n
        return pin(receipt)
    gate(900000000)
    if dst.exists():
        obj=read(dst)
        assert obj["spec"]==t and obj["tag"]==tag
        results=obj["samples"]
    else:
        d=origin(t)
        lab=laboratory("single")
        results=[]
        for mode in modes:
            for k in range(n):
                check()
                try:
                    item=measure(lab,d,enemy,k,tag,mode)
                except Exception:
                    put5(target/f"failure-{time.time_ns()}.json.gz",dict(key=t["key"],source=t["ref"],enemy=enemy,
                          tag=tag,k=k,mode=mode,earlier=results,traceback=traceback.format_exc()))
                    raise
                assert item["label"]["before"]==t["state"]
                results.append(item)
        put5(dst,dict(samples=results,spec=t,tag=tag))
    labels=[q["label"] for q in results]
    assert [(q["mode"],q["k"]) for q in labels]==[(m,k) for m in modes for k in range(n)]
    assert len({(q["key"],q["actor"]) for q in labels})==n
    return put5(receipt,dict(key=t["key"],enemy=enemy,modes=modes,payload=pin(dst),source=t["ref"],rows=labels))


def stamp(r,v):
    """Keep both pre-trigger inventory and the observed combat board."""
    proof=laboratory("trace")
    diag=extract(proof,r)
    for op,b in zip(diag["rp5_opens"],v["bouts"],strict=True):
        a=b["mark"]
        board=op["board"]
        assert a["hp"]==board["hp"] and a["cap"]==board["max_hp"]
        assert op["inventory"]["native_counters"]==b["entry"]["native_counters"]
        assert op["inventory"]["potions"]==b["entry"]["potions"]
        b["actual"]=dict(hp=board["hp"],energy=board["energy"],potions=board["potions"],slots=board["potion_slots"],
                      relics=board["relics"],hand=[(x["kind"],x["level"]) for x in board["hand"]],signature=sig(board))
        b["events"]=movements([e for e in diag["rp5_trace"] if e["boss"]==a["boss"]],b["after"])
        assert sum(e["action"].startswith("DrinkPotion") for e in b["events"])==b["drink"]
    v["diagnostic"]=sig(diag)
    v["diagnostic_proof"]=read(JOB/BUILD/"backend.json")["proof3"]["sha256"]
    return diag


def one_chain(lab,t,d,tag,i,root,hook=None):
    # A new subdirectory is used after any interruption, retaining the old partial object.
    out=root/f"{i}.json.gz"
    if out.exists():
        row=read(out)
        assert row["origin"]==t["ref"] and row["before"]==t["state"]
        assert row["tag"]==tag and row["index"]==i and row["who"]==t["id"] and row["seed"]==t["seed"]
        open_pin(row["ref"])
        return pin(out)
    home=root/f"r{time.time_ns()}"
    received=[]
    play=lab.play
    def capture(*a,**kw):
        result=play(*a,**kw)
        received.append(result)
        return result
    lab.play=capture
    try:
        v=execute(lab,t["ref"],t["id"],tag,i,home,d)
        r,=received
        assert v["before"]==t["state"] and (int(v["key"]),v["actor"])==stream(tag,t["seed"],i)
        assert not lab.draw and v["seed"]==t["seed"]
        accounted(v["profile"],r)
        diag=stamp(r,v)
        if hook:
            hook(r,v,diag)
        return put5(out,v)
    except Exception:
        put5(home/"fault.json",dict(tag=tag,index=i,seed=t["seed"],origin=t["ref"],error=traceback.format_exc()))
        raise
    finally:
        lab.play=play


def run_chains(inp):
    path,t,tag,indices=inp
    gate(900000000,False)
    d=origin(t)
    lab=laboratory("chain")
    root=path/t["key"]
    return [one_chain(lab,t,d,tag,i,root) for i in indices]


def collect(fn,tasks,count,label,executor=None,new_search=False):
    """Submit at most two blocks per worker. Drain the last partial wave on stop."""
    start=time.time()
    base_cpu=guard.cpu()
    jobs=iter(enumerate(tasks))
    pending={}
    done={}
    errors=[]
    last=0
    own=executor is None
    if own:
        executor=ProcessPoolExecutor(max_workers=count)
    try:
        while len(done)<len(tasks):
            while not errors and len(pending)<count*2:
                nxt=next(jobs,None)
                if not nxt:
                    break
                if now()>=DRAIN-timedelta(minutes=8) or (new_search and now()>=CUTOFF):
                    errors.append("dispatch deadline")
                    break
                gate(1500000000,new_search)
                j,task=nxt
                pending[executor.submit(fn,task)]=j
            if not pending:
                break
            ready,_=wait(pending,timeout=22,return_when=FIRST_COMPLETED)
            for future in ready:
                index=pending.pop(future)
                try:
                    done[index]=future.result()
                except Exception:
                    errors.append(dict(index=index,error=traceback.format_exc()))
                    print("halt",label,index,errors[-1]["error"][-1200:],flush=True)
            if time.time()-last>=45 or not pending:
                print(label,len(done),"/",len(tasks),"in-flight",len(pending),"cpu",round(guard.cpu()-base_cpu),
                      "elapsed",round(time.time()-start),"free",round(shutil.disk_usage(JOB).free/1e9,2),now(),flush=True)
                last=time.time()
    finally:
        if own:
            executor.shutdown(wait=True)
    if errors:
        put5(JOB/"issues"/f"{label}-{time.time_ns()}.json.gz",dict(errors=errors,completed=sorted(done),label=label))
        raise RuntimeError(errors[0])
    assert len(done)==len(tasks)
    return [done[j] for j in range(len(tasks))]


def index(plan,part):
    rules=plan["protocol"]["namespaces"][part]
    n=rules["n"]
    tag=rules["tag"]
    if part=="standard":
        pair={r["key"] for r in plan["parts"]["paired"]}
        tasks=[(plan["entries"][v["key"]],boss,MODES if v["key"] in pair else MODES[:1],n,tag)
               for v in plan["parts"]["broad"] for boss in BOSS]
        return sorted(tasks,key=lambda x:sig(["mix",x[0]["key"],x[1]]))
    return [(TRAIN/part,t,tag,range(i,i+4)) for i in range(0,n,4)
             for v in plan["parts"][rules["sources"]] for t in [plan["entries"][v["key"]]]]


def main(parts,count):
    gate(2500000000)
    verify_backend()
    original=DESIGN/"training.json.gz"
    plan=read(original)
    open_pin(plan["assay"])
    open_pin(plan["chain"])
    for part in parts:
        tasks=index(plan,part)
        function=run_single if part=="standard" else run_chains
        lock=TRAIN/(part+"-plan.json")
        layout=dict(plan=pin(original),count=len(tasks),mode=part,workers=count,
                    versions={p.name:sha(p) for p in [HERE/"rp_single5.py",HERE/"rp_batch5.py",HERE/"rp_history5.py"]})
        if not lock.exists():
            put5(lock,layout)
        assert read(lock)["plan"]==layout["plan"] and read(lock)["count"]==len(tasks)
        book=TRAIN/(part+"-complete.json.gz")
        if book.exists():
            assert read(book)["plan"]==pin(lock)
            continue
        print(part,count,len(tasks),now(),flush=True)
        cpu=guard.cpu()
        t0=time.time()
        done=collect(function,tasks,count,part,new_search=True)
        refs=done if part=="standard" else [r for block in done for r in block]
        print(put5(book,dict(plan=pin(lock),refs=refs,wall=time.time()-t0,cpu=guard.cpu()-cpu)),flush=True)


if __name__=="__main__":
    main(sys.argv[2:],int(sys.argv[1]))
