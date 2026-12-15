"""Projection checks on historical, fully replayable examples only."""
from domain3 import *
from rp_chain import point,old_record,put
from rp_features3 import public,structure,digest
from rp_archive import group
from copy import deepcopy


def cases():
    tinker=read(TWO/"results/paired/turning.json.gz")
    variants=[]
    for k,t in sorted(tinker["branches"].items()):
        r=old_record(t["ref"])
        assert r["verified"]
        w=r["world"]
        t0=point(w)
        s=t0["ov_pre"]
        x=public(s,w["rows"],t0["step"])
        assert x["tinker_history"][-1]==k.lower()
        variants.append(dict(key=k,origin=t["ref"],features=x,prior=group(s),mechanism=structure(x),
                             projected=digest(x["cards"]),token=digest(x)))
    assert len({x["prior"] for x in variants})==1
    assert len({x["mechanism"] for x in variants})==4
    assert len({x["token"] for x in variants})==4
    # Intervene on projections only. None of these perturbations become game states.
    x=variants[0]["features"]
    original=digest(x)
    fields=[]
    for name in ("cost","base_cost","level","target","card_type","variables","cost_modifiers",
                 "enchantments","affliction","block","damage","keywords","tags","replay"):
        y=deepcopy(x)
        y["cards"][0][name]=["test"]
        assert digest(y)!=original and structure(y)!=structure(x)
        fields.append(name)
    for name in ("counters","belt","potions","tail","fairy","hp","cap","gold","tinker_history"):
        y=deepcopy(x)
        y[name]=["test"]
        assert digest(y)!=original
        fields.append(name)
    hidden=deepcopy(s)
    hidden["rp_rng"]=1234
    hidden["future"]=[901]
    assert public(hidden,w["rows"],t0["step"])==variants[-1]["features"]
    snapshots=[]
    for name,seed,floors in [("repeat",1729382901,[31,38]),("historical",1814451841,[42,44])]:
        file=TWO/f"results/growth/{name}.json.gz"
        for floor in floors:
            row=next(v for v in read(file) if v["seed"]==seed and v["floor"]==floor)
            obs=public(row["x"],[],0)
            snapshots.append(dict(features=obs,origin=file.name,seed=seed,floor=floor,
                observed_energy=row["energies"],input_hash=digest(obs),group=structure(obs)))
    before,after,rest,camp=snapshots
    swift=lambda z:any(["Swift",2] in c["enchantments"] for c in z["features"]["cards"] if c["kind"]=="AggressionCard")
    assert not swift(before) and swift(after)
    assert rest["features"]["cards"]==camp["features"]["cards"]
    assert rest["features"]["counters"]!=camp["features"]["counters"]
    assert rest["observed_energy"]!=camp["observed_energy"]
    return dict(variants=variants,snapshots=snapshots,fields=fields,no_id=True,
                energy="Precombat relics, native counters and flags are inputs. Energy from the later board is a diagnostic only.")


if __name__=="__main__":
    check()
    print(put(JOB/"checks/features.json",cases()))
