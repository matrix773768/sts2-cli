"""Spread scarce, capped entrance exposures over the night. Identity and caps stay fixed."""
import math
from roots import Draw

def make_plan(stock,success,seconds,episodes_per_s,seconds_per_update):
    weights={}
    for k in stock:
        act,room=k.split("/")
        mass=.07 if room.startswith("boss") else {"1":.10,"2":.46,"3":.16}[act]/2
        weights[k]=mass*(1.5-success.get(k,.5))
    total=sum(weights.values())
    demand={k:math.ceil(episodes_per_s*seconds*w/total) for k,w in weights.items()}
    limited={k:s["remaining"] for k,s in stock.items() if s["remaining"]<1.20*demand[k]}
    if all(k in limited for k in stock):raise ValueError("insufficient aggregate exposure reserve")
    return dict(seconds=seconds,updates=math.ceil(1.20*seconds/seconds_per_update),expected=demand,
                limited=limited,spent={k:0 for k in limited},completed=0,
                starting_remaining={k:s["remaining"] for k,s in stock.items()})
class PacedDraw(Draw):
    def __init__(self,groups,state,rng):
        super().__init__(groups,state,rng)
        self.plan=state["rep7b_pacing"]
        p=self.plan
        fraction=min(1.,(p["completed"]+1)/p["updates"])
        self.allow={k:max(0,math.ceil(n*fraction)-p["spent"][k]) for k,n in p["limited"].items()}
        for k,v in self.allow.items():
            if not v:self.groups.pop(k,None)
    def get(self):
        from train_support import root_key
        root=super().get()
        k=root_key(root)
        if k in self.allow:
            self.plan["spent"][k]+=1;self.allow[k]-=1
            if self.allow[k]==0:self.groups.pop(k,None)
        return root
