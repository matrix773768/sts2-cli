import gzip
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from value_rust import HERE, FrozenValue, historical, semantic, project_c, sha, torch, layers
from actors import PINS
from search5 import Evaluator

def verify(exe):
    path=HERE.parent/"m1-core5a/evidence/confirm-v2-0-0.gz"
    net=FrozenValue()
    old=historical.Value().eval()
    weights=HERE.parents[2]/"sts2-infra/experiments/m1-core5a/evidence/v2.pt"
    assert sha(weights)==PINS["v2"]
    old.load_state_dict(torch.load(weights,weights_only=True))
    evaluator=Evaluator(old)
    n=0;errors=Counter()
    with gzip.open(path) as f, torch.inference_mode():
        for j,line in enumerate(f):
            if j==32:break
            row=json.loads(line);cs=row["states"]
            if not cs:continue
            packed=historical.pack([historical.encode(c) for c in cs])
            ts,logits,pp,ev=net.forward(cs,row,history=True)
            for a,b in zip(ts,packed):assert torch.equal(a,b)
            ref=old(*packed)
            assert torch.equal(ref,logits) and torch.equal(ref.softmax(-1),pp)
            u=evaluator(dict(enumerate(cs)),row)
            err=max(abs(v-ev[k].item()) for k,v in u.items())
            assert err<3e-5
            errors["utility"]=max(err,errors["utility"]);n+=len(cs)
    d=json.load(gzip.open(HERE.parent/"m1-core-l02/evidence/v2-public-witness.gz"))
    w=d["two_edge_leaf"];b=w["observation"]["combat"];s=w["observation"]["run"]
    state=dict(deck=[(c["kind"],c["level"],[],None) for c in s["deck"]])
    ids=json.loads(subprocess.check_output([exe,"ids"]))
    c=project_c(b,[w["boundary"]["draw_count"],w["boundary"]["side_turn_start_already_fired"]],state,ids,[["SEA_KICK"]])
    assert c["setup"]["draw"]==5 and c["enemies"][0]["move"]=="SPINNING_KICK"
    assert c["enemies"][0]["attack_hits"]==[b["enemies"][0]["attack"][0]]*4
    assert sum(c["belief"]["counts"].values())==sum(n for _,n in b["bag"])
    assert all(c[z]==[r["type"] for r in c["card_state"][z]] for z in ("discard","hand","exhaust"))
    assert layers(15)==dict(absolute=True,reduce_only=True,clears_when_turn_ends=True,clears_when_card_is_played=True,expires="")
    _,_,prob,value=net.forward([c],d["root"]["board"])
    assert abs(prob.sum().item()-1)<1e-6
    return dict(historical_states=n,source_sha=sha(path),encoder_max_abs=0,logits_max_abs=0,prob_max_abs=0,utility_max_abs=errors["utility"],rust_c=c,distribution=prob[0].tolist(),utility=value.item())
if __name__=="__main__":
    out=HERE/"evidence";out.mkdir(exist_ok=True)
    result=verify(Path(sys.argv[1]).resolve())
    (out/"forward.json").write_text(json.dumps(result,indent=1))
    print(result["historical_states"],result["utility_max_abs"])

