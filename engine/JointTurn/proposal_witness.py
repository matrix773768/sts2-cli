"""Bind frozen A's complete plan to native root instances, then trace proposal and scheduling coverage."""
from crossed import *
from concurrent.futures import ThreadPoolExecutor
from collections import Counter,defaultdict

STORE=RAW/"diagnosis-candidate-modeled-roots.json.gz"
def main():
    cfg=read(OUT/"protocol.json")["policy"];sc=Cross(cfg)
    packet=p.load(STORE);first=[r for r in packet["roots"] if r["arms"]["A"]["deployed"]]
    rows=[];by=defaultdict(Counter)
    def one(r):
        chosen=list(r["arms"]["A"]["choice"])
        q=p.full(r["world"],task="C",pct=0,act=1,floor=r["floor"],room=r["room"],enc=r["enc"],boss=int(r["room"]=="Boss"),
            prefix=r["prefix"],measure_prefix=True,one_step=True,detail=True,open=True)
        root=len(q["prefix"])
        w,=p.wire.simulate([dict(seed=q["seed"],native_tape=q["prefix"]+chosen)],BUILD/"teacher-full.exe")
        own=[x for x in w["obs"] if x[0]>=root];assert len(own)==len(chosen)
        ob=own[0][4];ids=ob["uids"][:len(ob["board"]["hand"])];enemy_ids=ob["enemy_ids"]
        play=[];mapping={};outside_count=0;aux=0
        for step,_,_,action,v in own:
            _,slot,dst=next(x for x in v["legal"] if x[0]==action)
            if slot<0:
                if slot==-2:aux+=1
                continue
            uid=v["uids"][slot]
            if uid not in ids:
                outside_count+=1
                continue
            i=ids.index(uid)
            aimed=v["enemy_ids"][dst] if dst>=0 else None
            target=enemy_ids.index(aimed) if aimed in enemy_ids else -1
            if i not in play:play.append(i);mapping[i]=target
        variants={}
        for arm in ("C","S","D"):
            w,_,qs=sc.run_alt(arm,[q],True)
            ctrl,=w[0]["search_log"];data=next(ans for message,ans in qs if message["mode"]==arm)
            plans=data["plans"];match=[]
            for i,p0 in enumerate(plans):
                if set(p0["sub"])==set(play):
                    good=all(not p0["targets"][k] or p0["targets"][k][0]==mapping.get(s,-1) for k,s in enumerate(p0["sub"]))
                    obey=all(play.index(s)<play.index(t) for s,t,weight in p0["edges"] if s in play and t in play)
                    match.append([i+1,good,obey])
            closure=any(c["actions"]==chosen for c in ctrl["options"])
            attempted={t["trial"]:t for t in ctrl.get("trace",[])}
            explicit=[t for t in match if t[1] and t[2]]
            variants[arm]=dict(contains_subset=bool(match),formed_target_and_order=bool(explicit),attempted_explicit=sum(t[0] in attempted for t in explicit),
                got_actual_route=closure,proposal_count=len(plans),native_spent=ctrl["stats"]["steps"],budget=ctrl["limit"],
                reason=[attempted[t[0]]["exit"] if t[0] in attempted else "not_attempted" for t in explicit],
                proposals=plans,trace=ctrl.get("trace",[]),deployed="chosen" in ctrl)
        return dict(world=q["seed"],floor=q["floor"],prefix=q["prefix"],A_path=chosen,initial_slots=play,initial_targets=mapping,
          played_card_not_in_root_hand=outside_count,auxiliary_actions=aux,variants=variants)
    with ThreadPoolExecutor(8) as pool:rows=list(pool.map(one,first))
    for r in rows:
        for k,v in r["variants"].items():
            c=by[k];c.update(roots=1,contains_subset=v["contains_subset"],contains_primary_target_and_order=v["formed_target_and_order"],
                           compatible_recipe_tried=v["attempted_explicit"]>0,closed_exact_A_route=v["got_actual_route"],
                           with_generated_or_aux=bool(r["played_card_not_in_root_hand"] or r["auxiliary_actions"]),
                           spent=v["native_spent"],capacity=v["budget"])
            if v["formed_target_and_order"] and not v["got_actual_route"]:
                c["wanted_recipe_no_exact_closure"]+=1
                for q in set(v["reason"]):c["proposal_reason_"+q]+=1
    path=RAW/"diagnosis-proposal-funnel.json.gz";write(path,rows)
    write(OUT/"diagnostic-proposal-funnel.json",dict(n=len(rows),counts={k:dict(v) for k,v in by.items()},artifact=bindings(path),
        interpretation="A deployed paths restored with UIDs for label binding only. Exact current hand subset, primary targets and precedence consistency are diagnostic upper bounds on each guide; the native scheduler can diverge. Aux and generated cards recorded."))
if __name__=="__main__":main()
