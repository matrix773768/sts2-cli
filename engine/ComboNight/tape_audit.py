"""Recompute complete Act I metrics from the physical tape, including out-of-combat potion actions."""
from study import *
from collections import Counter

def verify(worlds,exe,*,simulator=None):
    run = simulate if simulator is None else simulator
    raw=run([dict(seed=w["world"],native_tape=w["tape"]) for w in worlds],exe)
    for w,a in zip(worlds,raw):
        fs=w["settled"];assert a["world"]==w["world"] and a["hash"]==w["hash"]
        assert a["settlements"]==[[f["actions"][-1][0],f["hp"]] for f in fs]
        expected=[[f["entry_step"],f["floor"],f["enc"],f["room"],f["boss"],f["entry"]] for f in fs]
        assert a["entries"][:len(fs)]==expected
        actions=[[v[0],v[1]] for f in fs for v in f["actions"]]
        assert a["actions"][:len(actions)]==actions
        if w["status"] in ("Death","Boss1Clear"):
            assert a["status"]==w["status"] and len(a["actions"])==len(actions) and len(a["entries"])==len(fs)
        else:assert a["status"]=="Open",(w["world"],w["status"],a["status"])
        assert a["drinks"][0]>=sum(f["potions"] for f in fs)
        if a["status"]!="Open":assert a["drinks"][0]==sum(f["potions"] for f in fs)
        assert a["elites"]==sum(f["room"]=="Elite" and f["win"] for f in fs)
        assert a["loss"]==sum(f["entry"]-f["hp"] for f in fs)
        assert a["gross_loss"]==sum(max(0,f["entry"]-f["hp"]) for f in fs)
        boss=next((f for f in fs if f["boss"]==1),None)
        if boss:assert a["boss_hp"]==boss["entry"]
    return raw

def gate():
    exe=binary("audit-v1");counts=Counter();begin=time.time()
    # These include independent real learning trajectories and both confirmed-calibration search policies.
    dirs=[(DATA/"g1/dev",32)]+[(DATA/"calibration-cpu"/key,4) for key in ("A","B","M")]
    for folder,num in dirs:
        for p in sorted(folder.glob("*.json.gz"))[:num]:
            ws=load(p);audits=verify(ws,exe)
            for a,w in zip(audits,ws):
                counts.update(worlds=1,actions=len(w["tape"]),settlements=len(a["settlements"]),combat_drinks=a["drinks"][0],outside_drinks=a["drinks"][1],
                    discarded=sum(a["discarded"]),boss_reached=a["boss_hp"] is not None,clear=a["status"]=="Boss1Clear")
    assert counts["worlds"]==176 and counts["settlements"]>800
    dump(OUT/"tape-audit-gate.json",dict(binary=assets.entry(exe),counts=counts,seconds=time.time()-begin))

if __name__=="__main__":gate()
