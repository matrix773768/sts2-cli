"""Survey observed numeric occupancy by physical entity kind on a single frozen rollout."""
import json
from collections import defaultdict
import numpy as np
from numeric import OUT, REPO, assets, prior, base

def measure(report,mask):
    episodes=json.loads(assets.verify(report["episodes"]).read_bytes())
    reader=prior.Reader(assets.verify(report["packed"]))
    bykind=defaultdict(list)
    printed=[]
    for ep in episodes:
        for frame in ep["detail"]:
            record=reader.frame(mask)[1]
            fields=np.asarray(frame["native_numeric"]).reshape(record.n,24,3)
            entity=record.ids[np.r_[0,record.ends[:record.n-1]]]-7000
            for kind in np.unique(entity):
                bykind[int(kind)].append(fields[entity==kind])
            # In the linear range the instance and printed scalars both divide by 8.
            cards=fields[entity==2]
            for row in cards:
                if row[5,1] and row[16,1] and 0<=row[5,0]<=4:
                    printed.append(abs(row[5,0]*8-row[16,0]*8)<1e-5)
    assert reader.pos==len(reader.data)
    def profile(x):
        v,k,a=x.transpose(2,0,1)
        return dict(rows=len(x),applicable_per_row=float(a.sum()/len(x)),
                    known_per_row=float(k.sum()/len(x)),known_equals_applicable=float((k==a).mean()),
                    always_zero_channels=int(np.all(x.reshape(-1,72)==0,axis=0).sum()),
                    constant_channels=int((x.reshape(-1,72).max(0)==x.reshape(-1,72).min(0)).sum()))
    import re
    enum=(base.ROOT/"rep6b-work/engine/src/entity_input/mod.rs").read_text().split("pub enum Kind {")[1].split("}")[0]
    names=re.findall(r"\b(\w+),",enum)
    arrays={names[k]:np.concatenate(items) for k,items in bykind.items()}
    result=dict(episodes=len(episodes),frames=sum(len(e["detail"]) for e in episodes),
                all=profile(np.concatenate(list(arrays.values()))),by_kind={k:profile(v) for k,v in arrays.items()},
                instance_printed_damage_equal=[int(sum(printed)),len(printed)])
    return result

def main():
    models=json.loads((OUT/"numeric.json").read_bytes())
    db,_,_,_=base.boot("B2")
    mask=np.asarray([r[1] for r in db["rows"]])
    results={arm:measure(models[arm],mask) for arm in ("REP5","R0","R3")}
    (OUT/"representation.json").write_text(json.dumps(results,indent=2))
if __name__=="__main__":main()
