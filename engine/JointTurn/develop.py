"""Prespecified dev ablation and fixed-throughput pilot for independently sealed confirmation."""
from measure import *
from gate import native_gate

def configuration(checkpoint):
    return dict(checkpoint=bindings(checkpoint),reveal_margin=1.1,order_margin=.4,limits={k:40 for k in ("C","D","S","T")})
def protocol(cfg):
    from runtime import PIN
    previous=read(REPO/"experiments/m1-rep-12c/formal-seal.json")
    identity=dict(previous["frozen"])
    identity.update(greedy=bindings(p.wire.TEACH),K1=study.Policy("K1").conf,base_probe=bindings(ORIGINAL_PROBE),original_value_arch="REP-12A n262144",training_teacher=bindings(BUILD/"teacher-full.exe"))
    for value in previous["frozen"].values():assert sha(ASSET/value["path"])==value["sha256"]
    result=dict(base="5d8a5f847a56dceccdbf5ac5a04a26f02c1bf9d9",branch="research/m1-rep-9d2a",start=START,deadline=END,confirmation_reserve=1800,
        policy=cfg,frozen=identity,main_exe=bindings(EXE),splits=SPLITS,game_version="v0.113.0",
        development_selection="Choose the strongest actual development battle settlement HP among engineer-accepted C/D/S/T. Break ties with fewer deaths then job CPU. Pre-selected primary comparison is that arm vs A. B remains the independent reveal-only contrast. Report all prespecified development arms.",
        cutoffs={"dev_worlds":64,"pilot_worlds":96,"independent_battle_worlds":96,"preferred_act_worlds":[4096,2048,1024]},
        objective="NoSL. Same opponent/run RNG is consulted only when applying actual legal actions.",
        portability="CPU FP32 production. No alternate GPU precision. CUDA supervised fitting only.")
    path=OUT/"protocol.json"
    if path.exists():assert read(path)==json.loads(json.dumps(result))
    else:write(path,result)
    return result

def main():
    path=MODEL/"actor-stable-best.pt"
    cfg=configuration(path);plan=protocol(cfg)
    if not (OUT/"native-gate.json").exists():native_gate(path)
    gate=read(OUT/"native-gate.json");assert gate["actor"]==cfg["checkpoint"] and gate["exe"]==plan["main_exe"]
    arms=["A","B","C","S","T","D","K"]
    dev_path=OUT/"development.json"
    if dev_path.exists():dev=read(dev_path)
    else:dev,clock=run_panel("development",arms,"dev",plan["cutoffs"]["dev_worlds"],cfg,"battle")
    probe_ready=(OUT/"probe-gate.json").exists() and read(OUT/"probe-gate.json")["passed"]
    if probe_ready and not (OUT/"development-probe.json").exists():
        run_panel("development-probe",["E","F"],"dev",plan["cutoffs"]["dev_worlds"],cfg,"battle")
    candidates=["C","D","S","T"]
    accepted=[k for k in candidates if dev["arms"][k]["cost"].get("invalid",0)==0 and dev["arms"][k]["cost"].get("deployed",0)>0]
    assert accepted
    def key(k):
        x=dev["arms"][k]
        return x["metrics"]["all"]["hp"],-x["metrics"]["all"]["death"],-x["clocks"]["cpu"]
    best=max(accepted,key=key);write(OUT/"dev-selection.json",dict(challenger=best,rationale=plan["development_selection"],accepted=accepted,order=sorted(accepted,key=key,reverse=True)))
    pilot_arms=list(dict.fromkeys(["A","B","C","D",best]))
    if probe_ready:pilot_arms.extend(["E","F"])
    pilot,clock=run_panel("throughput",pilot_arms,"pilot",plan["cutoffs"]["pilot_worlds"],cfg,"run")
    # Capitalize on available host time. Each arm must finish its measured common
    # world range. Keep 8 minutes for native battle confirmation, final audit and archive.
    seconds_per_world=clock["wall"]/clock["n"]
    remaining=END-time.time()
    affordable=max(0,int((remaining-480)/(seconds_per_world*1.20)))
    run_arms=pilot_arms
    n=next((v for v in plan["cutoffs"]["preferred_act_worlds"] if v<=affordable),max(0,affordable//64*64))
    assert n>=64
    chosen=dict(epoch=time.time(),checkpoint=cfg["checkpoint"],limit_config=cfg,main_exe=plan["main_exe"],primary=best,
        formal_battle_arms=list(dict.fromkeys(["A","B","C","D",best]+(["E","F"] if "F" in pilot_arms else []))),
        formal_whole_arms=run_arms,formal_battle_worlds=plan["cutoffs"]["independent_battle_worlds"],formal_whole_worlds=n,
        formal_battle_start=SPLITS["formal_battle"][0],formal_whole_start=SPLITS["formal_run"][0],
        measured_full_panel_s_per_world=seconds_per_world,affordable=affordable,remaining_s=remaining,
        hashes={f.name:sha(f) for f in [HERE/"search.rs",HERE/"observe.rs",HERE/"forecast.rs",HERE/"joint_features.py",HERE/"joint_organizer.py",HERE/"actor.py",HERE/"rollouts.py",HERE/"measure.py",HERE/"revised_probe.py"]},
        probe=bindings(P10_EXE) if "F" in run_arms else None,
        seal_inputs={f:sha(OUT/f) for f in ["protocol.json","native-gate.json","development.json","throughput.json","dev-selection.json"]})
    dest=OUT/"formal-seal.json";assert not dest.exists()
    write(dest,chosen);print("formal_seal",chosen,flush=True)
if __name__=="__main__":main()
