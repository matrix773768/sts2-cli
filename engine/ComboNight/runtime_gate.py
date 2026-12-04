"""Admit the lower-CPU public feature encoder only after numerical and full native policy parity."""
from exact_score import *
from collections import Counter

def pilot():
    benchmark=load(OUT/"exact-score-old.json")
    saved=benchmark["arms"];enabled=all(v["bit_equal"] and v["ratio"]<.9 for v in saved.values())
    counts=Counter()
    if enabled:
        for key in ("B","M"):
            pol=Policy(key);pol.value=ExactScore(pol.value);outer=native.scorer()
            folder=LOG/"calibration-cpu"/key
            for p in sorted(folder.glob("*.receipt.json")):
                receipt=load(p);expected=load(assets.verify(receipt["trajectory"]));expected_ms=load(assets.verify(receipt["menus"]))
                js=[full(w["world"],infer=True,extended=True) for w in expected]
                for raw,ref,menus in zip(pol.sim(js,outer=outer),expected,expected_ms):
                    states,ms=pack_menus(raw)
                    assert states==menus["states"] and len(ms)==len(menus["menus"])
                    for actual,want in zip(ms,menus["menus"]):
                        for field in ("generation_ns","inference_ns"):actual.pop(field,None);want.pop(field,None)
                        assert actual==want,(key,raw["world"],actual["step"])
                    assert native.compact(raw)==ref
                    counts.update(worlds=1,actions=len(ref["tape"]),menus=len(ms))
    dump(OUT/"public-runtime-gate.json",dict(enabled=enabled,counts=counts,bench=benchmark,source_sha=sha(HERE/"exact_score.py")))

def admit(configs):
    path=OUT/"public-runtime-end-to-end.json"
    if not path.exists():path=OUT/"public-runtime-gate.json"
    if not path.exists() or not load(path)["enabled"]:return dict(enabled=False)
    proof=load(path);assert proof["source_sha"]==sha(HERE/"exact_score.py")
    old=load(OUT/"protocol.json")["frozen"]["old_value"]["sha256"]
    checks={}
    for cfg in configs.values():
        val=cfg["value"];name=Path(val["path"]).stem
        if val["sha256"]==old or val["sha256"] in checks:continue
        data={k:bench(k,f,name) for k,f in [("B","costs"),("K","cache-dev")]}
        checks[val["sha256"]]=data
        if not all(r["bit_equal"] and r["ratio"]<1 for r in data.values()):return dict(enabled=False,checks=checks)
    return dict(enabled=True,source_sha=proof["source_sha"],route_gate_sha=sha(path),route_gate=path.name,checks=checks)

def apply(pol,seal):
    if not seal.get("public_runtime",{}).get("enabled") or pol.value is None:return
    assert sha(HERE/"exact_score.py")==seal["public_runtime"]["source_sha"]
    pol.value=ExactScore(pol.value)

if __name__=="__main__":pilot()
