"""Temperature diagnostic on the actual R3 occupancy distribution at each temperature."""
from amplitude import *
from run_amp import entropy,select_specs
from select_amp import read_groups
from candidates import seed_for

def main():
    temp=js(RESULT/"selection.json")["temperature"]
    ss=select_specs("greedy")
    archived={(g["world"],r["rep"]):r for g in read_groups("dev") for r in g["attempts"] if r["arm"]=="B"}
    d=[r for g in read_groups("dev") if g["world"] in {s["world"] for s in ss} for r in g["attempts"] if r["arm"]=="s1"]
    target=[r["entropy"]["1.5"] for r in d]
    def summarize(rr):
        f=[v[2] for v in rr if v[2] is not None]
        return dict(first=sum(f)/len(f),all_multi=sum(v[0] for v in rr)/sum(v[1] for v in rr),eligible=sum(v[1] for v in rr),first_n=len(f))
    metrics={};results=[];start=time.monotonic()
    with workers(exe=BASE,scratch=OUT) as w:
        for t in sorted({1.25,1.5,temp,2.,2.5}):
            rr=[]
            for off in range(0,len(ss),8):
                tasks=[(s,r,dict(task(s,"B",r),temperature=t)) for s in ss[off:off+8] for r in range(9)]
                for (s,rep,j),row in zip(tasks,run(w,[j for _,_,j in tasks]),strict=True):
                    rec=extract(row,s,j,"B",rep,Pool());logits=[v["logits"] for v in rec["path"]]
                    if t==1.5:assert fingerprint(rec)==archived[s["world"],rep]["full_digest"]
                    hs=[entropy(v,t) for v in logits if len(v)>1]
                    e=[sum(hs),len(hs),entropy(logits[0],t) if logits and len(logits[0])>1 else None];rr.append(e)
                    results.append(dict(world=s["world"],rep=rep,temp=t,entropy=e,route=rec["physical_route"],boundary=rec["boundary"]))
            metrics[str(t)]=summarize(rr)
    zipout(OUT/"entropy-onpolicy.json.gz",results)
    save(RESULT/"entropy-onpolicy.json",dict(roots=len(ss),attempts=len(results),D=summarize(target),R3=metrics,
        seconds=time.monotonic()-start,protocol="Post-lock occupancy check on development roots. No reselection."))
if __name__=="__main__":main()
