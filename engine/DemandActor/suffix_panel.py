"""Supplement after the main evaluation, selected from unused validation worlds without policy outcomes."""
import itertools
from demand_config import *
from native_jobs import Dataset,held_worlds,workers,run,script,fight
from native_build import EXE
from archive import record,unpack
from measure import segment

def main():
    ds=Dataset();db=readonly(OUT/"census.sqlite")
    original=gz(OUT/"validation-certified.json.gz");banned=held_worlds()|{g["world"] for g in original}
    roots={r:(w,f,b) for r,w,f,b in ds.db.execute("select id,world,family,build from root")}
    shared={s.hex() for s, in ds.db.execute("select sig from route group by sig having count(*)>1")}
    learn={k for k, in ds.db.execute("select key from public_state where part='learning'")}
    candidates={}
    rows=db.execute("""select root,h,state,horizon,sig,ep,i,j,bi,a,l,first,flags,paired,win from seen
       where part='validation' and full=0 and hp>0 and (horizon!='terminal' or win) and j-i<=32
       order by root,h,state,horizon""")
    for key,rr in itertools.groupby(rows,key=lambda r:r[:4]):
        root,h,state,horizon=key;w,f,b=roots[root]
        if w in banned or state in learn:continue
        rr=[r for r in rr if r[4] not in shared]
        pairs=[(x,y) for x,y in itertools.combinations(rr,2) if x[11]!=y[11] and (x[9]-y[9])*(x[10]-y[10])>0]
        if not pairs:continue
        rank=stable("suffix",key)
        if w in candidates and candidates[w][0]<=rank:continue
        x,y=min(pairs,key=lambda pair:stable(pair[0][4],pair[1][4]))
        routes=[dict(sig=r[4],ep=r[5],i=r[6],j=r[7],bi=r[8],a=r[9],l=r[10],first=r[11],combo=bool(r[12]&16),paired=r[13],win=r[14]) for r in (x,y)]
        candidates[w]=(rank,dict(world=w,family=f,build=b,root=root,h=h,state=state,horizon=horizon,full=0,routes=routes))
    panel=[];families=set();selected=[]
    for _,g in sorted(candidates.values(),key=lambda row:row[0]):
        if g["family"] in families:continue
        families.add(g["family"]);selected.append(g)
        if len(selected)==192:break
    zipout(OUT/"suffix-candidates.json.gz",selected)
    with workers(exe=EXE,scratch=OUT) as w:
        for off in range(0,len(selected),8):
            batch=[]
            for g in selected[off:off+8]:
                for r in g["routes"]:
                    item=ds.source("validation",r["ep"]);ep=item["episode"]
                    j=dict(item["job"],prefix=item["root"]["prefix"],witness=True,effect_events=True,eval=True,sample=False,script=script(ep,len(ep["steps"])))
                    batch.append((g,r,item,j))
            for (g,r,item,j),row in zip(batch,run(w,[v[-1] for v in batch]),strict=True):
                ep=item["episode"];assert row["script_hits"]==len(ep["steps"]) and row["actions_hash"]==ep["hash"]
                rec=unpack(record(item["root"],"latest","suffix",j,row,"REP9D0"))
                bi,end,horizon,before,z=segment(rec["episode"],rec["events"]["steps"],r["i"])
                assert (bi,end,horizon,z["damage"])==(r["bi"],r["j"],g["horizon"],r["a"])
                r["l"]=z["player_hit_loss"]
                s=ep["steps"][r["i"]];assert s["key"]==g["state"] and s["native"]==r["first"]
                r["menu"]=s["physical"]
            for g in selected[off:off+8]:
                x,y=sorted(g["routes"],key=lambda v:v["a"])
                if x["l"]>=y["l"] or x["menu"]!=y["menu"]:continue
                goals=[[a,l] for l in (x["l"],y["l"]) for a in (x["a"],y["a"])]
                item=ds.source("validation",x["ep"])
                panel.append(dict(world=g["world"],root=item["root"],group=g,panel="historical-suffix",goals=goals,
                    job=dict(item["job"],prefix=item["root"]["prefix"],script=script(item["episode"],x["i"]))))
    ds.close();db.close();zipout(OUT/"historical-suffix.json.gz",panel)
if __name__=="__main__":main()
