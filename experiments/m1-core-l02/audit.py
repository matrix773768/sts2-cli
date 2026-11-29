"""Offline checks on the sealed panel plus a state-value control on historical input."""
import gzip
import json
from pathlib import Path
import subprocess
import sys
from actors import Actors, E, SIX, cohort, public_b, read, sha, torch

def main():
    from sv_runtime import tensors
    exe=Path(sys.argv[1]).resolve()
    actors=Actors(json.loads(subprocess.check_output([exe,"ids"])))
    arms=("light","l0","g2","guide")
    panel=[json.load(gzip.open(E/f"formal-{a}.gz")) for a in arms]
    for seed,group in zip(read(E/"freeze.json")["seeds"],zip(*panel,strict=True),strict=True):
        assert all(r["seed"]==seed and r["opening"]==group[0]["opening"] for r in group)
        assert len({r["battles"][0]["board_sha"] for r in group})==1
        for r in group:
            assert all(b["status"] in ("Victory","Death","unfinished") for b in r["battles"])
            assert all(b["board_sha"] and b["step"]<len(r["actions"]) for b in r["battles"])
    for name in ("dev-g2-0","dev-direct-0","cal-v2-0"):
        assert sha(E/f"h5-{name}.gz")==read(SIX/"evidence"/(name+".json"))["public"]
    source=json.loads(gzip.open(E/"h5-dev-g2-0.gz").readline())
    facts=source["segment"]["steps"][0]["observation"]["facts"]
    g=actors.old.g2
    row=g.encoder.encode(public_b(facts),g.encoder.initial_history())
    row.update(policy=g.slot,dc_hp=(facts["hp"],facts["hp"],facts["max_hp"]))
    independent,_=cohort.load(cohort.PARENT)
    with torch.inference_mode():
        v,q=g.net(tensors([row],"cpu"))
        vv,qq=independent.eval()(tensors([row],"cpu"))
    assert torch.equal(v,vv) and torch.equal(q,qq)
    f=read(E/"freeze.json")
    assert sha(E/"validation.json")==f["validation"] and sha(exe)==f["exe"]
    evidence=dict(paired_identical_first_boards=len(panel[0]),canonical_cards=len(actors.ids),
                  historical_g2_value_logits=v.flatten().tolist(),value_max_abs=float((v-vv).abs().max()),
                  action_logits_max_abs=float((q-qq).abs().max()),
                  formal_gameplay_sha={r.name:sha(r) for r in sorted(E.glob("formal-*.gz"))})
    (E/"audit.json").write_text(json.dumps(evidence,indent=1)+"\n")

if __name__=="__main__":
    main()
