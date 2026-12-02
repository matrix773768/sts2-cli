"""First-decision distributions at the common temperature, using only archived public logits."""
import math
from collections import defaultdict,Counter
from joint import *

def main():
    totals=defaultdict(Counter);roots=0
    for path in sorted((OUT/"confirm").glob("*.gz")):
        for g in gz(path)["groups"]:
            r0=g["attempts"][0]
            if len(r0["first_logits"])<2:continue
            roots+=1
            probs=defaultdict(list)
            for r in g["attempts"]:
                z=r["first_logits"];top=max(z)
                ex=[math.exp((v-top)/1.5) for v in z];w=sum(ex)
                probs[r["arm"]].append([v/w for v in ex])
            for t in "BDFG":
                pp=probs[t];b=probs["B"][0]
                tv=sum(sum(abs(x-y) for x,y in zip(p,b))/2 for p in pp)/len(pp)
                ent=sum(-sum(x*math.log(x) for x in p if x>0) for p in pp)/len(pp)
                top=sum(max(p) for p in pp)/len(pp)
                totals[t].update(dict(tv_from_B=tv,entropy_nats=ent,top_probability=top))
    save(RESULT/"first-menu.json",dict(multiaction_roots=roots,temperature=1.5,
        mean={t:{k:v/roots for k,v in m.items()} for t,m in totals.items()}))
if __name__=="__main__":main()
