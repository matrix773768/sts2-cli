"""Read existing SEARCH-0 labels for diagnostics on the locked model and no new worlds."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import torch

from shared_paths import OUT,PREV,open_pin,read,save,sha
from shared_fit import dev_metrics
from shared_model import Encoder,architecture
from shared_runtime import Runtime,p
from pipeline import digest,selected


def run():
    t=perf_counter()
    decision=read(OUT/"offline.json")
    release=decision["replay_model"]
    head=architecture().eval()
    head.load_state_dict(torch.load(open_pin(release["weight"]),map_location="cpu",weights_only=False)["model"])
    previous=read(PREV/"reference-design.json")
    all_roots={r["id"]:r for k in ("pilot","remainder","reference_remainder") for r in previous[k]}
    index=read(PREV/"root-pairs.json.gz")
    assert len(index)==len(all_roots)==320
    applicable=[data for data in index if not all_roots[data["id"]]["census"]["has_reference"]
                and all_roots[data["id"]]["census"]["count"]>=2]
    with Runtime() as rt:
        def one(ref):
            root=all_roots[ref["id"]]
            a=read(open_pin(ref["candidates"]))
            original=read(open_pin(ref["result"]))
            m=a["menus"][0]
            answer=selected(m["scores"],[o["end"] for o in m["options"]])
            path=m["options"][answer]["actions"]
            d=next((q["id"] for q in a["candidates"] if q["path"]==path),"BASE")
            w,_,_=rt.run(dict(root["job"],s1_input=True,one_step=True))
            new,=w["search_log"]
            assert digest(new["options"])==root["census"]["menu_digest"] and new["scores"]==m["scores"]
            context=new["s1_context"]
            assert context["board"]==a["public"]["board"]
            deck=a["public"]["deck"]
            if not hasattr(rt.local,"retro_encoder"):
                backbone=p.value().model
                backbone.load_state_dict(rt.model)
                rt.local.retro_encoder=Encoder(backbone)
            feat=rt.local.retro_encoder.features(context,deck,[context["actor"]])
            with torch.inference_mode(): value=float(context["board"]["hp"]-head(feat)[0,0]*8)
            f="BASE"
            routes,wins={},{}
            for source, dest in (("select","primary"),("holdout","holdout")):
                slate=defaultdict(list)
                for r in original["results"][source]:
                    if r["candidate"] in (f,d):
                        assert r["verified"]
                        slate[r["candidate"]].append(r)
                for k,x in slate.items():
                    x.sort(key=lambda v:v["i"])
                    assert len(x)==8
                routes[dest]={k:[z["fight"]["hp"] for z in q] for k,q in slate.items()}
                wins[dest]={k:[z["fight"]["win"] for z in q] for k,q in slate.items()}
            actor=next(x for x in context["actions"] if x["native"]==context["actor"])
            return root["panel"],dict(id=root["id"],seed=original["seed"],room=original["room"],
                  f=f,d=d,d_scores=[m["scores"][answer]],r_kind=[f],routes=routes,wins=wins,
                  gate_type=actor["binding"]["kind"],gate_event=actor["event"]),[value]
        with ThreadPoolExecutor(8) as pool:
            grouped=defaultdict(list)
            for panel,doc,pred in pool.map(one,applicable):
                grouped[panel].append((doc,pred))
    forms={}
    for group,rows in grouped.items():
        records,predictions=zip(*rows,strict=True)
        forms[group]={q:dev_metrics(records,predictions,q) for q in ("primary","holdout")}
    save(OUT/"search0-diagnostic.json",dict(model=release,source=sha(PREV/"root-pairs.json.gz"),total=320,
         admitted=len(applicable),panels=forms,wall=perf_counter()-t,role="diagnosis only"))
    print("SEARCH-0 fixed historical diagnostics",len(applicable),flush=True)


if __name__=="__main__":run()
