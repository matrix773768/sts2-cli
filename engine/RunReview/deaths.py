"""Replay every fixed-entry death and identify the write that actually dropped player HP to zero."""
from collect import *
from reading import action

def main():
    roots={r["floor"]:r for r in read(OUT/"fight-entries.json")}
    records=[]
    for tag in MODELS:
        failed=[]
        for f,root in roots.items():
            for i,r in enumerate(zipped(LOG/"fixed"/tag/f"{f:02}.json.gz")):
                if r["status"]=="Death":
                    failed.append((f,i,r,dict(fight(root),sample=bool(i),rng=r["rng"],review="all")))
        with worker(tag,OBS) as w:
            replay=runs(w,[job for _,_,_,job in failed])
        for (floor,i,ref,_),r in zip(failed,replay):
            for k in ("steps","settled","status","actions_hash","interventions","final_hp","rng"):
                assert ref[k]==r[k],(tag,floor,k)
            fatal=None
            for step in reversed(r["detail"]):
                dead=[h for h in step["writes"] if h[0]=="rep9d_hp" and h[1]>0 and h[2]==0]
                if dead:
                    paired=[h for h in step["writes"] if h[0]=="player" and h[1:3]==dead[-1][1:3]]
                    fatal=dict(round=step["board"]["round"],action=step["action"],readable=action(step),write=dead[-1],
                        matching_damage_events=paired,terminal_menu_step=step["i"]+1,public_intents=step["board"]["enemies"])
                    break
            records.append(dict(model=tag,floor=floor,mode="T1.5" if i else "greedy",rng=r["rng"],
                 seed=r["seed"],final_hp=r["final_hp"],actions_hash=r["actions_hash"],fatal=fatal))
    pretty(OUT/"fixed-entry-deaths.json",records)
if __name__=="__main__":main()
