"""Expose the legacy CS importer limits on six frozen real 5C Boss roots."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

from ceiling0_compat import match
from ceiling0_cs import invoke, prepare
from ceiling0_paths import DEPS, OUT, RAW, pin, read, save
from special_portfolio_data import get


def official(vocab,kind,name):
    found,unresolved=match(vocab["categories"][kind]["entries"],[name],kind)
    if unresolved:
        raise ValueError((kind,unresolved))
    return found[name][1]


def check(case,pub,prv,vocab,cat,build,folder):
    obs=pub["observation"]
    board=obs["board"]
    enc=case["enc"]
    eid=vocab["categories"]["encounter"]["entries"].index(enc)
    act,=cat["categories"]["encounter"][str(eid)]["acts"]
    cname=lambda kind,name:official(vocab,kind,name)
    belt=[None]*obs["potion_capacity"]
    for slot,name in zip(board["potion_slots"],board["potions"],strict=True):
        assert belt[slot] is None
        belt[slot]=cname("potion",name)
    spec=dict(schema=2,character="Ironclad",ascension=10,encounter=enc,seed=prv["seed_text"],
              deck=[dict(id=cname("card",c["kind"]),upgrade=c["level"]) for c in obs["deck"]],hp=board["hp"],
              max_hp=board["max_hp"],relics=[cname("relic",r) for r,_ in board["relics"]],potions=belt,act=1,act_variant=act)
    save(folder/"root.json",dict(spec=spec))
    info,receipt=invoke("solve",build,folder,1)
    if info is None:
        native_log=(folder/"solve.log").read_text(encoding="utf8",errors="replace")
        reason="Unsupported synthetic relic or potion" if "Unsupported synthetic relic or potion" in native_log else "legacy constructor refused request"
        status="legacy_import_rejected"
    else:
        status="legacy_import_not_physical"
        reason="recipe created a new native run; draw, RNG streams and full historical entrance were not restored"
    return dict(encounter=enc,id=case["id"],branch_label="admission check only",status=status,reason=reason,
                restored_physical_root=False,root=pin(folder/"root.json"),exec=receipt)


def run():
    t=perf_counter()
    build,_=prepare()
    roster=get(read(OUT/"source.json")["roster"])
    source=read(OUT/"roots.json")
    public,private=(get(source[key]) for key in ("public","oracle_private"))
    seen=set()
    cases=[]
    for case,pub,prv in zip(roster,public,private,strict=True):
        if case["win"] or case["enc"] in seen:
            continue
        assert case["seed"]==prv["seed"]
        seen.add(case["enc"])
        cases.append((case,pub,prv))
    assert len(cases)==6
    path=DEPS/"advisor-v1.7.4/vocab/v01131"
    v,c=read(path/"vocab.json"),read(path/"catalog.json")
    dest=RAW/"cs-admission"
    dest.mkdir(exist_ok=True)
    for a,_,_ in cases:
        (dest/a["enc"]).mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(lambda x:check(*x,v,c,build,dest/x[0]["enc"]),cases))
    save(OUT/"cs-admission.json",dict(records=rows,counts=Counter(r["reason"] for r in rows),elapsed=perf_counter()-t))


if __name__=="__main__":
    run()
