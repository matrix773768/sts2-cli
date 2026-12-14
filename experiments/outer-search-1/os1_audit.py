"""Read back each sealed natural record, re-evaluate choices, check B/C coverage."""
from os1_run import home,JOB,pin,read,open_pin,sig,fixed,active,save,orjson,sha256,sys
from os1_policy import act,cards
from collections import Counter
import gzip


def load(name,seed):
    folder=home(name)
    ref=orjson.loads((folder/f"{seed}.receipt.json").read_bytes())
    p=folder/f"{seed}.json.gz"
    art=ref["file"]
    assert art["path"]==p.relative_to(JOB.parents[2]).as_posix()
    blob=p.read_bytes()
    assert len(blob)==art['bytes'] and sha256(blob).hexdigest()==art["sha256"]
    case=orjson.loads(gzip.decompress(blob))
    assert case["spec"]==ref["spec"] and case["seed"]==seed==ref["seed"]
    w,=case["worlds"]
    assert w["seed"]==seed and w["metrics"]==ref["metrics"]
    assert int(w["full"])==ref["full"] and int(w["resolved"])==ref["effective"]
    assert w["status"]==ref["status"]
    return w,case["gate"],ref


def summarize(w,gate,policy,ref):
    k=w["seed"]
    summary=dict(seed=k,ok=w["resolved"],full=w["full"],status=w["status"],fingerprint=ref["file"]["sha256"])
    if not w['resolved']:
        if "quarantine" in w:
            open_pin(w["quarantine"])
        return summary
    assert w['full'] and w['status'] in ("Death","Boss2Clear")
    met=w["metrics"]
    assert met["clear2"]==int(w["status"]=="Boss2Clear") and met["clear2"]<=met.get("reach2",0)<=met["clear1"]
    assert w["verified"]["digest"]==ref["digest"]
    tape=w["tape"]
    proof=w["verified"]
    rejected=Counter(r[0] for r in proof["rejected"])
    counts={}
    for kind in ("b","c"):
        sets=proof["tapes"][kind+"_receipts"]
        n=sum(len(r[2]) for r in sets)
        assert n==proof["counts"].get(kind+"_passed",0)==w['metrics_search'].get(kind+"_verified",0)
        assert n+rejected[kind+"_receipts"]==w["metrics_search"].get(kind+"_samples",0)
        assert all(0<=r[0]<len(tape) for r in sets)
        counts[kind]=n
    decisions={r['step']:r for r in w['decisions']}
    menus={m['step']:m for m in w['menus']}
    first=None
    shift=Counter()
    values=[]
    router=None
    if policy and policy["method"]=="router":
        from os1_router import Router
        router=Router(policy,gate)
    elif policy and policy["method"]=="branch":
        from os1_branch import Branch
        router=Branch(policy,gate)
    for step,a,f,kind,b,j,h,btxt,txt in w["choices"]:
        assert tape[step]==j
        if policy is not None:
            r=decisions[step]
            assert [r['kind'],r['base'],r['choice']]==[kind,b,j]
        else:
            assert b==j
        if kind!="card":
            assert b==j
            continue
        m=menus[step]
        assert m['public']['act']==a and m['decision']['base']==b
        projection=cards(m)
        if projection is None:
            assert b==j
            continue
        ids,opts=projection
        if policy is not None:
            assert (j,decisions[step])==(router.decide(m) if router else act(m,policy,gate))
        cb,cc=opts[ids.index(b)][0],opts[ids.index(j)][0]
        values.append([f,cb,cc])
        if b!=j:
            if not first:
                first=dict(first=step,base=b,alt=j,root=sig(m),prefix=sig(tape[:step]),act=a,floor=f,from_card=cb,to_card=cc)
            shift["add" if cb=="-" else "skip" if cc=="-" else "swap"]+=1
    assert sum(shift.values())==w["overrides"]
    if gate is not None:
        t=gate["first"]
        assert sig(menus[t])==gate["root"] and sig(tape[:t])==gate["prefix"]
        if gate["arm"]=="first":
            assert w["overrides"]==1 and first["first"]==t
        else:
            assert (first is None or first["first"]>t) and tape[t]==gate["base"]
    return dict(summary,win=met["clear2"],reach=met.get("reach2",0),act1=met["clear1"],
         hp=w["ending"][2],steps=len(tape),deck=met["deck"],skips=met.get("card_skip",0),
         fires=met.get("smith",0),fights=w["fights"],shift=shift,first=first,
         offers=values,overrides=w['overrides'],tape=sig(tape),proof=counts,rejected=sum(rejected.values()),
         o96=w['metrics_search']['roots'],chosen=router.committed if router else None)


def audit(name):
    active()
    out=JOB/"audits"/(name+".json.gz")
    if out.is_file():
        return
    folder=home(name)
    result=read(folder/"result.json")
    assert open_pin(result["plan"])==folder/"plan.json"
    p=read(folder/"plan.json")
    spec=p["spec"]
    model=read(open_pin(spec["model"])) if spec["model"] else None
    rows=[]
    for i,seed in enumerate(p["seeds"]):
        if i%128==0:
            active()
        w,gate,r=load(name,seed)
        assert spec==r["spec"] and gate==p["gates"].get(str(seed))
        rows.append(summarize(w,gate,model,r))
    assert len(rows)==len(list(folder.glob("*.receipt.json")))==result["families"]
    assert len(rows)==len(list(folder.glob("*.json.gz")))
    assert sum(r["ok"] for r in rows)==result["effective"]
    assert sum(r["full"] for r in rows)==result["full"]
    save(out,dict(name=name,plan=result["plan"],result=pin(folder/"result.json"),rows=rows))
    print(name,len(rows),sum(r.get('win',0) for r in rows),"wins",flush=True)


if __name__=="__main__":
    for name in sys.argv[1:]:
        audit(name)
