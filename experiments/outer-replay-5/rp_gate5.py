"""Production requires this engineering comparison. No measured label feeds training."""
from domain5 import *
from rp_pilot5 import *
from rp_single5 import cross,BUILD,ENEMIES,DEFAULT
from rp_query import inspect
from rp_features3 import public
from rp_check4 import accounted
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from rp_history5 import extract
from statistics import fmean
from copy import deepcopy

def invalid(call):
    try:
        call()
    except (AssertionError,ValueError,KeyError):
        return True
    raise AssertionError("negative control admitted")


def check_mismatch(lab,trial):
    q=trial["proof"]["query"]
    s=trial["proof"]["entry"]
    rejected=[]
    for change in (dict(enc="TOADPOLES_WEAK"),dict(hp=0),dict(rr_last=True),dict(rp5_no_manual=None)):
        a,=lab.glory_proof.check([p.full(trial["label"]["seed"],task="C",open=True,outer_query=dict(q,**change),paired_audit=[])])
        assert a["status"]=="UnsupportedEntry"
        rejected.append(a["reason"])
    for key in ("instances","potions","native_counters","deck","belt","max"):
        x=deepcopy(s)
        x["entered"][key]=[None]
        invalid(lambda:cross(x,q))
    invalid(lambda:cross(s,dict(q,enc=ENEMIES[(ENEMIES.index(q["enc"])+1)%3])))
    invalid(lambda:cross(s,dict(q,key=q["key"]+1)))
    return rejected


def pilot(input):
    seed,tag=input
    home=HOME/tag/str(seed)
    gate(240000000)
    root=home/"result.json"
    if root.exists():
        return read(root)
    ref,t=eng_case(seed)
    w=t["world"]
    parent=point(w)
    initial=parent["ov_pre"]
    h=home/f"run-{time.time_ns()}"
    prog=[]
    lab=Lab2(h/"live",FIX,True)
    try:
        a=inspect(lab,seed,w,parent)[-1]
        assert a==next(f["enc"] for f in w["settled"] if f["boss"]==3)
        # Natural full replay on the sealed backend and the controller condition.
        if seed==1813772708:
            replay=fixed(lab,t["seed"],w)
            assert replay["verified"] and trace_state(w)==trace_state(replay["world"])
            accounted(replay["search"],replay)
            exact=put(h/"cold.json.gz",replay)
        else:
            exact=None
        for j,k in enumerate([0,1,0] if seed==1813772708 else [0]):
            v=execute(lab,ref,FIX,"rp5-entry-control",k,h/f"natural-{j}",t)
            rec=old_record(v["ref"])
            accounted(v["profile"],rec)
            assert lab.draw is None and v["before"]==sig(initial)
            prog.append(v)
        if len(prog)>1:
            assert prog[0]["trace"]==prog[2]["trace"]!=prog[1]["trace"]
            assert prog[0]["bouts"]==prog[2]["bouts"]
    finally:
        lab.close()
    gate(200000000)
    norm=[]
    lab=Lab2(h/"single",FIX,False,BUILD)
    try:
        natural=old_record(prog[0]["ref"])
        diag=extract(lab.glory_proof,natural)
        opening=diag["rp5_opens"][0]
        trace=put(h/"witness.json.gz",diag)
        assert opening["enemy"]==a
        plan=[(a,0,"entry-control","actual-actual")]
        for enemy in ENEMIES:
            plan.extend([(enemy,k,"controlled",DEFAULT) for k in ([0,1,0] if seed==1813772708 else [0])])
        plan.extend([(a,0,"controlled",mode) for mode in ("low-no-manual","full-actual")])
        evidence=[]
        for j,(enemy,k,fold,mode) in enumerate(plan):
            item=measure(lab,t,enemy,k,fold,mode)
            z=item["label"]
            f=put(h/f"battle-{j}.json.gz",item)
            norm.append(dict(label=z,ref=f))
            if j==0:
                s=item["proof"]["entry"]
                bad=check_mismatch(lab,item)
                assert prog[0]["actor"]==z["actor"] and prog[0]["key"]==z["key"]
                body=s["initial"]["board"]
                compare=dict(board_diff=[k for k in body if body[k]!=opening["board"].get(k)],
                    inventory_diff=[k for k in s["entered"] if s["entered"][k]!=opening["inventory"].get(k)],
                    standard={k:body[k] for k in ("hp","energy","potions","potion_slots","max_hp")},
                    real={k:opening["board"][k] for k in ("hp","energy","potions","potion_slots","max_hp")},
                    natural_roster=prog[0]["bouts"][0]["mark"]["raw"],assay_roster=s["rp5"]["roster"],
                    same_actions=sig(item["proof"]["actions"])==sig([r["id"] for r in diag["rp5_trace"] if r["boss"]==3]))
                print("entrance",seed,compare,flush=True)
                assert compare["natural_roster"]==compare["assay_roster"]
            if mode==DEFAULT:
                evidence.append(z)
        if seed==1813772708:
            for e in ENEMIES:
                x,y,v=[q for q in evidence if q["enemy"]==e]
                assert x["trace"]==v["trace"] and x["key"]!=y["key"] and x["actor"]!=y["actor"]
                assert x["trace"]!=y["trace"] and x["won"]==v["won"] and x["z"]==v["z"]
                assert x["before"]==v["before"]==y["before"]
        info=dict(seed=seed,ref=ref,entrance=compare,trace=trace,actual=a,rejected=bad,cold=exact,chains=prog,
                  single=norm,novel=public(initial,w["rows"],parent["step"])["tinker_history"])
        put(root,info)
        return info
    finally:
        lab.close()


if __name__=="__main__":
    gate(350000000)
    tests()
    tag=sys.argv[1]
    home=HOME/tag
    plan=home/"plan.json"
    if not plan.exists():
        put(plan,dict(seeds=list(PILOT),source=pin(HOME/"engineering.json"),assay=pin(JOB/BUILD/"backend.json"),
             binding=pin(JOB/VERSION/"backend.json"),time=now().isoformat(),
             protocol="real + paired actual, 3 bosses, low + full actual; ABA seed 1813772708"))
    with ProcessPoolExecutor(max_workers=int(sys.argv[2])) as pool:
        rows=list(pool.map(pilot,[(seed,tag) for seed in PILOT]))
    assert set(r["actual"] for r in rows)==set(ENEMIES)
    for field in ("chains","single"):
        values=[z for r in rows for z in r[field]]
        print(field,len(values),sum(x["ref"]["bytes"] for x in values),
              sum(x["cpu"] if field=="chains" else x["label"]["play_cpu"]+x["label"]["proof_cpu"] for x in values),flush=True)
    print(put(home/"accept.json.gz",rows))
