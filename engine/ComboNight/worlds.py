from wire import *
SPLITS={"gate":(4280200000,64),"dev":(4280000000,256),"g1-train":(4281000000,32768),"g1-dev":(4281100000,384),"g1-hold":(4281200000,128),"battle-confirm":(4282000000,512),"run-confirm":(4283000000,4096),"g2-train":(4285000000,16384),"g2-dev":(4285100000,256),"replacement-battle":(4286000000,512),"replacement-run":(4287000000,4096)}
def baseline(split,n):
    start,limit=SPLITS[split];assert n<=limit;outer=native.scorer()
    dest=DATA/"greedy"/split
    def one(first):
        p=dest/f"{first}.json.gz"
        if p.exists():return
        worlds=simulate([full(w,infer=True,extended=True) for w in range(first,min(start+n,first+8))],TEACH,outer=outer)
        dump(p,[native.compact(w) for w in worlds])
    with concurrent.futures.ThreadPoolExecutor(2 if os.getenv("REP12B_QUIET") else 6) as pool:list(pool.map(one,range(start,start+n,8)))
def roots(split,n):
    start,_=SPLITS[split];out=[]
    for p in sorted((DATA/"greedy"/split).glob("*.gz")):
        for w in load(p):
            if w["world"]>=start+n:continue
            for f in w["settled"]:
                j=full(w["world"],task="C",prefix=w["tape"][:f["entry_step"]],floor=f["floor"],act=1,enc=f["enc"],room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
                out.append((j,dict(f,deck_def=[w["cards"][k] for k in f["deck"]])))
    return out
def freeze():
    arch=load(REPO/"experiments/m1-rep-12a1/archive.json");s=load(REPO/"experiments/m1-rep-12a1/model-seal.json")
    policies={"U5313":s["frozen"]["combat"],"BXL32000":native.PINS["frozen_best"],"REP5":assets.entry(native.OUTSIDE/"capacity.bin"),"REP5_metadata":assets.entry(native.OUTSIDE/"capacity.json"),"old_value":s["old"],"cross_value":s["new"]["best"],"old_search":s["legacy_executable"],"open_search":arch["completed_engine"]}
    for v in policies.values():assets.verify(v)
    p=OUT/"protocol.json"
    contract=dict(base="0b9ead6e714c8211d23956bbc8b080f63a2b950f",start=START,deadline=END,heavy_gate=GATE,splits=SPLITS,frozen=policies,
        domain="Ironclad A10 Act 1, natural, U5313, B-XL@32000, REP5 other outside",label="actual future first use/target and relative order within the same turn; MC net HP loss only on realized boundaries",
        selection="development only. Favor a medium configuration with reliable native checks and adequate HP per cost. Stage 1 challenger selected on dev natural error and paired common candidate ranking, then full factorial on native dev entries. Freeze before independent confirmation.",
        reserve="45 minutes minimum, start final rollouts earlier if necessary",bootstrap="3000 source-world clusters",fallback="accepted default-open + old value if combo fails")
    if p.exists():
        original=read(p);amendment=OUT/"budget-amendment.json"
        if amendment.exists():
            new=read(amendment)
            assert new["original_sha"]==sha(p) and original["deadline"]==new["old_deadline"]
            assert original["start"]==new["start"]==START and (new["deadline"],new["gate"])==(END,GATE)
            original=dict(original,deadline=END,heavy_gate=GATE)
        assert original==json.loads(json.dumps(contract))
    else:write(p,contract)
if __name__=="__main__":
    if sys.argv[1]=="freeze":freeze()
    else:baseline(sys.argv[1],int(sys.argv[2]))
