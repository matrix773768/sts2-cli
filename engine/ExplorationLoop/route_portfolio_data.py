"""Reconstruct public openings and audit the sealed common-key training labels."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from time import perf_counter,time

import night_portfolio_runtime as runtime
from night_portfolio_paths import keys
from pilot_portfolio_run import SETTLED,native_proof_matches
from route_portfolio_paths import ENCOUNTERS, JB, NAMES, NIGHT, OUT, P2B, P4A, RAW, checked, cutoff, digest, pin, read, save
from special_portfolio_data import get,slot

WORKERS=12


def startup():
    runtime.RAW=RAW
    runtime.start()


def opening(e):
    rt=runtime.LIVE
    w,_,_=rt.play(dict(e["job"],search=False,one_step=True,audit_root_public=True),JB)
    p=w["audit_root_public"]
    b=p["board"]
    q=b["choice"] or {}
    legal=(b["phase"]=="PlayerPlayPhase" or b["phase"]=="PlayerTurnStart" and
           q.get("kind")=="DiscardFromHandAndDraw" and bool(b["hand"]))
    assert p["deck"]==e["deck"] and b["hp"]==e["hp"] and not w["search_log"]
    assert isinstance(p["menu"],list)
    return p if b["round"]==1 and legal and p["menu"] and not b["terminal"] else None


def entry_labels(e,books):
    keyset=keys(e["id"],"3b-entry-selection",64)
    hp=[]
    pot=[]
    for name in NAMES:
        files=books[name]
        if sorted(files)!=[0,16,32,48]:
            return None,"incomplete teacher/key shard coverage"
        h=[]
        p=[]
        for first,ref in sorted(files.items()):
            x=get(ref)
            s=x["summary"]
            assert (s["teacher"],s["root"],s["route"],s["fold"])==(name,e["id"],"entrance","entry")
            if s["attempted"]!=16 or s["verified"]!=16:
                return None,"missing independently settled trial"
            assert len(x["rows"])==16
            for index,row in enumerate(x["rows"],first):
                assert row["index"]==index and row["key"]==keyset[index]
                f=row["fight"]
                if not (row["verified"] and row["status"] in SETTLED and native_proof_matches(row["proof"],f)):
                    return None,"unverified or unsettled raw proof"
                assert f["enc"]==e["encounter"] and f["entry"]==e["hp"] and f["before"]==e["before"]
                assert row["hp"]==f["hp"] and row["potions"]==f["potions"] and row["win"]==(row["hp"]>0)
                h.append(row["hp"])
                p.append(row["potions"])
        hp.append(h)
        pot.append(p)
    return dict(hp=hp,potions=pot,keys=keyset),None


def wave(task):
    number,entries,raw_refs,decisions=task
    dst=RAW/"audit"/f"wave-{number:03}.json.gz"
    stamp=digest([entries,raw_refs,decisions])
    if dst.is_file():
        q=read(dst)
        assert q["identity"]==stamp
        return pin(dst),q["summary"]
    gate={r["entry"]:r for ref in decisions for r in get(ref)["entrances"]}
    groups=defaultdict(lambda:defaultdict(dict))
    eids={e["id"] for e in entries}
    for ref in raw_refs:
        eid,role,fold,name,first=slot(ref)
        assert eid in eids and role=="entrance" and fold=="entry"
        assert first not in groups[eid][name]
        groups[eid][name][first]=ref
    rows=[]
    rejected=[]
    for e in entries:
        eid=e["id"]
        d=gate.get(eid,{})
        label,why=entry_labels(e,groups[eid])
        if label is not None:
            means=[sum(h)/64 for h in label["hp"]]
            assert means==d["means"] and NAMES[means.index(max(means))]==d["selected"]
            p=opening(e)
            if p is not None:
                rows.append(dict(id=eid,seed=e["seed"],encounter=e["encounter"],room=e["room"],hp=e["hp"],
                                 public=p,label=label,has_G=e["has_G"],refs=groups[eid]))
                continue
            why="native public boundary unavailable"
        elif d.get("public_gate"):
            why="archived public boundary gate"
        rejected.append(dict(id=eid,seed=e["seed"],encounter=e["encounter"],reason=why))
    summary=dict(accepted=len(rows),rejected=Counter(r["reason"] for r in rejected))
    save(dst,dict(identity=stamp,rows=rows,rejected=rejected,summary=summary))
    return pin(dst),summary


def run():
    t=perf_counter()
    source=read(NIGHT/"training-production.json")
    archive=read(NIGHT/"archive.json")
    manifest=(NIGHT/"assets.json").read_bytes()
    assert sha256(manifest).hexdigest()==archive["manifest"] and not archive["archive_faults"]
    assets={r["path"]:r["sha256"] for r in read(NIGHT/"assets.json")["files"]}
    teacher=read(NIGHT/"teachers.json")
    hist=read(P2B/"policy-plan.json")
    assert all(teacher[k]==hist[k] for k in ("names","policies","reference","actor","conditional","proof"))
    for name in NAMES:
        v=teacher["policies"][name]
        assert v["budget"]=="O96" and v["contract"]["actor"]=="U5313" and not v["contract"]["r_admission"]
        checked(v["weight"])
    for k in ("reference","actor","conditional","proof","physical"):
        checked(teacher[k])
    roster=get(read(NIGHT/"training-roster-00.json")["roster"])
    es=roster["entries"]
    scopes=roster["source"]["exclude"]
    roots=read(P2B/"root-plan.json")["roots"]
    sealed={r["seed"] for r in roots}
    sealed.update(r["seed"] for r in read(NIGHT/"scout-entries.json")["entries"])
    sealed.update(r["job"]["seed"] for r in read(P4A/"data-audit.json")["extra"])
    attempted=source["attempted_entries"]
    assert len({e["seed"] for e in es})==len(es)
    assert not any(e["seed"] in sealed or any(lo<=e["seed"]<lo+n for lo,n in scopes) for e in es[:attempted])
    tasks=[]
    cursor=0
    for w in source["waves"]:
        a=w["artifacts"]
        labelled={r["seed"] for p in a.get("labels",[]) for r in get(p)["roots"]}
        entries=es[cursor:cursor+w["entrances"]]
        cursor+=w["entrances"]
        refs=a.get("entry",[])
        dec=a.get("entry_decisions",[])
        assert all(assets[f["path"]]==f["sha256"] for f in refs+dec)
        tasks.append((w["number"],[dict(e,has_G=e["seed"] in labelled) for e in entries],refs,dec))
    assert cursor==attempted
    refs=[]
    tally=Counter()
    with ProcessPoolExecutor(WORKERS,initializer=startup) as pool:
        for start in range(0,len(tasks),WORKERS):
            if time()+90>=cutoff("recover"):
                break
            for r,s in pool.map(wave,tasks[start:start+WORKERS]):
                refs.append(r)
                tally.update(s["rejected"])
            save(OUT/"data-progress.json",dict(files=refs,rejections=tally,total_waves=len(tasks)))
            print("5A audited waves",len(refs),"/",len(tasks),flush=True)
    rows=[]
    for r in refs:
        rows.extend(get(r)["rows"])
    assert len({r["seed"] for r in rows})==len(rows) and not sealed.intersection(r["seed"] for r in rows)
    tallies=Counter()
    for r in rows:
        k=r["room"]
        if k in ("Elite","Boss"):
            assert r["encounter"] in ENCOUNTERS
        tallies.update([k])
    dest=RAW/"training.json.gz"
    save(dest,rows)
    save(OUT/"data-audit.json",dict(source=archive["manifest"],teacher={k:teacher[k] for k in ("policies","actor","conditional","proof")},
         elapsed=perf_counter()-t, output=pin(dest), waves=refs, verified=len(rows), rooms=tallies,
         encounters=Counter(r["encounter"] for r in rows), worlds=len(rows), without_G=sum(not r["has_G"] for r in rows),
         rejections=tally, roster=len(es), attempted=attempted, not_dispatched=len(es)-attempted,
         audited_waves=len(refs), total_waves=len(tasks), development_excluded=len(sealed)))
    print("5A complete public entries",len(rows),dict(tallies),flush=True)


if __name__=="__main__":
    run()
