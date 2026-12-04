"""Recover the actual revealed action at its public root and measure the frozen same-root alternative."""
from rollouts import *
from joint_features import encode,pack
import torch
import numpy as np

def main():
    conf=read(OUT/"protocol.json")["policy"];sc=Scorer(ASSET/conf["checkpoint"]["path"])
    observations=[];details=[]
    for arm in ("B","D"):
        receipts=[p.load(pa) for pa in sorted((RAW/"development"/arm).glob("*.json.gz"))]
        all_cases=[]
        for block in receipts:
            for r in block["rows"]:
                for m in r["menus"]:
                    if "actual_reveal" in m:all_cases.append((r,m))
        # Restrict by public trigger identity and source order, never by HP.
        chosen=[x for x in all_cases if x[1].get("revealed_card")=="ShrugItOff"][:24]
        chosen+= [x for x in all_cases if x[1].get("revealed_card")!="ShrugItOff"][:24]
        for z in range(0,len(chosen),8):
            subsection=chosen[z:z+8];jobs=[]
            for row,m in subsection:
                jobs.append(p.full(row["world"],task="C",pct=0,act=1,floor=row["floor"],room=row["room"],boss=int(row["room"]=="Boss"),enc=row["enc"],
                    prefix=row["source"]+row["actions"][:m["step"]],one_step=True,detail=True,measure_prefix=True))
            current,_,qs=sc.run(arm,jobs,40 if arm=="D" else 32,True)
            baseline,_,_=sc.run("A",jobs,32,True)
            for (row,m),u,v in zip(subsection,current,baseline):
                q,=u["search_log"];a,=v["search_log"]
                assert q["actual_reveal"]==m["actual_reveal"] and q["revealed_card"]==m["revealed_card"]
                native_same=v["rows"][0]["native"]==q["actual_reveal"]
                usable=native_same and not a["has_reference"]
                after=next((n for n in row["menus"] if n.get("after_reveal_step")==m["step"]),None)
                details.append(dict(arm=arm,world=row["world"],floor=row["floor"],opening=row["source"],step=m["step"],card=q["revealed_card"],same_a_action=native_same,
                    a_ref=a["has_reference"],actual_reveal=m["actual_reveal"],A_transitions=a["stats"]["steps"],new_transitions=q["stats"]["steps"],
                    A_candidate_C=len(a["options"]),after_count=len(after["candidates"]) if after else None,after_step=after["step"] if after else None,
                    avoided_unusable_transitions=a["stats"]["steps"]-q["stats"]["steps"] if usable else None))
            observations.extend(o["organize"] for o,answer in qs if o.get("mode")!="refresh")
    if observations:
        q=next((o for o in observations if sum(e["hp"]>0 for e in o["board"]["enemies"])>=2 and len(o["board"]["hand"])>=2),None)
        joint_case=None
        if q:
            rows=pack([encode(q)]);inputs=[torch.from_numpy(a) for a in rows];inputs=[inputs[0],*[x.long() for x in inputs[1:]]]
            net=sc.organizer.net
            with torch.inference_mode():
                out=net(*inputs);n=len(q["board"]["hand"]);choices=torch.zeros((1,n))
                five=choices.clone();five[0,:2]=1;choices[0,0]=1;prev=torch.full((1,n),-1)
                uncond=net.condition(out,choices,prev)[0,0].tolist()
                joint=net.condition(out,five,prev)[0,0].tolist()
                first,second=[i for i,e in enumerate(q["board"]["enemies"]) if e["hp"]>0][:2]
                variants=[]
                for k in (first,second):
                    binding=prev.clone();binding[0,1]=k
                    variants.append(net.condition(out,five,binding)[0,0].tolist())
                joint_case=dict(board=q,card0_without_second=uncond,card0_with_second=joint,card0_after_sibling_targeted=variants,
                   sibling_targets=[first,second],conditioned_use_matrix=out[4][0].tolist(),
                   label="Controlled head-input perturbation. Both predictions are model outputs, not mechanism values.")
        write(OUT/"joint-condition-witness.json",dict(checked_observations=len(observations),case=joint_case))
    write(OUT/"reveal-paired-witness.json",dict(sample=details,unchanged_action_and_missing_reference=sum(r["avoided_unusable_transitions"] is not None for r in details),
        observed_avoided_transitions=sum(r["avoided_unusable_transitions"] for r in details if r["avoided_unusable_transitions"] is not None),
        shrugged=sum(r["card"]=="ShrugItOff" for r in details)))
if __name__=="__main__":main()
