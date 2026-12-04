"""Diagnostic cap and conditional-head ablation on the same development fights."""
from crossed import *
from gate import source
from statistics_value import clustered

class Tuned(Scorer):
    def __init__(self,path):
        super().__init__(path);self.base=self.organizer.signals;self.local=threading.local()
        self.organizer.signals=self.signals
        self.plan=self.organizer
        self.organizer=self.organize
    def organize(self,obs,request):
        result=self.plan(obs,request)
        key=getattr(self.local,"ablation","")
        if request["mode"]=="refresh" or key not in ("reference","pooled"):return result
        dims=result["dimensions"]
        if key=="pooled":
            for label in ("use","target","order","aux"):
                if label in dims:dims[label]=result["limit"]
        else:
            retained=8
            for _ in range(retained):
                donors=[label for label,n in dims.items() if label!="reference" and n>2]
                if not donors:break
                largest=max(donors,key=dims.get)
                dims[largest]-=1;dims["reference"]+=1
        return result
    def signals(self,obs):
        values=self.base(obs)
        key=getattr(self.local,"ablation","")
        if key in ("use","joint"):values[1]=np.zeros_like(values[1])
        if key in ("target","joint"):
            for i in (4,6):values[i]=np.zeros_like(values[i])
        return values
    def diagnostic(self,arm,jobs,cap,ablation):
        self.local.ablation=ablation
        try:return self.run(arm,jobs,cap)[0]
        finally:self.local.ablation=""

def main():
    conf=read(OUT/"protocol.json")["policy"];sc=Tuned(ASSET/conf["checkpoint"]["path"])
    cases=source("dev",48);worlds=[x[0]["seed"] for x in cases]
    settings=[("A",32,""),("C",24,""),("D",40,""),("C",64,""),("C",40,"use"),("C",40,""),("C",40,"target"),("D",64,""),("C",40,"joint"),("C",40,"reference"),("D",40,"pooled")]
    records={};metrics={}
    for arm,cap,ablation in settings:
        label=f"{arm}{cap}"+("-"+ablation if ablation else "")
        start=time.perf_counter();cpu=job_cpu()
        def run(chunk):
            jobs=[q for q,f in chunk]
            raw=sc.diagnostic(arm,jobs,cap,ablation);answers=[];replay=[]
            for q,w in zip(jobs,raw):
                f,=w["settled"];acts=[x[1] for x in f["actions"]]
                replay.append(dict(q,force=acts,open=True));answers.append(dict(world=q["seed"],hp=f["hp"],win=f["win"],actions=acts,cost=dict(menu_data(w,True)[0])))
            ref=p.sim(replay,p.wire.TEACH)
            for row,w in zip(answers,ref):
                f,=w["settled"];assert [x[1] for x in f["actions"]]==row["actions"] and f["hp"]==row["hp"] and f["win"]==row["win"]
            return answers
        with ThreadPoolExecutor(10) as pool:
            rows=[r for chunk in pool.map(run,[cases[i:i+8] for i in range(0,len(cases),8)]) for r in chunk]
        assert [r["world"] for r in rows]==worlds
        records[label]=rows;n=len(rows);stats=sum((Counter(r["cost"]) for r in rows),Counter())
        metrics[label]=dict(hp=mean(r["hp"] for r in rows),death=sum(not r["win"] for r in rows),fights=n,wall=time.perf_counter()-start,cpu=job_cpu()-cpu,cost=dict(stats))
        print(label,metrics[label]["hp"],flush=True)
    contrasts={}
    for a,b in [("C40","C64"),("D40","D64"),("C24","C40"),("C40","C40-use"),("C40","C40-target"),("C40","C40-joint"),("C40","C40-reference"),("D40","D40-pooled"),("A32","C64")]:
        r,t=records[a],records[b]
        contrasts[b+"-"+a]=clustered(worlds,[q["hp"]-z["hp"] for q,z in zip(t,r)])
    path=RAW/"diagnosis-budget-and-head-tapes.json.gz";write(path,records)
    write(OUT/"diagnostic-budget.json",dict(worlds=len(set(worlds)),fights=len(worlds),settings=settings,metrics=metrics,contrasts=contrasts,artifact=bindings(path),
       comparability="Diagnostic only. Vary a prespecified cap or neutralize only learned conditional use and/or target offsets. Native evaluation and publicly scored order retained."))
if __name__=="__main__":main()
