"""Retrospective fixed-development measurements and a shared-budget natural battle comparison."""
from evaluate import *
from roots import dump,load
from with_rare import contract
from finish_plan import COMPARISON
def main():
    common=read(OUT/"archives.json")["common"]
    roots=load(OUT/"panel.json.gz")+load(OUT/"panel-rare.json.gz")
    results={}
    for arm in COMPARISON:
        d=WORK/"qualified"/arm
        out=WORK/"curve"/arm
        for step in sorted({0,12,48,96,common,read(OUT/"locked.json")[arm]["step"]}):
            p=(WORK/"engineering"/arm/"start.pt") if step==0 else d/f"stage-{step:06}.pt"
            if not p.exists():p=d/"latest.pt"
            cp=torch.load(p,map_location="cpu",weights_only=False)
            assert cp["state"]["step"]==step
            db,h,_,_,_=learner(arm,cp);publish(db,h,out)
            w=Workers(EXE,EXP.parent,out,8)
            try:
                w.publish()
                rows=policy(w,development())
                results[f"{arm}/{step}"]=dict(rho=h.rho,**metrics(rows))
                if step==common:dump(OUT/(arm+"-common-panel.json.gz"),policy(w,roots))
            finally:w.close()
        save(OUT/"development-curve.json",results)
if __name__=="__main__":main()
