"""Complete D96 for deployed roots, reusing all previously verified routes."""
from time import perf_counter, time

from candidates import deterministic
from runtime_audit import parity
from search_study import OUT, RAW, open_pin, pin, read, save, sha


def source_case(root):
    folder=RAW/"estimates"/root["main_stage"]
    return folder/(root["id"].replace(":","-")+".json.gz")


def finish_root(runtime, r, path, draws):
    from estimate import get, sample, verify
    start=perf_counter()
    original_path=source_case(r)
    original=read(original_path)
    assert original["id"] == r["id"] and original["native_reproduction"]
    anchor=read(open_pin(original["assets"]["candidates"]))
    first=anchor["menus"][0]
    assert r["census"]["choice"] is not None and first["has_reference"] and "chosen" in first
    retained=anchor["candidates"]
    physical={tuple(o["path"]) for o in retained}
    physical.update(tuple(o["must_deploy"]) for o in retained if "must_deploy" in o)
    additions=[o for o in deterministic(first,96) if tuple(o["path"]) not in physical]
    assert first["count"] == len(additions)+sum(z["family"]=="D96" for z in retained)+1
    result=dict(id=r["id"], source=pin(original_path), candidate_source=original["assets"]["candidates"],
                additional=additions, budget=first["count"], results={"select":[],"holdout":[]},
                verify_s={},primary_reused=(first["count"]-len(additions)+1)*2*draws)
    if additions:
        root=dict(r["job"], one_step=True, audit_capture=True, audit_root_public=True)
        native,_,_=runtime.run(root)
        m,=native["search_log"]
        parity(m,first)
        assert native["audit_root_public"] == anchor["public"]
        for split in ("select","holdout"):
            piece=path.with_name(path.name.replace(".json.gz",f".{split}.json.gz"))
            if piece.is_file():
                current=read(piece)
                assert current["source"] == result["source"] and current["id"] == r["id"]
            else:
                out,checks=[],[]
                for i in range(draws):
                    seed=sample(r,split,i)
                    for candidate in additions:
                        row,proof=get(runtime,r,candidate,seed,anchor["public"])
                        out.append(dict(row,i=i))
                        if proof: checks.append(proof)
                duration=verify(runtime,out,checks)
                current=dict(id=r["id"],source=result["source"],rows=out,proof_s=duration)
                save(piece,current)
            result["results"][split]=current["rows"]
            result["verify_s"][split]=current["proof_s"]
    result["wall_s"]=perf_counter()-start
    return result


def freeze():
    # Roots and additions come from the already frozen public census, regardless of outcomes or computer time.
    ref=OUT/"parallel-allocation.json"
    allocated=read(ref)["ids"]
    a=read(OUT/"reference-design.json")
    pilot={r["id"]:r for r in a["pilot"]}
    formal={r["id"]:r for r in a["remainder"]+a["reference_remainder"]}
    stages=[dict(r,main_stage="pilot") for r in pilot.values()]
    stages += [dict(formal[k],main_stage="formal") for k in allocated]
    usable=[r for r in stages if r["census"]["choice"] is not None]
    by={}
    for panel in ("representative","targeted"):
        for room in ("Elite","Boss"):
            by[panel,room]=[r for r in usable if r["panel"]==panel and r["job"]["room"]==room]
    priority=[]
    for panel in ("representative","targeted"):
        e,b=by[panel,"Elite"],by[panel,"Boss"]
        for i in range(max(len(e),len(b))):
            priority.extend(z[i] for z in (e,b) if i<len(z))
    target=OUT/"full-d96-contract.json"
    assert not target.exists()
    save(target,dict(rule="All original D96 candidates for fixed deployed roots; never reopen selection from a labeled result. Shared candidates keep the original paired labels.",
                     source=sha(ref), roots=priority, primary_and_independent_draws=8, freeze_epoch=time()))
    print("Public A roots for full D96",len(priority),flush=True)


if __name__ == "__main__":
    freeze()
