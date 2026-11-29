"""Historical replay parity, public Rust fixture and deterministic prefix restoration."""
import copy
import gzip
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from collections import Counter
import numpy as np
from actors import *
from l02_campaign import run

def replay_old(pol):
    from core6a.policy import encode as portable_encode
    from policy6 import encode
    from sv_runtime import tensors
    from value import expected
    guide=Guide(SIX/"evidence/distill-6233.pt")
    result={}
    for arm in ("g2","direct"):
        d=E/f"h5-dev-{arm}-0.gz"
        assert sha(d)==read(SIX/("evidence/dev-"+arm+"-0.json"))["public"]
        stats=Counter();maxerr=0.
        with gzip.open(d) as stream:
            for line in list(stream)[:12]:
                steps=json.loads(line)["segment"]["steps"]
                mem=pol.old.g2.encoder.initial_history();pm=pol.guide.initial_history()
                for j,step in enumerate(steps):
                    o=step["observation"];f=o["facts"];idx=step["index"]
                    if not j:opening={k:f[k] for k in ("hp","max_hp")}
                    h=choice_b(f,o) if o["status"]=="choice" else public_b(f)
                    if arm=="direct":
                        x,ids=encode(h,mem,opening);xx,ii=portable_encode(h,pm,opening)
                        np.testing.assert_array_equal(x,xx);np.testing.assert_array_equal(ids,ii)
                        scores=pol.guide.scores(h,pm,opening)
                        maxerr=max(maxerr,float(np.max(abs(scores-guide.scores(h,mem,opening)))))
                    else:
                        g=pol.old.g2;row=g.encoder.encode(h,mem)|dict(policy=g.slot,dc_hp=(opening["hp"],h["hp"],opening["max_hp"]))
                        scores,prob=next(g.forward([([row],)]))[0]
                        with torch.inference_mode():
                            v,q=g.net(tensors([row],"cpu"));pp=q.softmax(-1)[0,:len(scores)]
                            ev=expected(pp,*[torch.tensor(float(t)) for t in row["dc_hp"]])
                        maxerr=max(maxerr,float((ev-torch.from_numpy(scores)).abs().max()),float(np.max(abs(pp.numpy()-prob))))
                        assert v.isfinite().all()
                    assert int(np.argmax(scores))==idx
                    mem=pol.old.advance(mem,h,h["actions"][idx]);pm=pol.guide.advance_history(pm,h,idx)
                    np.testing.assert_array_equal(mem,pm);stats[o["status"]]+=1
        assert maxerr<3e-5
        result[arm]=dict(menus=stats,max_abs=maxerr)
    return result

def fixture(pol):
    rust=json.load(gzip.open(HERE.parent/"m1-core-l01/evidence/dev-witness.gz"))["trace"][0]
    spec=read(HERE.parent/"m1-core5g/evidence/dev-battles.json")[0]["spec"]
    reverse={v:k for k,v in pol.ids.items()}
    binds=[]
    for a in rust["menu"]:
        if a=="EndTurn":binds.append(["end"]);continue
        ix=int(re.search(r"hand_index: (\d+)",a)[1]);t=re.search(r"Some\((\d+)\)",a)
        binds.append(["play",ix,int(t[1]) if t else None])
    p=dict(board=rust["board"],state=dict(deck=[[reverse[c["id"]],c["upgrade"],[],"None"] for c in spec["deck"]]),bindings=binds)
    h,keys,reason=project(p,pol.ids,Counter());assert not reason
    with gzip.open(E/"h5-cal-v2-0.gz") as f:old=public_b(json.loads(next(f))["segment"]["steps"][0]["observation"]["facts"])
    assert h["hand"]==old["hand"]
    def key(a):return a["kind"],a["card"],a["target"]
    assert set(map(key,h["actions"]))==set(map(key,old["actions"]))
    expected_actions={key(a):a for a in old["actions"]}
    matches=0
    for a in h["actions"]:
        ref=expected_actions[key(a)]
        assert a["cost"]==ref["cost"] and a["energy_x"]==ref["energy_x"]
        matches+=a["preview"]==ref["preview"]
    # Exercise menu remapping when an inactive enemy precedes a legal target.
    p=copy.deepcopy(p);p["board"]["enemies"].insert(0,dict(hp=0))
    for a in p["bindings"]:
        if a[0]=="play" and a[2] is not None:a[2]+=1
    shifted,_,_=project(p,pol.ids,Counter());assert shifted["actions"]==h["actions"]
    # Structural selection fixture with explicit skip in a non-final position.
    p["board"]["choice"]=dict(kind="PutBack",options=[["Bash",False,None,"Discard"],["StrikeIronclad",True,None,"Discard"]],picked=[],max=1)
    p["bindings"]=[["choice",1],["choice",None],["choice",0]]
    choice,keys,_=project(p,pol.ids,Counter())
    assert keys==[0,1,2] and choice["decision"]["candidates"][0]["id"]=="STRIKE_IRONCLAD" and choice["actions"][1]["kind"]=="confirm_selection"
    return dict(menus=len(binds),matching_previews=matches,matched_hand=len(h["hand"]),target_remap=True,choice_skip=True)
def main():
    t=time.perf_counter();exe=Path(sys.argv[1]).resolve();pol=Actors(json.loads(subprocess.check_output([exe,"ids"])))
    old=replay_old(pol);check=fixture(pol)
    row=json.load(gzip.open(E/"pilot-g2.gz"))[0];root=row["battles"][1]
    snap={k:v for k,v in root.items() if k in row["opening"]}
    result,_=run(exe,pol,"g2",row["seed"],replay=(root["step"],snap,row["actions"],root["board_sha"]))
    assert result["status"]=="Restored"
    receipt=dict(historical=old,rust=check,restored_prefix=root["step"])
    original=read(E/"validation.json")
    assert all(original[k]==v for k,v in receipt.items())
    print(json.dumps(receipt | dict(elapsed=time.perf_counter()-t)))
if __name__=="__main__":main()
