"""First pre-draw C or terminal, with the accepted native per-target event attribution."""
from demand_config import *
import native_jobs  # Initialize the frozen archive and effect module paths.
from archive import projection
from effects import delta,effect,kind

def segment(ep,event_steps,start):
    bi,k,c=next((bi,k,c) for bi,(k,c) in enumerate(ep["boundaries"]) if k>=start)
    ep["first"]=next((e["max_hp"] for e in ep["steps"][0]["board"]["enemies"] if kind(e)=="TestSubject"),0)
    def project(board,ids):
        return projection(board,ids,ep["enc"],ep["first"],ep["cards"])
    steps=ep["steps"];z0=project(steps[start]["board"],steps[start]["enemy_ids"]);p=z0
    before=[];changes=[];a=l=0
    recovered=healing=legacy_loss=0
    for i in range(start,k+1):
        before.append([a,l])
        events=event_steps[i][:1] if i==k else event_steps[i]
        q=project(c["board"],c["ids"]) if i==k else project(steps[i+1]["board"],steps[i+1]["enemy_ids"])
        all_events=[e for _,rows in events for e in rows]
        v=delta(p,q,steps[i],ep,[e for e in all_events if e[1]!="rep9d_hp"])
        legacy_loss+=v["player_loss"]
        hp=p["board"]["hp"];gross=0
        for _,who,old,new,_,source,_,_ in all_events:
            if who!="rep9d_hp":continue
            assert hp==old,(ep["id"],i,steps[i]["action"],hp,old,all_events)
            gross+=max(0,old-new);recovered+=max(0,new-old)
            if source=="heal":healing+=max(0,new-old)
            hp=new
        assert hp==q["board"]["hp"],(ep["id"],i,hp,q["board"]["hp"],all_events)
        v["player_loss"]=gross
        changes.append(v);p=q;a+=sum(v["actual"].values());l+=v["player_loss"]
    horizon="terminal" if c["draw"]<0 else "C"
    z=effect(z0,p,changes,horizon,int(ep["status"]=="BattleVictory"))
    assert (z["damage"],z["player_hit_loss"])==(a,l)
    z["prep_steps"]=[i for i,x in enumerate(changes[:-1]) if x["prep"]]
    z["prep_cards"]=[x["card"] for x in changes[:-1] if x["prep"]]
    z.update(player_recovery=recovered,player_healing=healing,legacy_hit_loss=legacy_loss)
    assert recovered-l==p["board"]["hp"]-z0["board"]["hp"]
    return bi,k+1,horizon,before,z
