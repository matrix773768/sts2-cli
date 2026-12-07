"""Read the two existing TEMP-2B development ledgers for prediction diagnostics."""
from time import perf_counter, time

import numpy as np
import torch

from capacity_paths import ASSET, OUT, RAW, cutoff, read, receipt, save, sha
from corpus_io import dev_groups
from model import initialize, load_deploy, old_weights
from predict_value import heldout
from public_v2 import PublicEncoder
from study_paths import INDEX, OUT as TEMP, pinned


def rmse(error):
    return float(np.sqrt((error**2).mean()))


def evaluate(pred, fact):
    hp = np.asarray([f["y"] for f in fact])
    error = pred-hp
    pair = np.triu_indices(4,1)
    gap = lambda v:v[:,pair[0]]-v[:,pair[1]]
    sign_nonzero = hp[:,0]!=hp[:,1]
    pick = hp[np.arange(len(hp)),pred.argmax(1)]
    return dict(groups=len(hp), absolute_HP=rmse(error), centered_HP=rmse(error-error.mean(1,keepdims=True)),
                delta_HP=rmse(gap(error)), near_HP=rmse(error[:,0]-error[:,1]),
                near_n=int(sign_nonzero.sum()),
                near_sign=float((np.sign(pred[sign_nonzero,0]-pred[sign_nonzero,1]) ==
                                 np.sign(hp[sign_nonzero,0]-hp[sign_nonzero,1])).mean()) if sign_nonzero.any() else None,
                actual_picked_minus_original_HP=float((pick-hp[:,0]).mean()))


@torch.inference_mode()
def run():
    t = perf_counter()
    panels = dict(legacy=list(heldout()), existing=list(dev_groups(TEMP/"new-dev-index.json")))
    assert tuple(map(len,panels.values())) == (191,1024)
    encoder = PublicEncoder()
    groups = {}
    for split, records in panels.items():
        fact = [dict(id=g["id"], world=g["seed"], room=g["room"],
                     y=[c["hp"] for c in g["choices"]]) for _,g in records]
        rows = [(e,c) for e,g in records for c in g["choices"]]
        batches = []
        for i in range(0,len(rows),128):
            chunk = rows[i:i+128]
            boards = [c["C"] for _,c in chunk]
            b = encoder.prepare_pairs(boards,[e["deck"] for e,_ in chunk],side=False).batch
            assert len(b.indices)==len(chunk)
            batches.append(((b.table,b.indices,b.groups),np.asarray([x["hp"] for x in boards])))
        groups[split]=fact,batches
    old,_ = old_weights()
    pins = read(OUT/"frozen-assets.json")
    deployed = {
        path.stem:read(path)["deployment"] for path in sorted((OUT/"optimization").glob("*.json"))
        if not path.name.endswith(".failure.json")
    }
    competitors = dict(old_C=initialize(old,"W40")[0].eval())
    jb=initialize(old,"W40")[0].eval()
    # The authenticated historical file includes NumPy optimizer metadata.
    jb.load_state_dict(torch.load(pinned(pins["J_B_2048"]),map_location="cpu",weights_only=False)["model"])
    competitors["J_B_2048"]=jb
    for k,pin in deployed.items():
        competitors[k]=load_deploy(ASSET/pin["path"],pin["sha256"])[0]
    raw,out = {},{}
    for name,model in competitors.items():
        if time()>=cutoff("research_stop"):
            break
        raw[name],out[name]={},{}
        for split,(fact,batches) in groups.items():
            pred = np.concatenate([hp-model(*args).numpy() for args,hp in batches]).reshape(-1,4)
            raw[name][split]=pred.tolist()
            masks = dict(all=np.ones(len(fact),bool))
            for room in sorted({f["room"] for f in fact}):
                masks[room]=np.asarray([f["room"]==room for f in fact])
            out[name][split]={k:evaluate(pred[m],[f for f,yes in zip(fact,m,strict=True) if yes])
                              for k,m in masks.items()}
    dest = RAW/"development-scores.json.gz"
    save(dest,dict(predictions=raw, facts={k:v[0] for k,v in groups.items()}))
    save(OUT/"development.json", dict(wall_s=perf_counter()-t, results=out, opponent_weights=pins["J_B_2048"],
                  inputs=dict(legacy_production_index=sha(INDEX),existing_dev_index=sha(TEMP/"new-dev-index.json")),
                  raw=receipt(dest), labels="one historical physical terminal HP label per candidate"))
    print("development prediction comparisons:",len(out),flush=True)
