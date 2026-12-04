"""Integrate priced candidates; neutral evaluation is used solely on uncovered probability mass."""
from common import *
from collections import Counter
import orjson
from runtime import absent

def integrate(packet,raw,passed,priced):
    groups=packet["groups"]
    order=sorted(((x,g) for x,g in zip(priced,groups) if x is not None),key=lambda z:-z[0])
    a,b=packet["bag"];c,d=packet["shuffle"]
    def none(gs):
        ka=kb=0
        for g in gs:
            if g["known"]:return 0.
            ka+=g["middle"];kb+=g["discard"]
        return absent(a,b,ka)*absent(c,d,kb)
    high=[];remaining=1.;value=0.
    for score,g in order:
        high.append(g);p=none(high)
        value+=(remaining-p)*(max(score,passed) if passed is not None else score)
        remaining=p
        if remaining==0.:break
    unknown=[g for x,g in zip(priced,groups) if x is None and g["legal"]!=0]
    clean=none(high+unknown) if remaining else 0.
    neutral=max(0.,remaining-clean)
    return value+neutral*raw+clean*(passed if passed is not None else raw),neutral

class ProbeJudge:
    def __init__(self,sc,alpha,detail=False):self.sc=sc;self.alpha=alpha;self.detail=detail;self.rows=[]
    def __call__(self,q):
        start=time.perf_counter_ns();ends=[o["end"] for o in q["c_menu"]]
        raw=self.sc.values(ends,q["deck"])
        packets=q.get("approx_packets") or [None]*len(ends)
        keys={};states=[];cost=Counter(candidates=len(raw),base_rows=sum(not b.get("terminal") for b in ends))
        def state(b,delta):
            if delta is None:return None
            if delta.get("terminal"):
                cost.update(probe_terminals=1,run_settlement_diff=int(delta.get("core_hp",delta["hp"])!=delta["hp"]))
                return ("hp",float(delta["hp"]))
            x=b|delta;key=orjson.dumps(x)
            if key in keys:cost.update(successor_cache_hits=1)
            else:keys[key]=len(states);states.append(x)
            return ("state",keys[key])
        refs=[]
        for packet,b in zip(packets,ends):
            if not packet or "missing" in packet or b.get("terminal"):
                if packet:cost["transitions"]+=packet["transitions"]
                refs.append(None);continue
            assert packet["approx"]
            cost.update(probed=1,attempts=packet["attempts"],failed=packet["failed"],transitions=packet["transitions"],types=packet["types"])
            groups=[]
            for g in packet["groups"]:
                arr=[]
                for _,method,d in g["outcomes"]:
                    arr.append(state(b,d));cost["method_"+method]+=1
                cost["fully_priced_targets"]+=int(g["legal"] is not None and g["legal"]>0 and len(arr)==g["legal"] and all(x is not None for x in arr))
                if g["legal"] is None or (len(arr)!=g["legal"] or any(x is None for x in arr)):cost["incomplete_groups"]+=1
                groups.append(arr)
            refs.append((state(b,packet["pass"][1]),groups))
        values=self.sc.values(states,q["deck"]) if states else []
        def resolve(r):
            if r is None:return None
            return r[1] if r[0]=="hp" else values[r[1]]
        probe=[];diag=[]
        cost["probe_rows"]=len(states)
        tick=time.perf_counter_ns()
        for w,packet,ref in zip(raw,packets,refs):
            if ref is None:probe.append(w);diag.append(None);continue
            passed=resolve(ref[0])
            priced=[max((resolve(x) for x in g if x is not None),default=None) for g in ref[1]]
            val,neutral=integrate(packet,w,passed,priced)
            cost["neutral_mass"]+=neutral
            probe.append(val)
            diag.append(dict(pass_value=passed,values=priced,neutral=neutral) if self.detail else None)
        cost["probability_ns"]=time.perf_counter_ns()-tick
        fixed=[a if end.get("terminal") else (1-self.alpha)*a+self.alpha*b for a,b,end in zip(raw,probe,ends)]
        eligible=[i for i,e in enumerate(ends) if not e.get("terminal") or e["hp"]>0] or list(range(len(ends)))
        chosen=max(eligible,key=fixed.__getitem__)
        cost["score_ns"]=time.perf_counter_ns()-start
        self.rows.append(dict(raw=raw,probe=probe,chosen=chosen,baseline=max(eligible,key=raw.__getitem__),cost=dict(cost),details=diag if self.detail else None))
        return chosen
