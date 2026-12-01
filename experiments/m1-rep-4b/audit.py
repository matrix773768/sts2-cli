"""Aggregate the frozen production ledger. A window ends on a committed PPO boundary."""
from collections import Counter, defaultdict
import csv
import math
import numpy as np
from common import *
from metrics import measures
from online_pool import retain
import runpy
quotas = runpy.run_path(str(REPO/"engine/Curriculum/train.py"))["quotas"]


def unpack(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def world(key):
    return int(key.split("/", 1)[0])


def coverage(roots):
    return dict(n=len(roots), worlds=len({world(r["id"]) for r in roots}),
                act=Counter(r["act"] for r in roots), boss=Counter(r["boss"] for r in roots))


def combine(groups):
    result = {}
    for key, rows in groups.items():
        n, v, y, a, va, vy, mse = np.array(rows).T
        avg = lambda x: float(np.average(x, weights=n))
        var_a = avg(va + (a - avg(a))**2)
        var_y = avg(vy + (y - avg(y))**2)
        result[key] = dict(n=int(sum(n)), prediction=avg(v), target=avg(y), advantage_mean=avg(a),
                           advantage_sd=math.sqrt(var_a), mse=avg(mse),
                           ev=1-var_a/var_y if var_y > 1e-14 and np.isfinite(var_y) else None)
    return result


def natural_bounds(row, evidence, replay):
    n = row["attempts"]["A"]
    st = row["statuses"]["A"]
    invalid = n - st.get("Death",0) - st.get("Victory",0)
    seen = [len({world(r["id"]) for r in evidence if r["boss"]==i}) for i in range(1,5)]
    # The frozen event gate requires act_index > 1. The A10 final Boss follows
    # the penultimate Boss directly, with no intervening Crystal Sphere room.
    assert invalid == st.get('Unresolved("CrystalSphereDigMenu")',0)
    seen[0] += invalid
    seen_hi = [seen[0], min(n,seen[1]+invalid), seen[2], seen[3]]
    later = [len({world(r["id"]) for r in evidence if r["act"]>=i}) for i in (2,3)]
    later[0] += invalid
    passed = [*later, seen[3], st.get("Victory",0)]
    data = {"reach2":[later[0],seen_hi[0]],"reach3":[later[1],seen_hi[1]]}
    for i in range(4):
        data[f"seen{i+1}"]=[seen[i],seen_hi[i]]
        data[f"pass{i+1}"]=[passed[i],seen_hi[i]]
    if replay:
        exact = measures(replay["A"])
        for i in range(4):
            for label, field in (("seen","seen"),("pass","passed")):
                k=f"{label}{i+1}"; actual=exact[field][i]
                assert data[k][0]<=actual<=data[k][1]
                data[k]=[actual,actual]
        for i in (2,3):
            k=f"reach{i}"; actual=exact["reach"][i-1]
            assert data[k][0]<=actual<=data[k][1]
            data[k]=[actual,actual]
    return data


def summary(rows, replay, prev, bounds):
    status={t:Counter() for t in "ABC"}
    acts={t:Counter() for t in "ABC"}
    diag=defaultdict(list); strata=defaultdict(list)
    natural=[]; limits=defaultdict(lambda:[0,0]); starts=Counter(); timers=Counter()
    norms=[]; parity=[]; totals=Counter()
    for r in rows:
        u=r["update"]; rep=replay.get(u)
        for t in "ABC":
            status[t].update(r["statuses"][t]); acts[t].update(r["acts"][t])
            totals["eligible_"+t]+=r["admitted"][t]
        totals["executed"]+=r["executed"]; totals["selected"]+=r["effective"]
        totals["prefix_steps"]+=r["prefix_steps"]
        for key in ("collect_s","checkpoint_s"):
            timers[key]+=r[key]
        timers["replay_worker_s"]+=r["curriculum"]["replay_worker_s"]
        starts.update({k:x["n"] for k,x in r["curriculum"]["starts"].items()})
        for key, d in r["diagnostics"].items():
            avar=d["advantage_sd"]**2
            # Undefined EV in the original implies target variance <= 1e-14.
            vy=0. if d["ev"] is None else avar/(1-d["ev"]) if d["ev"]!=1 else np.nan
            diag[key].append([d["n"],d["prediction"],d["target"],d["advantage_mean"],avar,vy,d["mse"]])
        if rep:
            natural.extend(rep["A"])
            for k,v in rep["groups"].items(): strata[k].append(v)
            timers["reaudit_parse_s"]+=rep["parse_s"]
        for k,(lo,hi) in bounds[u].items():
            limits[k][0]+=lo;limits[k][1]+=hi
        norms.extend(r["ppo"]["gradient_norms"]);parity.append(r["ppo"]["parity"])
    n=sum(status["A"].values())
    return dict(first=rows[0]["update"],last=rows[-1]["update"],total=rows[-1]["total"],
                wall_s=rows[-1]["wall_s"],span_s=rows[-1]["wall_s"]-prev,
                throughput=totals["selected"]/(rows[-1]["wall_s"]-prev),counts=totals,
                attempts={k:sum(v.values()) for k,v in status.items()},statuses=status,acts=acts,
                starts=starts,timers=timers,diagnostics=combine(diag),replayed_strata=combine(strata),
                natural_A_replay=measures(natural),natural_A_bounds=limits,
                natural_A_conditional_bounds=[
                    [limits[f"pass{i}"][0]/limits[f"seen{i}"][1] if limits[f"seen{i}"][1] else None,
                     min(1.,limits[f"pass{i}"][1]/limits[f"seen{i}"][0]) if limits[f"seen{i}"][0] else
                     (min(1.,limits[f"pass{i}"][1]) if limits[f"seen{i}"][1] else None)] for i in range(1,5)],
                natural_A_denominator=n,ppo={k:float(np.mean([r["ppo"][k] for r in rows]))
                                           for k in ("kl","clip_fraction","entropy","policy","mse")},
                grad=dict(n=len(norms),mean=float(np.mean(norms)),p95=float(np.quantile(norms,.95)),
                          maximum=max(norms),clipped=sum(v>.7 for v in norms)),
                parity_max=max(parity),min_admission=min(r["admission"] for r in rows))


def main():
    source=load(paths()["start"])["state"]
    fixed=unpack(REPO/"experiments/m1-rep-4a1/fixed.json.gz")["roots"]
    fixed={r["id"]:r for r in fixed}
    rows=[read(p) for p in sorted(RUN.glob("update-*.json"))]
    reps={r["update"]:r for r in unpack(HERE/"retained-rollouts.json.gz")}
    end=read(RUN/"run-ended.json"); index=read(HERE/"checkpoints.json")
    cp={v["update"]:v for v in index.values()}
    roots=source["online_roots"]; start_pool=coverage(roots)
    seed=source["seed"]; cursor=source["total"]
    windows=defaultdict(list); bounds={}; pool_curve=[]; uses=defaultdict(Counter)
    metadata={r["id"]:(r["act"],r["boss"]) for r in roots}
    for r in fixed.values(): metadata[r["id"]]=(r["act"],r["boss"])
    new_boss=Counter();evict_boss=Counter();new_act=Counter();evict_act=Counter()
    donor_worlds=set()
    for u,r in enumerate(rows,source["update"]+1):
        assert u==r["update"] and r["total"]==cursor+4096 and r["effective"]==4096
        assert {t:quotas(cursor+4096)[t]-quotas(cursor)[t] for t in "ABC"}==r["goal"]
        assert all(sum(r["acts"][t].values())==r["goal"][t]<=r["admitted"][t] for t in "ABC")
        assert all(sum(r["statuses"][t].values())==r["attempts"][t] for t in "ABC")
        assert len(r["ppo"]["gradient_norms"])==12
        c=r["curriculum"]; cur={x["id"]:x for x in roots}
        assert len(cur)==c["committed_before"]
        for label,x in c["starts"].items():
            task,src=label.split("/"); bank=cur if src=="dynamic" else fixed
            ac=Counter()
            for key,n in x["roots"].items():
                ent=bank[key]
                assert task=="C" or ent["act"]>=2 or ent["boss"]>0
                assert src=="fixed" or n==1
                ac[str(ent["act"])]+=n
            assert sum(x["roots"].values())==x["n"] and ac==x["acts"]
            assert len({world(k) for k in x["roots"]})==x["worlds"]
            uses[label].update(x["roots"])
        additions=[dict(id=k,act=a,boss=b) for k,a,b,_ in c["new_entries"]]
        for ent in additions:
            k=ent["id"]; assert seed<=world(k)<seed+r["attempts"]["A"] and k not in metadata
            metadata[k]=(ent["act"],ent["boss"]); donor_worlds.add(world(k))
        bounds[u]=natural_bounds(r,additions,reps.get(u))
        roots=retain(roots,additions)
        added_ids={x["id"] for x in additions}
        now={x["id"] for x in roots}; removed=(cur.keys()|added_ids)-now
        new_boss.update(x["boss"] for x in additions); new_act.update(x["act"] for x in additions)
        evict_boss.update(metadata[k][1] for k in removed); evict_act.update(metadata[k][0] for k in removed)
        state=coverage(roots); assert {str(k):v for k,v in state["act"].items()}==c["retained"]
        seed+=r["attempts"]["A"]; cursor=r["total"]
        if u in cp:
            assert hashlib.sha256(json.dumps([x["id"] for x in roots]).encode()).hexdigest()==cp[u]["pool_order_sha256"]
            assert seed==cp[u]["next_seed"]
        pool_curve.append(dict(total=cursor,wall_s=r["wall_s"],**state,added_boss=dict(new_boss),
                               evicted_boss=dict(evict_boss),new_worlds=len(donor_worlds)))
        windows[int(r["wall_s"]//1800)].append(r)
    failed=reps.pop(rows[-1]["update"]+1)
    assert len(reps)==201 and failed["selected_before_guard"]==4096 and (RUN/"STOP_AFTER_UPDATE").exists()
    assert not (RUN/"first-natural-A").exists()
    dev=read(HERE/"dev-curve.json"); by_window=[];prev=0.
    for group in windows.values():
        s=summary(group,reps,prev,bounds); prev=s["wall_s"]
        by_window.append(s)
    all_s=summary(rows,reps,0.,bounds)
    use_summary={}
    for label,c in uses.items():
        boss={}
        for stage in range(5):
            vals=[(k,n) for k,n in c.items() if metadata[k][1]==stage]
            if vals:
                top=max(vals,key=lambda x:x[1])
                boss[stage]=dict(uses=sum(n for k,n in vals),roots=len(vals),top=top)
        use_summary[label]=dict(n=c.total(),worlds=len({world(k) for k in c}),used_roots=len(c),
                                acts={a:sum(n for k,n in c.items() if metadata[k][0]==a) for a in (1,2,3)},boss=boss)
    raw=list(csv.DictReader((RUN/"resources.csv").open(encoding="utf-8-sig")))
    resource={}
    for k in raw[0]:
        if k=="utc":continue
        vals=[]
        for row in raw:
            try: vals.append(float(row[k]))
            except (ValueError,TypeError):pass
        if vals:resource[k]=dict(samples=len(vals),mean=float(np.mean(vals)),min=min(vals),max=max(vals))
    gz(HERE/"pool-history.json.gz",pool_curve)
    gz(HERE/"root-usage.json.gz",dict(uses=uses,metadata=metadata))
    gz(HERE/"update-metrics.json.gz",[{k:v for k,v in r.items() if k!="curriculum"} for r in rows])
    ds=unpack(HERE/"dev-episodes.json.gz")
    save(HERE/"training-audit.json",dict(all=all_s,windows=by_window,
        start_pool=start_pool,end_pool=coverage(roots),fixed_pool=coverage(list(fixed.values())),
        unique_new_worlds=len(donor_worlds),new_boss=new_boss,evicted_boss=evict_boss,new_act=new_act,evicted_act=evict_act,
        uses=use_summary,failed=failed,seed_range=[source["seed"],seed],resources=resource,
        dev_steps=sum(e[6] for d in ds for e in d["episodes"]),dev_cost=sum(d["eval_s"] for d in dev),
        max_dev_nonreal=max(d["nonreal"] for d in ds),resource_samples=len(raw),
        end=end,actual_throughput=all_s["counts"]["selected"]/end["elapsed_s"],
        archive_bytes=sum(v["bytes"] for v in index.values()),archive_files=len(index)))
    print(all_s["attempts"],all_s["statuses"],flush=True)


if __name__=="__main__": main()
