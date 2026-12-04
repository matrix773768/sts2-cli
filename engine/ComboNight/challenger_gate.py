"""Check the chosen weights on development-only physical executions before looking at independent worlds."""
from study import *

def verify(key):
    policy=read(OUT/"policies"/(key+".json"))
    if key in ("M","K"):
        name="gate-replay.json" if key=="M" else "cache-gate-replay.json"
        private=OUT/("privacy-K.json" if key=="K" else "learned-privacy-M.json")
        if not private.exists():
            from privacy import check
            check(key,16,diagnostic=True)
        assert read(private)["config"]==policy
        return dict(physical=name,privacy=private.name,physical_config=policy)
    folder={"K1":"learned-cache","Fplus":"fixed-data-dev","G2":"gen-two-dev"}.get(key,"factorial")
    stage="learned-native-"+key;first=SPLITS["dev"][0];worlds=8
    source=LOG/folder/key;target=LOG/stage/key;count=0
    for path in sorted(source.glob("*.json.gz")):
        rows=[r for r in load(path)["rows"] if first<=r["world"]<first+worlds]
        if not rows:break
        count+=len(rows);out=target/path.name
        if not out.exists():dump(out,dict(rows=rows))
    assert count==len(roots("dev",worlds))
    proof=OUT/(stage+"-replay.json")
    if not proof.exists():certify(stage,"dev",worlds,[key])
    assert load(proof)["arms"]==[key] and load(proof)["counts"]["unique_replays"]>count
    private=OUT/("learned-privacy-"+key+".json")
    if not private.exists():
        from privacy import check
        check(key,16,diagnostic=True)
    record=read(private)
    assert record["config"]==policy and record["counts"]["rng"]>40 and record["counts"]["order"]>0
    return dict(physical=proof.name,privacy=private.name,physical_worlds=worlds,privacy_worlds=16,physical_fights=count,physical_config=policy)

if __name__=="__main__":print(verify(sys.argv[1]),flush=True)
