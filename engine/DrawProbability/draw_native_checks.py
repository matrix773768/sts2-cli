"""Check complete native action tapes for the revised exact draw witnesses."""
from itertools import combinations

import torch

from draw_paths import BASE, OUT, RAW, open_pin, read, save
from draw_model import ProbabilityEncoder, draw_probability
from estimate import get, verify
import general_runtime
from general_runtime import Runtime,p


def run():
    general_runtime.RAW=RAW
    torch.set_num_threads(1)
    exact_id=next(w["root"] for w in read(OUT/"gate.json")["witnesses"] if w["case"]=="exact")
    fixed=read(BASE/"features-main.json")["roots"]
    exact=next(i for i in fixed if i["id"]==exact_id)
    packet=read(open_pin(exact["recipe"]))
    with Runtime() as rt:
        backbone=p.value().model
        backbone.load_state_dict(rt.model)
        enc=ProbabilityEncoder(backbone)
        root=packet["root"]
        world,_,_=rt.run(dict(root["job"],audit_capture=True,audit_root_public=True,s1_input=True,one_step=True),
                         deck=packet["deck"])
        assert world["audit_root_public"]==packet["public"]
        expected=None
        path=None
        for candidate in packet["routes"]:
            if candidate.get("card")!="ShrugItOff" or len(candidate["path"])!=1:continue
            c=candidate["context"]
            a=next(a for a in c["actions"] if a["native"]==candidate["action"])
            law=draw_probability(c["board"],a)
            if law.status=="exact":
                path=candidate
                expected=round(sum(law.exact))
                break
        assert path is not None
        rows,proofs=[],[]
        for seed in range(210201,210209):
            item,check=get(rt,root,path,seed,packet["public"],witness=True)
            assert check is not None
            before,after=(x["board"] for x in item["observe"])
            observed=len(after["hand"])-len(before["hand"])+1
            assert observed==expected,(observed,expected)
            item["drawn"]=observed
            rows.append(item)
            proofs.append(check)
        verify(rt,rows,proofs)
        assert all(r["verified"] for r in rows)
        duplicate=None
        for rec in fixed:
            if rec["split"]!="dev":continue
            data=read(open_pin(rec["recipe"]))
            c=next(r["context"] for r in data["routes"] if "context" in r)
            choices=[r for r in c["actions"] if r["hand_slot"] is not None]
            for a,b in combinations(choices,2):
                i,j=a["hand_slot"],b["hand_slot"]
                if i==j or c["board"]["hand"][i]!=c["board"]["hand"][j]:continue
                x=enc.material(c,data["deck"],[a["native"],b["native"]])
                w=x["weights"]
                assert (w[0,i,0],w[0,j,0],w[1,i,0],w[1,j,0])==(0,1,1,0)
                duplicate=dict(root=rec["id"],card=a["binding"]["card"],native=[a["native"],b["native"]],slots=[i,j])
                break
            if duplicate:break
    assert duplicate is not None
    archive=RAW/"native-exact-witness.json.gz"
    save(archive,dict(root=root,recipe=exact["recipe"],expected=expected,rows=rows))
    from draw_paths import pin
    save(OUT/"native-receipt.json",dict(draw_witness=pin(archive),exact_samples=len(rows),duplicate=duplicate))
    print("Native exact draws and binding",len(rows),duplicate,flush=True)


if __name__=="__main__":run()
