"""Publish unpruned physical menus alongside the deployed, normalized probabilities."""
import gzip,json
from diagnose import *
def run():
    compact(OUT/"manual-prefixes.json.gz",[dict(root=root,original_actions=tape) for root,tape in manual()])
    for arm in ("REP4B","Latest","EMA","R0-T"):
        dest=WORK/"diagnose"/arm
        w=Workers(EXE.with_name("rep6prof.exe"),EXP.parent,dest,4)
        try:
            w.publish()
            cases=manual()
            entries=[r for r,t in cases]
            entries.append({**entries[0],"fixture":True,"id":"five"})
            replay=combat(w,entries,arm,True)
            decisions=[]
            for root,tape in cases:
                exact=[{**root,"prefix":root["prefix"]+tape[:i],"id":i,"one_step":True} for i in range(len(tape))]
                decisions.extend(combat(w,exact,arm,True))
            p=OUT/(arm+"-manual.json.gz")
            data=json.loads(gzip.decompress(p.read_bytes()))
            for key,rows in (("fights",replay),("decisions",decisions)):
                for old,r in zip(data[key],rows):
                    assert old["hash"]==r["hash"] and len(old["detail"])==len(r["detail"])
                    for a,b in zip(old["detail"],r["detail"]):
                        assert a["native"]==b["native"] and a["prob"]==b["prob"]
                        a["all_legal"]=b["all_legal"]
                        if arm=="REP4B":a["future"]=None
            compact(p,data)
        finally:w.close()
if __name__=="__main__":run()
