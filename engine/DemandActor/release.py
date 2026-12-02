"""Publish the small, checksum-bound reproducibility bundle after all native checks pass."""
from collections import defaultdict
import hashlib,shutil
from demand_config import *

def main():
    from native_build import EXE
    training=gz(OUT/"train.json.gz");valid=gz(OUT/"validation-certified.json.gz")
    states=[{k for g in groups for r in g["routes"] for k in r["keys"]} for groups in (training,valid)]
    for k in ("world","family","root"):
        assert not {g[k] for g in training}&{g[k] for g in valid}
    assert not states[0]&states[1]
    frames=Frames(js(OUT/"input-index.json"))
    def digests(groups):
        return {hashlib.sha256(frames.read(r["ep"],i)[17:]).digest() for g in groups for r in g["routes"] for i in range(r["i"],r["j"])}
    assert not digests(training)&digests(valid)
    assert not {r["sig"] for g in training for r in g["routes"]}&{r["sig"] for g in valid for r in g["routes"]}
    frames.close()
    meta={}
    for label,groups in (("learning",training),("validation",valid)):
        rr=[r for g in groups for r in g["routes"]];actions=defaultdict(set)
        for r in rr:
            for state,menu,slot in zip(r["keys"],r["physical"],r["chosen"],strict=True):
                actions[(state,tuple(menu))].add(menu[slot])
        meta[label]=dict(worlds=len({g["world"] for g in groups}),families=len({g["family"] for g in groups}),
            builds=len({g["build"] for g in groups}),roots=len({g["root"] for g in groups}),groups=len(groups),
            effective_worlds=len(groups),full_groups=sum(bool(g["full"]) for g in groups),routes=len(rr),
            route_signatures=len({r["sig"] for r in rr}),positions=sum(len(r["keys"]) for r in rr),
            unique_public_menus=len(actions),divergent_states=sum(len(v)>1 for v in actions.values()),
            paired_routes=sum(bool(r["paired"]) for r in rr),combo_routes=sum(r["combo"] for r in rr),
            from_lost_fight=sum(not r["win"] for r in rr))
        assert meta[label]["worlds"]==meta[label]["families"]==meta[label]["groups"]
    protected={}
    for n in ("9c0","9c1"):
        protected[n]=js(REPO/f"experiments/m1-rep-{n}/checkpoints.json")["best"]["files"]
    old=js(REPO/"experiments/m1-rep-9b1/ledger.json")
    refs=[*PIN.values(),old["manifest"],old["partition"],old["native"],old["independent_native"]]
    for fs in protected.values():refs.extend(fs.values())
    for ref in refs:assets.verify(ref)
    fit=js(OUT/"fit.json")
    assert not any(held(x) for x in fit["dynamic_goals"]+fit["initial_goals"])
    assert len(set(tuple(x) for x in fit["dynamic_goals"]))==len(fit["dynamic_goals"])
    index=js(OUT/"input-index.json")
    for ref in [*index["legacy"].values(),*index["segments"]]:assets.verify(ref)
    folder=assets.resolve("tactical-labels/rep9d0-public-inputs-v1")
    folder.mkdir(exist_ok=True)
    published=[]
    for ref in index["segments"]:
        if ref["path"].startswith("experiment-logs/"):
            source=assets.verify(ref);target=folder/("segment-"+ref["sha256"]+".sqlite")
            if not target.exists():
                staging=target.with_suffix(".writing");shutil.copyfile(source,staging)
                assert assets.sha(staging)==ref["sha256"];staging.replace(target)
            ref=dict(ref,path=target.relative_to(assets.ROOT).as_posix())
            assets.verify(ref)
        published.append(ref)
    index["segments"]=published
    frozen=js(OUT/"bypass.json");parity=js(OUT/"parity.json")
    assert frozen["exact"] and max(v["max_abs"] for v in parity.values())<1e-4
    save(RELEASE/"cache-index.json",index)
    ckpts={tag:dict(base=PIN,adapter=assets.entry(OUT/(tag+".pt")),native=assets.entry(OUT/(tag+".json"))) for tag in "BC"}
    save(RELEASE/"checkpoints.json",dict(A=PIN,**ckpts))
    save(RELEASE/"selection-contract.json",dict(partition=old["partition"],freeze="9788088",balance="one group per world, family and root; equal group mass per epoch",
         group=["root","HP condition","public state including full menu","first C or terminal","full or suffix"],
         screen="two distinct live witnesses with different first physical actions and crossed measured attack/loss; ranked by split-local select_groups.py",
         cache="9C immutable R3 segments, content checked against native restoration",max_route_steps=32,
         unknown="unobserved satisfying routes are unknown; no negative feasibility labels",goals="sample target class and target, then uniformly sample a satisfying observed route; hold out (7a+11l)%13 == 3 at both initial and residual inputs",
         damage="accepted roster-attributed post-hit event deltas, clipped at zero HP",loss="sum of all negative authoritative player HP writes through first C or true terminal; count self costs; separate healing, max-HP gain and revival",
         success="alive AND A >= a AND L <= l; early victory also reported separately",
         cost="one cross entropy per valid step; equal weight per group irrespective of route length or number of targets",
         evaluation="common native greedy, fixed physical histories/worlds, frozen Latest continues after first boundary; precommitted natural grids and selected diagnostic rectangles",
         held=js(OUT/"design.json")["held"]))
    panel_audit={}
    totals=js(RELEASE/"responses.json")
    panel_worlds=set()
    train_worlds={g["world"] for g in training}
    for panel,report in totals.items():
        specs=gz(OUT/(panel+".json.gz"))
        worlds={s["world"] for s in specs}
        assert len(worlds)==len(specs) and not worlds&(train_worlds|panel_worlds)
        panel_worlds.update(worlds)
        expected=[(s["world"],g) for s in specs for g in s["goals"]]
        for tag in "ABC":
            rows=gz(OUT/(panel+"-"+tag+".json.gz"))
            assert [(r["world"],r["goal"]) for r in rows]==expected
            assert report["all"]["metrics"][tag]["met"]==sum(r["strict"] for r in rows)
            root_results={}
            for r in rows:
                a,l=r["goal"];z=r["effects"]
                assert r["strict"]==(r["alive"] and z["damage"]>=a and z["player_hit_loss"]<=l)
                if tag in "AB":
                    effect=(r["action_hash"],z["damage"],z["player_hit_loss"],z["resolution_hp"])
                    assert root_results.setdefault(r["world"],effect)==effect
        panel_audit[panel]=dict(worlds=len(worlds),demands_per_arm=len(expected),complete_arms=["A","B","C"])
    summary=dict(freeze="9788088",sets=meta,panel_audit=panel_audit,cross_partition_intersection=dict(world=0,family=0,root=0,signature=0,public_key=0,packed_input_payload=0),
        census=js(OUT/"census.json"),prep_census=js(OUT/"prep-census.json"),
        training={k:v for k,v in fit.items() if k not in ("initial_goals","dynamic_goals")},
        initial_goal_count=len(fit["initial_goals"]),residual_goal_count=len(fit["dynamic_goals"]),cache=js(OUT/"cache.json"),
        frozen_bypass=frozen,parity=parity,protected_inputs=refs,native=assets.entry(EXE),
        artifacts=[assets.entry(p) for p in sorted(OUT.iterdir()) if p.is_file()])
    save(RELEASE/"ledger.json",summary)
if __name__=="__main__":main()
