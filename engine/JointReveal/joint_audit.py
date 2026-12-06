"""Bind archived deterministic endpoints and natural C to verified J-B-O96 outcomes."""
from collections import Counter,defaultdict
from itertools import chain
from time import perf_counter

from joint_paths import OUT,RAW,SEARCH1,SEARCH2,SEARCH21,ROOMS,open_pin,pin,read,save,sha
from draw_fit import state
from general_cache import generated,load,previous,verified_labels
from pipeline import digest
from runtime_audit import JB_SHA,identity


def action_tape(fight):
    return [q[1] for q in fight["actions"]]


def audit_endpoint(route,samples):
    established=route.get("endpoint") or route.get("public_endpoint")
    path=route["path"]
    assert path and samples
    d=len(path)-1
    endpoints=[]
    for row in samples:
        f=row["fight"]
        assert row["verified"] and row["proof"]["status"]=="verified"
        assert action_tape(f)[:len(path)]==path
        if established is not None and established.get("terminal"):
            assert f["hp"]==established["hp"] and len(f["actions"])==len(path)
            endpoints.append(dict(terminal=True,hp=f["hp"]))
        else:
            before=[(step,c) for step,c in f["cs"] if step<=d]
            if not before and established is None and len(f["actions"])==len(path):
                endpoints.append(dict(terminal=True,hp=f["hp"]))
            else:
                assert len(before)==1 and before[0][0]==d
                endpoints.append(before[0][1])
    end=endpoints[0]
    assert all(x==end for x in endpoints)
    if established is not None:assert end==established
    return end,"recipe_and_replay" if established is not None else "verified_native_tape"


def audit():
    t=perf_counter()
    cov=read(SEARCH21/"coverage.json")
    replay=state(cov["feature"])["cache"]
    frozen=identity()
    assert frozen["weight"]["sha256"]==JB_SHA and replay["frozen"]==frozen["weight"]
    assert replay["production"]==sha(SEARCH2/"production-main.json")
    assert replay["old_receipt"]==sha(SEARCH1/"feature-index.json")
    registry={x["root"]["id"]:x for z in replay["records"].values() for x in z}
    trace={r["id"]:r for r in read(SEARCH2/"features-main.json")["roots"]}
    counts=Counter()
    native=[]
    c_roots=[]
    days=defaultdict(set)
    all_natural=set()
    index=[]
    for i,atom in enumerate(chain(previous(False),generated(read(SEARCH2/"production-main.json"))),1):
        root=atom["root"]
        rid=root["id"]
        expect=registry.pop(rid)
        manifest=trace[rid]
        split=atom["split"]
        assert split==expect["split"]==manifest["split"]
        days[split].add(root["seed"])
        assert verified_labels(atom)==expect["folds"]
        pack=atom["recipe"]
        deck=pack["deck"]
        assert deck and isinstance(deck[0],dict)
        if atom["kind"]=="natural":
            raw=load(atom["source"])
            f=raw["natural_fight"]
            assert pack["native_verified"] and pack["proof"]==digest(f)
            assert (f["hp"],f["win"],f["potions"])==tuple(pack["end"][k] for k in ("hp","win","potions"))
            assert action_tape(f)[root["node"]:]==root["tape"]
            # Compact fights use an entry step local to the restored job.
            case=(root["seed"],int(rid.split(":")[1]))
            assert case not in all_natural
            all_natural.add(case)
            assert split=="train"
            counts[f"natural_fights/{root['room']}"]+=1
            if f["cs"]:
                record=dict(root=root,board=f["cs"],deck=deck,ending=pack["end"],source=atom["source"],proof=pack["proof"])
                native.append(record)
                counts[f"natural_C/{root['room']}"]+=len(f["cs"])
            else:counts["natural_without_C"]+=1
        else:
            assert pack["public"]["deck"]==deck
            use={name:[] for name in expect["det"]}
            for rows in atom["folds"].values():
                for a in rows:
                    if a["candidate"] in use:use[a["candidate"]].append(a)
            candidates=[]
            for d in (x for x in atom["routes"] if x["id"] in expect["det"]):
                end,mode=audit_endpoint(d,use[d["id"]])
                # A deterministic terminal is true realized HP, with no learned state.
                terminal=end.get("terminal",False)
                counts[f"{split}/"+("terminal" if terminal else "C")]+=1
                counts[mode]+=1
                candidates.append(dict(id=d["id"],board=end,path=d["path"],source=mode,proofs=len(use[d["id"]])))
            assert len(candidates)==len(expect["det"])
            if candidates:c_roots.append(dict(root=rid,deck=deck,candidates=candidates))
        counts[f"{split}/roots"]+=1
        counts[f"{split}/R"]+=len(expect["actions"])
        counts[f"{split}/D"]+=len(expect["det"])
        index.append(dict(id=rid,split=split,source=atom["source"],recipe=atom["recipe_pin"],
                          kind=atom["kind"],room=root["room"]))
        if i%512==0: print("audited roots",i,"natural fights",len(native),flush=True)
    assert not registry and days["train"].isdisjoint(days["dev"])
    assert (counts["train/roots"],counts["dev/roots"],counts["train/R"],counts["train/D"])==(4249,512,6736,5752)
    assert all(counts["natural_C/"+q]>0 for q in ROOMS)
    out=RAW/"audited-C-sites.json.gz"
    save(out,dict(deterministic=c_roots,natural=native,roots=index))
    save(OUT/"data-audit.json",dict(chosen=pin(out),predecessor_features=cov["source"],probability_features=cov["feature"],
         identity=frozen,research_engine=read(SEARCH1/"build.json")["binary"],counts=counts,
         worlds={k:len(v) for k,v in days.items()},seconds=perf_counter()-t))
    print("audit",counts,flush=True)


if __name__=="__main__":audit()
