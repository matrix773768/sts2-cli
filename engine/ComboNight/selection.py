"""Development decisions and final configuration seal. Independent outcomes are never selection inputs."""
from study import *

def pin(path, obj):
    if path.exists():
        assert load(path)==obj, path
    else:
        dump(path,obj)

def preregister():
    pin(OUT/"calibration-seal.json",dict(run=["A","B","M"],configs={a:load(OUT/"policies"/(a+".json")) for a in ["A","B","M"]}))
    pin(OUT/"iteration-contract.json",dict(
        factorial="M=historical actor and value, F10=updated actor, F01=updated value, F11=both. All use combo-v1 medium, no exploration rotation, identical restored development roots.",
        critic="Within 2% of best natural development RMSE, minimize alternative gap MAE plus one quarter mean top-choice regret. Terminal candidates use observed exact HP.",
        decision="Choose highest paired mean settlement HP among trained configurations whose upper win difference bound vs M is at least -0.01. Clear improvement requires HP lower paired 95% bound above 0 and win point change at least -0.005 vs M. Cache admitted only after independent native replay and hidden perturbation.",
        gen2="For a clear gain, freeze the winning development policy and permit one more natural generation if projected collection, fit, and validation leave the final confirmation window. For uncertain ability prioritize generation-one data or learning milestones. Record the resource decision from actual quiet-mode throughput.",
        final="At most one cached follow-up on the winning learned module combination. Select highest eligible settlement HP among development-tested challengers. Use the two historical comparators and first combo generation as fixed controls. Keep all independent worlds blind until the final seal.",
        run_worlds="Ordered equal common blocks of 256, 512, 1024, 2048, 3072 and 4096. Retain last completely matched block or common paired prefix at cutoff; do not choose sample count based on outcomes.",
        split=dict(single="battle-confirm",whole="run-confirm"),bootstrap=3000))

def factorial():
    pending=LOG/"queue-quiet/q-factor10-early.json"
    if pending.exists():
        answer=pending.with_suffix(".done")
        while not answer.exists():
            print("awaiting early actor-only development arm",flush=True);time.sleep(45)
    value=load(OUT/"g1-initial-value-selection.json")["selected"]
    assert value
    for key,actor,critic in [("F10","actor1-best","old"),("F01","actor0-best",value),("F11","actor1-best",value)]:
        make(key,"combo",actor,critic)

def development(stage,keys,base):
    z=load(OUT/(stage+"-metrics.json"))
    eligible=[k for k in keys if z["pairs"][k+"-"+base]["all"]["win"]["ci95"][1]>=-.01]
    if not eligible:return dict(key=base,eligible=[],clear=False)
    key=max(eligible,key=lambda k:z["arms"][k]["all"]["hp"])
    change=z["pairs"][key+"-"+base]["all"]
    return dict(key=key,eligible=eligible,clear=change["hp"]["ci95"][0]>0 and change["win"]["mean"]>=-.005,vs_base=change)

def first():
    d=development("factorial",["F10","F01","F11"],"M")
    pin(OUT/"generation-one-choice.json",d)
    policy=load(OUT/"policies"/(d["key"]+".json"))
    val=load(OUT/"protocol.json")["frozen"]["old_value"]
    actor=Path(policy["actor"]["path"]).stem
    critic="old" if policy["value"]==val else Path(policy["value"]["path"]).stem
    assert load(OUT/"privacy-K.json")["counts"]["rng"]>=400
    assert load(OUT/"cache-gate-replay.json")["counts"]["unique_replays"]>500
    make("K1","combo",actor,critic,tag="cached-v1")

def g2producer(k):
    cfg=load(OUT/"policies"/(k+".json"));src=load(OUT/"g1-producer.json")["source_hashes"].copy()
    assert all(sha(REPO/p)==v for p,v in src.items())
    cached="cached" in cfg["binary"]["path"]
    if cached:src[(HERE/"cached.rs").relative_to(REPO).as_posix()]=sha(HERE/"cached.rs")
    assert load(OUT/("privacy-"+k+".json"))["counts"]["rng"]>=400
    proof=load(OUT/"generation-two-gate-replay.json")
    assert proof["arms"]==[k] and proof["counts"]["unique_replays"]>500
    pin(OUT/"g2-producer.json",dict(source_hashes=src,policy=k,config=cfg,collector=assets.entry(binary("cached-v1" if cached else "collect-v2")),worlds=SPLITS,
        no_assist=True,native_gate="generation-two-gate-replay.json",privacy_gate="privacy-"+k+".json",selection="generation-one common development, prior to any generation-two production"))

def seal(key):
    configs={a:load(OUT/"policies"/(a+".json")) for a in dict.fromkeys(["A","B","M",key])}
    for cfg in configs.values():
        for name in ("binary","actor","value"):
            if cfg[name]:assets.verify(cfg[name])
    obj=dict(challenger=key,battle=["A","B","M",key],run=["A","B",key],configs=configs,battle_split="battle-confirm",run_split="run-confirm",
        sources={p.name:sha(p) for p in (OUT/"iteration-contract.json",OUT/"fixed-data-extension-contract.json",OUT/"final-window-contract.json",OUT/"generation-one-choice.json",OUT/"g1-initial-value-selection.json",OUT/"factorial-metrics.json")})
    path=OUT/"final-seal.json"
    if path.exists():assert load(path)["configs"]==configs
    else:
        from runtime_gate import admit
        from challenger_gate import verify
        if key=="F10" and (LOG/"queue-quiet/q-actor-native-gate.json").exists():
            receipt=LOG/"queue-quiet/q-actor-native-gate.done"
            while not receipt.exists():time.sleep(2)
        honesty=verify(key)
        try:runtime=admit(configs)
        except (AssertionError,ValueError,RuntimeError) as exc:
            runtime=dict(enabled=False,reason=repr(exc))
            write(LOG/"witness-public-runtime.json",runtime)
        audit=load(OUT/"tape-audit-gate.json")
        assert audit["counts"]["worlds"]>=100
        dump(path,dict(obj,challenger_native_gate=honesty,public_runtime=runtime,run_auditor=audit["binary"],epoch=time.time()))

if __name__=="__main__":
    {"preregister":preregister,"factorial":factorial,"first":first,"g2":g2producer,"seal":seal}[sys.argv[1]](*sys.argv[2:])
