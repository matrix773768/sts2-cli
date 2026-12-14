"""Read-only first-difference audit. Never carry an outcome beyond a different action."""
from night import *
from collections import Counter
import gzip, orjson
from agent3 import initialize
import rl2_rollout as roll


def history():
    index=TWO/"external-index.json.gz"
    assert sha256(index.read_bytes()).hexdigest()==read(TWO/"archive.json")["index_sha256"]
    return {r["path"]:r for r in read(index)}


def get(index,path):
    return index[path.relative_to(ASSET).as_posix()]


def surviving():
    folder=JOB/"panels/check-legacy"
    refs={}
    invalid={}
    for p in sorted(folder.glob("*.receipt.json")):
        item=read(p)
        seed=item["seed"]
        ref=item["file"]
        assert p.name==f"{seed}.receipt.json" and seed not in refs and seed not in invalid
        assert ref["path"]==(folder/f"{seed}.json.gz").relative_to(ASSET).as_posix()
        blob=(ASSET/ref["path"]).read_bytes()
        digest=sha256(blob).hexdigest()
        assert len(blob)==ref["bytes"]
        if digest!=ref["sha256"]:
            assert blob and not any(blob)
            invalid[seed]=dict(expected=ref["sha256"],actual=digest,size=len(blob))
        else:
            refs[seed]=ref
    return refs,invalid


def audit(source,refs):
    initialize(dict(mode="greedy",model=pin(JOB/"models/M3.json")))
    model=roll.native.POLICY
    assert model["alpha"]==.3 and model["method"]=="mask"
    all_seeds=[]
    status=Counter()
    eligible=Counter()
    changed=Counter()
    first=Counter()
    differences=[]
    bare=0
    for ref in refs:
        data=orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))
        r,=data["worlds"]
        seed=r["seed"]
        assert seed==data["seed"] and data["spec"]["name"]==source
        assert data["spec"]["mode"]=="legacy" and r["full"]
        all_seeds.append(seed)
        status[r["status"]]+=1
        if not r["resolved"]:
            assert r["status"]=="ActionLimit"
            continue
        assert r["reward"]["replayed"] and r["status"] in ("Death","Boss2Clear")
        roll.current_seed=seed
        first_found=False
        bare_found=False
        for m in r["menus"]:
            step=m["step"]
            base_id=m["decision"]["base"]
            assert base_id==r["tape"][step]
            pick,d=roll.decide(m,model,None)
            if d["reason"]!="greedy":
                assert pick==base_id
                continue
            k=d["kind"]
            eligible[k]+=1
            if pick!=base_id:
                changed[k]+=1
                if not first_found:
                    first[k]+=1
                    differences.append([seed,step,k,base_id,pick,r["status"]])
                    first_found=True
            if not bare_found and roll.decide(m,dict(model,alpha=0.),None)[0]!=base_id:
                bare_found=True
                bare+=1
    assert len(set(all_seeds))==len(all_seeds)
    resolved=status["Boss2Clear"]+status["Death"]
    at_risk=sum(d[-1]=="Boss2Clear" for d in differences)
    may_save=len(differences)-at_risk
    return dict(source=source,sha256=sha256(orjson.dumps([r["sha256"] for r in refs])).hexdigest(),
        status=status,eligible=eligible,changed=changed,first=first,diverge=len(differences),
        bare_diverge=bare,resolved=resolved,base_wins_at_risk=at_risk,base_losses_may_save=may_save,
        conditional_delta_limits=[-at_risk/resolved,may_save/resolved],differences=differences)


def publish(filename,result):
    path=HOME/filename
    raw=orjson.dumps(result,option=orjson.OPT_SORT_KEYS|orjson.OPT_INDENT_2)+b"\n"
    if path.exists():
        assert path.read_bytes().replace(b"\r\n",b"\n")==raw,filename
    else:
        with path.open("xb") as f:
            f.write(raw)


if __name__=="__main__":
    index=history()
    folder=HISTORY/"panels/det-legacy"
    plan=read(open_pin(get(index,folder/"plan.json")))
    assert len(plan["seeds"])==1024
    checks={}
    for name,refs in [
        ("check-legacy",list(surviving()[0].values())),
        ("det-legacy",[get(index,folder/f"{s}.json.gz") for s in plan["seeds"]])]:
        checks[name]=audit(name,refs)
        print(name,{k:v for k,v in checks[name].items() if k!="differences"},flush=True)
    publish("replay.json",checks)
