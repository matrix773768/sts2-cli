"""Verify experiment coverage, routing, distributions, original weights and evidence digests."""
from run import *
import math
import ast
from collections import Counter,defaultdict

def verify():
    start=time.monotonic()
    bank=read(HERE/"roots.json");actions=bank["actions"];lock=read(HERE/"lock.json")
    before=dict(B=sha(B/"latest.pt"),Bweights=sha(B/"capacity.bin"),F=sha(REPO/"experiments/m1-core-fw5/A/latest.pt"),Fweights=sha(F),
                B_engine=sha(REP),F_engine=sha(FW5),mixed=sha(MIX))
    assert all(lock[k]==v for k,v in before.items())
    assert len(read(HERE/"homogeneous.json"))==48
    refs={(r["seed"],r["arm"],r["sample"]):r for r in read(HERE/"reference.json")}
    assert len(refs)==48
    for r in rows("homogeneous"):
        original=refs[r["seed"],r["arm"],r["sample"]]
        assert original["physical_actions"]==[s[0] for s in r["trace"]]
        if r["arm"]=="BB":assert abs(original["original_reward"]-r["reward"])<1e-6
    from value import outcome
    credit=REPO/"experiments/m1-core-fw2/credit.py"
    func=next(node for node in ast.parse(credit.read_text()).body if isinstance(node,ast.FunctionDef) and node.name=="outside_gae")
    native_credit={"COMBAT":1}
    exec(compile(ast.Module(body=[func],type_ignores=[]),str(credit),"exec"),native_credit)
    gae_checks=0;max_error=0.
    mapping={(r["group"],r["job"]):r["map"] for r in rows("correction-maps")}
    assert len(mapping)==512+88*2*16
    stages={};tally=Counter();roots_seen=defaultdict(set)
    names=("homogeneous","greedy","stochastic","supplement","supplement-check","common-combat","continuations","continuations-more","unforced","unforced-more","replication")
    for name in names:
        budget=read(HERE/name/"budget.json");jobs=set();prefix=0;steps=0;menus=0;choices=0;statuses=Counter();seen=set()
        for r in rows(name):
            assert r["job"] not in jobs
            jobs.add(r["job"]);statuses[r["status"]]+=1;trace=r["trace"];steps+=len(trace);choices+=r["choices"]
            m=defaultdict(dict)
            for t,i,j in mapping.get((name,r["job"]),[]):m[t][i]=j
            root_id=r.get("root_id");key=(r["seed"],r["arm"],r["sample"],root_id,r.get("forced"),r.get("rep"))
            assert key not in seen;seen.add(key)
            if root_id is not None:
                root=bank["combat" if name=="common-combat" else "actions"][root_id]
                assert root["seed"]==r["seed"];prefix+=len(root["prefix"])
                if name=="replication":
                    assert root_id in (30,51,64,65) and r["rng"]==742000000+root_id*1000+r["rep"]
                    assert r["forced"] in root["ids"] and trace[0][0]==r["forced"] and 0<=r["rep"]<128
                elif name!="common-combat":
                    assert r["rng"]==731000000+root_id*100+r["rep"]
                    if r["forced"] is not None:assert r["forced"] in root["ids"] and trace[0][0]==r["forced"]
                    bucket=roots_seen[root_id,r["arm"],r["forced"]]
                    assert r["rep"] not in bucket;bucket.add(r["rep"])
            if name=="continuations" and r["arm"]=="BB" and r["rep"]==0 and r["status"] in ("Death","Victory"):
                ep=[[[int(z[6])],None,None,None,None,None,z[3],z[5],0.] for z in trace]
                tail=nxt=0.
                for step in reversed(ep):
                    tail=step[7]+nxt-step[6]+.97*tail
                    step[8],nxt=tail,step[6]
                native_credit["outside_gae"](ep)
                rebuilt=outcome(r,0.,([],[]))["gae"]
                max_error=max(max_error,abs(rebuilt-ep[0][6]-ep[0][8]));gae_checks+=1
            for t,(id_,local,prob,bv,fv,reward,combat) in enumerate(trace):
                assert 0<=local<len(prob) and min(prob)>=0 and abs(sum(prob)-1)<2e-5
                assert math.isfinite(bv) and (fv is not None)==(r["arm"][int(combat)]=="F")
                assert fv is None or math.isfinite(fv)
                assert reward>=0
                if m.get(t):
                    assert all(0<=i<len(prob) and 0<=j<len(prob) for i,j in m[t].items())
                    mass=sum(p for i,p in enumerate(prob) if m[t].get(i,i)==local)
                    if r["sample"] and (t!=0 or r.get("forced") is None):assert mass>0
                menus+=len(prob)
            if name in ("greedy","stochastic","supplement"):
                first,n=lock["sample" if name=="stochastic" else "greedy"]
                assert first<=r["seed"]<first+n and r["rng"]==r["seed"]+43810
        assert jobs==set(range(budget["episodes"]))
        assert not (set(statuses)-{'Death','Victory','BattleVictory','Unresolved("CrystalSphereDigMenu")'})
        stages[name]=dict(**budget,successful_actions=steps,replayed_prefix_actions=prefix,legal_probabilities=menus,combat_submenu_decisions=choices,status=statuses)
        tally.update(dict(policy_episodes=len(jobs),successful_actions=steps,replayed_prefix_actions=prefix,legal_probabilities=menus))
    for r in actions:
        for arm in ("BB","FF","CC"):
            n=64 if arm!="CC" and r["category"] in ("rest","gold","card") else 16
            for act in r["ids"]+([None] if arm!="CC" else []):
                assert roots_seen[r["id"],arm,act]==set(range(n))
    for name in ("resources","supplement-resources","mechanism-transitions","prepared-inputs","correction-maps"):
        stages[name]=read(HERE/name/"budget.json")
    assert len(read(HERE/"combat.json")["shared_public_state"])==654
    assert len(read(HERE/"counterfactual.json")["roots"])==len(actions)==88
    assert stages["replication"]["episodes"]==4*2*2*128 and gae_checks>=170 and max_error<1e-7
    assert read(HERE/"mechanisms.json")["checks"]["product_prices_checked"]==104
    digests={}
    for path in sorted(HERE.rglob("*")):
        if path.is_file() and path.name!="manifest.json" and "__pycache__" not in path.parts:
            digests[path.relative_to(HERE).as_posix()]=dict(bytes=path.stat().st_size,sha256=sha(path))
    save(HERE/"manifest.json",dict(frozen_before_after=before,stages=stages,evaluation_totals=tally,
        gae_reference_checks=gae_checks,gae_max_error=max_error,
        training_updates=0,training_decisions=0,verification_s=time.monotonic()-start,files=digests))
def check_digests():
    manifest=read(HERE/"manifest.json")
    for name,expected in manifest["files"].items():
        path=HERE/name
        assert path.stat().st_size==expected["bytes"] and sha(path)==expected["sha256"],name
    print(f"Verified {len(manifest['files'])} archived files.")
if __name__=="__main__":
    if sys.argv[1:]==["--digests"]:check_digests()
    elif not sys.argv[1:]:verify()
    else:raise SystemExit("Supported option: --digests")
