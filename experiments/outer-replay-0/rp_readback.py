"""Read sealed payloads back. Rebuild scheduling, public decisions, policies and accounting."""
from rp_run import *
from rp_lab import bind_end
from rp_query import keys,validate_policy
from collections import defaultdict
from copy import copy


def decode(ref):
    raw=open_pin(ref).read_bytes()
    return orjson.loads(gzip.decompress(raw) if ref["path"].endswith(".gz") else raw)


def validate_labels(payload,d):
    if "rejected_assay" in d:
        from rp_native_reject import signature
        q=payload["query"]
        a,b=q["stderr"]
        assert signature(a) and signature(a)==signature(b)
        assert d["profile"] is None and q["rejected"]==d["rejected_assay"]
        assert all(x["proof"]["verified"] for x in q["partial"])
        return
    labels=[]
    for assay in payload["query"]:
        t=assay["label"]
        pf=assay["proof"]
        assert pf["verified"] and pf["seed"]==d["seed"] and pf["arm"]=="B2-NBC"
        assert pf["actual_proof"]["status"]=="verified"
        assert pf["actual_proof"]["outer_after"]==pf["after"]
        assert t["win"]==pf["win"] and t["exit"]==pf["hp"]
        assert t["entry"]==pf["entry"]["initial"]["board"]["hp"]==pf["actual_proof"]["entry"]
        assert t["loss"]==t["entry"]-t["exit"]
        assert t.get("assigned",t["entry"])==pf["entry"]["entry_hp"]
        assert (t["key"],t["actor"])==keys(d["seed"],t["act"],t["enemy"],t["index"],t["fold"])
        assert pf["query"]["key"]==t["key"] and pf["query"]["enc"]==t["enemy"]
        assert pf["query"]["prefix"]==payload["record"]["world"]["tape"][:t["step"]]
        case=dict(act=t["act"],tier="Boss" if pf["entry"]["room"]=="Boss" else "E")
        check=validate_policy(case,dict(proof=dict(pf,seed=t["actor"]),search_offers=assay["offers"]),"o96")
        assert dict(check)==t["search"]
        labels.append(t)
    if labels:
        assert len(set(r["enemy"] for r in labels))==4 and d["profile"]["labels"]==labels
        assert fmean(x["exit"]/x.get("assigned",x["entry"]) for x in labels)==d["profile"]["ability"]
    else:
        assert d["profile"] is None


def replay_choices(archive,d,w,body):
    i=d["index"]
    selected=archive.choose() if i else None
    assert selected==body["selected"]
    policy=Rollout(archive,selected,i)
    assert policy.prefix==w["tape"][:d["prefix"]] and policy.scale==d["scale"]
    requests=body["record"]["model_requests"]
    obs=iter(requests)
    for row in w["rows"]+w.get("attempted_rows",[]):
        if row["step"]==w["steps"]:
            assert w["status"]==REFUSED and w["attempted_tape"]==[row["action"]]
        else:
            assert row["action"]==w["tape"][row["step"]] and row["mask"]!=row["action"]
        if row["ov"]["kind"]=="fixed" or d["arm"]=="A":
            assert row["action"]==row["ov"]["base"]
            continue
        a=next(obs)
        x=dict(step=row["step"],decision=row["ov"],nodes=w["maps"][row["pre"]["map"]],
                public=row["ov_pre"],legal=row["menu"],mask=row["mask"],preview=a.get("preview"),
                offers={k:row["offers"][k] for k in ("event","options","rest","shop")})
        if a.get("preview"):
            masked=copy(policy)
            masked.rng=copy(policy.rng)
            assert masked(dict(x,preview=None))[0]==a["masked"]
        assert policy(x)==(row["action"],a)
        if a.get("preview"):
            assert policy.oracle and row["ov"]["kind"]=="route"
    assert next(obs,None) is None
    if d["profile"] or "rejected_assay" in d:
        row=archive.profile_row(w,policy.cut,i,True)
        assert row and row["step"]==(d["profile"] or body["query"])["step"]
    if d["status"] in ("Death","Victory",REFUSED):
        stats=archive.admit(i,w,d["prefix"],d["profile"],selected)
        assert all(d[k]==v for k,v in stats.items())


def battle_rows(w,cut):
    result=[]
    for f,actual in zip(w["settled"],w["ov_fights"],strict=True):
        if f["entry_step"]<cut:
            continue
        assert f["enc"]==actual["enc"]
        stage=actual["entry"]["act"]
        result.append([f[k] for k in ("boss","floor","enc","room","entry","hp","win","potions")]+[stage])
    return result


def review(home,cfg,seed,arm,*,restore=False):
    h=home/arm/str(seed)
    if restore:
        entries=[pin(p) for p in sorted(h.glob("*.receipt.json"))]
        summary=dict(receipts=entries)
    else:
        if not (h/"result.json").exists():
            assert not list(h.glob("*.receipt.json"))
            return dict(seed=seed,arm=arm,summary=None,finish="not_started",stats=dict(unexpanded=None),
                        cpu=0.,wall=0.,rows=[])
        summary=read(h/"result.json")
    cap=cfg["budget"][arm]
    archive=Archive(seed,arm,cfg["version"],cfg["stream"])
    steps=0
    last_cpu=0
    rows=[]
    for i,ref in enumerate(summary["receipts"]):
        d=decode(ref)
        assert d["index"]==i and d["arm"]==arm and d["seed"]==seed
        body=decode(d["file"])
        r=body["record"]
        if d["status"]=="NativeCRejected":
            from rp_native_reject import signature
            assert r["seed"]==seed and not r["verified"] and r["status"]==d["status"]
            a,b=r["refusals"]
            assert a["requests"]==b["requests"] and a["code"]==b["code"] and a["code"]
            assert a["code"]==signature(a["stderr"])==signature(b["stderr"])
            assert (archive.choose() if i else None)==body["selected"]
            assert Rollout(archive,body["selected"],i).prefix==r["prefix"]
            assert d["cpu"]>=last_cpu and d["expansions"]==steps
            last_cpu=d["cpu"]
            archive.tapes.append([])
            rows.append(dict(index=i,cpu=d["cpu"],inside=d["inside"],status=d["status"],
                wall=d["wall"],expansions=steps,extra_cpu=r["cpu"],prefix=len(r["prefix"]),
                digest=d["file"]["sha256"],bytes=d["file"]["bytes"]))
            continue
        assert r["seed"]==seed and r["verified"] and not r["result"]["invalid"]
        w=r["world"]
        assert w["status"]==r["status"]==d["status"]
        proof=r["proof"]
        assert bind_end(w,proof["boundary"],proof["extra"])==d["stages"]
        if d["status"] in ("Death","Victory",REFUSED):
            assert check_search(r,"o96")==r["search"]
        checks=outcome(r)
        assert all(d[k]==v for k,v in checks.items() if k in d)
        validate_labels(body,d)
        replay_choices(archive,d,w,body)
        steps+=cost(d)+d.get("partial_cost",0)
        assert steps==d["expansions"] and d["cpu"]>=last_cpu
        assert d["inside"]==(steps<=cap["expansions"] and d["cpu"]<=cap["cpu"])
        last_cpu=d["cpu"]
        fights=battle_rows(w,d["prefix"])
        post=w["ov_end"]
        total_transitions=d["steps"]-d["prefix"]
        row={k:v for k,v in d.items() if k not in ("changes","profile","file")}
        menus=[r for r in w["rows"] if r["ov"]["kind"]!="fixed"]
        active=[r for r in menus if r["step"]>=d["prefix"]]
        row["menu_work"]=[len(menus)-len(active),len(active)]
        if body["selected"]:
            row["branch"]=dict(kind=active[0]["ov"]["kind"],act=active[0]["ov_pre"]["act"],
                floor=active[0]["ov_pre"]["floor"],hp=active[0]["ov_pre"]["hp"],
                guided=bool(body["selected"].get("profiles"))) if active else None
        initial=1 if i==0 else 0
        row.update(changed=len(d.get("changes",[])),suffix_changes=[k for t,k,*_ in d.get("changes",[]) if t>=d["prefix"]],
            bytes=d["file"]["bytes"],digest=d["file"]["sha256"],tape=sig(w["tape"]),
            fights_detail=fights,deck_size=len(post["deck"]),n_relics=len(post["relics"]),
            build=group(post),physical=total_transitions,natural=initial)
        if d["profile"]:
            profile=d["profile"]
            if not restore and cfg.get("split"):
                from rp_model import encode
                state=next(x["ov_pre"] for x in w["rows"] if x["step"]==profile["step"])
                row["training"]=dict(seed=seed,id=sig([seed,w["tape"][:profile["step"]]]),
                    features=encode(state,profile["act"]),act=profile["act"],floor=profile["floor"],
                    labels={v["enemy"]:[v["exit"]/v["assigned"],float(v["win"])] for v in profile["labels"]})
            row["test"]={k:v for k,v in profile.items() if k!="labels"}
            row["tests"]=[[v["enemy"],v["entry"],v["exit"],v["win"],v["potions"],v["physical"],
                v["search"]["transitions"],sum(v["search"].get(u+"_transitions",0) for u in ("b","c")),
                sum(v["search"].get(u+"_verified",0) for u in ("b","c")),v["cpu_run"],v["cpu_proof"],
                v.get("assigned",v["entry"])]
                for v in profile["labels"]]
        rows.append(row)
    if restore:
        if (h/"result.json").exists():
            original=read(h/"result.json")
            assert original["receipts"]==entries and original["stats"]==archive.stats()
        return archive,entries,last_cpu,steps,rows[-1]["wall"] if rows else 0.
    assert summary["stats"]==archive.stats() and summary["expansions"]==steps
    assert not any(r["status"]=="Victory" for r in rows[:-1])
    return dict(seed=seed,arm=arm,summary=pin(h/"result.json"),finish=summary["finish"],
                stats=summary["stats"],cpu=summary["cpu"],wall=summary["wall"],rows=rows)


def unit_audit(args):
    home,cfg,seed,arm=args
    try:
        return review(home,cfg,seed,arm)
    except Exception:
        print("Readback failed",seed,arm,traceback.format_exc(),flush=True)
        raise


def audit(name,label,workers):
    home=JOB/"panels"/name
    manifest=read(home/"complete.json")
    cfg=decode(manifest["plan"])
    expected={(seed,arm) for seed in cfg["seeds"] for arm in cfg["arms"]}
    assert not (home/"quarantine.json").exists()
    published=[x for x in manifest["results"] if x]
    assert len(manifest["results"])==len(expected)
    assert expected.issuperset({(x["seed"],x["arm"]) for x in map(decode,published)})
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows=list(pool.map(unit_audit,[(home,cfg,s,a) for s,a in sorted(expected)]))
    assert sorted(r["summary"]["sha256"] for r in rows if r["summary"])==sorted(r["sha256"] for r in published)
    for s in cfg["seeds"]:
        starts=[x["rows"][0].get("tape") for x in rows if x["seed"]==s and x["rows"]]
        assert len(set(starts))<=1
    print(put(JOB/"audit"/(label+".json.gz"),dict(config=cfg,groups=rows,manifest=pin(home/"complete.json"))))


if __name__=="__main__":
    audit(sys.argv[1],sys.argv[2],int(sys.argv[3]))
