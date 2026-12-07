"""Atomic shared-key rollouts with independent physical proofs."""
from collections import Counter
from concurrent.futures import FIRST_COMPLETED,wait
from time import perf_counter,sleep,time
import traceback

import night_portfolio_runtime as runtime
from night_portfolio_paths import BLOCK, JB, NAMES, RAW, WORKERS, checked, digest, pin, read, save


def request(scope,root,route,name,fold,subset,entry=False):
    return dict(scope=scope,root=root,route=route,name=name,fold=fold,keys=subset,entry=entry)


def tasks(scope,root,fold,keys,teachers=None):
    out=[]
    for c,route in enumerate(root["routes"]):
        if route["endpoint"].get("terminal"):
            if fold=="terminal":
                out.append(request(scope,root,route,JB,fold,[(0,keys[0])]))
            continue
        if fold=="terminal":
            continue
        models=NAMES if teachers is None else teachers[c]
        for lo in range(0,len(keys),BLOCK):
            for name in models:
                subset=list(enumerate(keys[lo:lo+BLOCK],lo))
                out.append(request(scope,root,route,name,fold,subset))
    return out


def entrance_tasks(scope,entry,keys):
    return [request(scope,entry,dict(id="entrance"),name,"entry",
                    list(enumerate(keys[lo:lo+BLOCK],lo)),entry=True)
            for lo in range(0,len(keys),BLOCK) for name in NAMES]


def destination(q):
    root,route,name,fold,subset=(q[k] for k in ("root","route","name","fold","keys"))
    home=RAW/q["scope"]/"trials"/root["id"]
    old=home/route["id"]/fold/name/f"{subset[0][0]:03}.json.gz"
    if old.exists():
        return old
    role={"anchor":"a","alternative":"b","entrance":"e"}[route["id"]]
    stamp=f"{role}-{fold}-{NAMES.index(name)}-{subset[0][0]:03}"
    return home/f"{stamp}.json.gz"


def retry_storage(action):
    for delay in (0.,.05,.2,.55,1.15,2.):
        if delay:
            sleep(delay)
        try:
            return action()
        except OSError as error:
            if getattr(error,"winerror",None) not in (3,5,32,33,145) or delay==2.:
                raise


def shard(q):
    root,route,name,fold,subset=(q[k] for k in ("root","route","name","fold","keys"))
    dest=destination(q)
    home=dest.parent
    key=digest([root["id"],route["id"],name,fold,subset])
    if dest.exists():
        saved=read(dest)
        assert saved["trial_key"]==key
        return pin(dest),saved["summary"]
    t=perf_counter()
    rt=runtime.LIVE
    rows=[]
    checks=[]
    try:
        for index,k in subset:
            x,check=rt.conditional(root,route,name,k,entry=q["entry"])
            rows.append(dict(x,index=index,key=k))
            if check is not None:
                checks.append(check)
        proof_s=rt.prove(rows,checks)
    except Exception:
        save(dest.with_suffix(".failure.json.gz"),
             dict(trial_key=key,root=root["id"],route=route["id"],teacher=name,fold=fold,
                  keys=subset,rows=rows,checks=checks,error=traceback.format_exc()))
        raise
    counts=Counter(row["status"] if row["verified"] else "unverified:"+row["status"] for row in rows)
    summary=dict(root=root["id"],route=route["id"],teacher=name,fold=fold,counts=dict(counts),
                 attempted=len(rows),verified=sum(r["verified"] for r in rows),proof_s=proof_s,work_s=perf_counter()-t)
    retry_storage(lambda:save(dest,dict(trial_key=key,summary=summary,rows=rows)))
    return pin(dest),summary


def collect(pool,jobs,deadline,advance=None):
    """Limit the number of live shard tasks and keep completed atomic evidence."""
    refs=[]
    totals=Counter()
    interrupted=False
    ids={}
    scheduled=0
    fatal={}
    pending={}
    iterator=iter(jobs)
    def refill():
        nonlocal scheduled
        while len(pending)<2*WORKERS and not fatal and time()+30<deadline:
            item=next(iterator,None)
            if item is None:
                break
            dest=destination(item)
            retry_storage(lambda:dest.parent.mkdir(parents=True,exist_ok=True))
            future=pool.submit(shard,item)
            pending[future]=item
            scheduled+=1
    refill()
    while pending:
        done,_=wait(pending,return_when=FIRST_COMPLETED)
        for future in done:
            q=pending.pop(future)
            try:
                ref,summary=future.result()
            except Exception:
                fatal.setdefault("pipeline",dict(root=q["root"]["id"],teacher=q["name"],error=traceback.format_exc()))
                continue
            refs.append(ref)
            totals.update(summary["counts"])
            for status,n in summary["counts"].items():
                if not status.startswith("unverified:") or not n:
                    continue
                if status in ("unverified:Truncated","unverified:Unresolved"):
                    roots=ids.setdefault(summary["teacher"],set())
                    roots.add(summary["root"])
                    if len(roots)>=2:
                        fatal.setdefault("termination",dict(teacher=summary["teacher"],roots=sorted(roots)))
                else:
                    fatal.setdefault("native",dict(root=summary["root"],teacher=summary["teacher"],status=status,asset=ref))
            if advance:
                advance(ref,summary)
        refill()
    if scheduled!=len(jobs):
        interrupted=True
    return refs,dict(counts=totals,scheduled=scheduled,planned=len(jobs),stopped=interrupted,fatal=fatal)


def matrices(refs):
    """Keep only verified slots; raw witnesses and failed rows remain on disk."""
    frames={}
    statistics=Counter()
    failures=Counter()
    for ref in refs:
        q=read(checked(ref)[0])
        s=q["summary"]
        key=tuple(s[k] for k in ("root","route","fold","teacher"))
        sink=frames.setdefault(key,{})
        statistics.update(s["counts"])
        for r in q["rows"]:
            if not r["verified"]:
                failures[r["status"]]+=1
                continue
            assert r["index"] not in sink,key
            sink[r["index"]]=(r["hp"],r["potions"],r["win"],r["key"],r["steps"],len(r["deferrals"]),
                              r["max_streak"],r["opportunities"])
    return frames,statistics,failures


def scores(frames,root,route,fold,teacher,keys):
    terminal=route.get("endpoint",{}).get("terminal",False)
    key=(root["id"],route["id"],"terminal" if terminal else fold,JB if terminal else teacher)
    rows=frames.get(key,{})
    if terminal:
        if len(rows)!=1:
            return None
        label=rows[0]
        assert label[0]==route["endpoint"]["hp"]
        return [label]*len(keys)
    if len(rows)!=len(keys):
        return None
    out=[rows[i] for i in range(len(keys))]
    assert [r[3] for r in out]==keys
    return out
