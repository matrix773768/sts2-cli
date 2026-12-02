"""Separate restricted-prior diagnostic. One public EndTurn takes each certified opening to C."""
from collections import Counter
import math,shutil,time
from survey import *
from survey_panels import exclusions
from posterior_build import POST_EXE
from candidates import task,Pool,extract,fingerprint
COUNT=64
TARGET=16
def harvest():
    known=exclusions();seen=set();panel=[];reason=Counter();donors=0;probes=0
    plain="REP9D1_PLAIN_OPENING" in os.environ
    start=3774000000 if plain else 3773000000
    prefix="plain" if plain else "posterior"
    # This diagnostic samples only fresh development worlds. Lock all nine goals first.
    save(OUT/(prefix+"-contract.json"),dict(start=start,max_donors=4096,max_roots=TARGET,replicates=COUNT,grid=GRID,
        prior="PublicRoot.opening -> deterministic EndTurn, probability-one pre-draw C -> PublicRoot.sample; A0 Seapunk only",
        stop="first 16 distinct eligible C; screen in donor order, no sampled outcomes used",partition="learning"))
    with workers(exe=POST_EXE,scratch=OUT) as w:
        world=start
        while donors<4096 and len(panel)<TARGET:
            seeds=[]
            while len(seeds)<32:
                if split(world)=="learning" and world not in known:seeds.append(world)
                world+=1
            jobs=[dict(fulljob(s),record_roots=True) for s in seeds];roots=[]
            for j,row in zip(jobs,run(w,jobs),strict=True):
                es=[e for e in row.get("entries",[]) if e["enc"].startswith("SEAPUNK")]
                if es:
                    e=es[0];roots.append(dict(e,seed=j["seed"],prefix=row["tape"][:e["pos"]],assist=False,id=stable("A0-development",j["seed"],e["floor"])))
            donors+=len(seeds)
            if not roots:continue
            probes+=len(roots)
            probe=run(w,[dict(fight(r,0),posterior_probe=True) for r in roots])
            for r,p in zip(roots,probe):
                if not p["eligible"]:reason[p["reason"]]+=1;continue
                j=fight(r,0,witness=True,effect_events=True)
                # Look only at the opening menu to bind the predetermined EndTurn.
                first=run(w,[j])[0];s=first["detail"][0]
                idx=first["menus"][s["full_menu"]].index("EndTurn")
                j["script"]=[[s["key"],idx]];ref=run(w,[dict(j,survey=False)])[0]
                assert ref["script_hits"]==1
                i,c=ref["boundaries"][0];assert i==0 and c["draw"]>=0
                c=dict(c,board=expanded(c["board"],ref["cards"]))
                public=fingerprint([c["board"],c["draw"],c["side_fired"],ref["resources"]["card_names"]])
                if public in seen:continue
                seen.add(public);j["restore_c"]=dict(step=0,ordinal=0,state=c)
                panel.append(dict(world=r["seed"],kind="C",source="posterior",part="learning",family="world/"+str(r["seed"]),root=r,
                    job=j,build=ref["resources"]["build"],anchor=stable(c),public=public))
                if len(panel)==TARGET:break
            if donors%256==0:print(donors,probes,len(panel),flush=True)
    save(OUT/(prefix+"-screen.json"),dict(donors=donors,probes=probes,eligible=len(panel),reasons=reason))
    zipout(OUT/(prefix+"-roots.json.gz"),panel)
def evaluate():
    prefix="plain" if "REP9D1_PLAIN_OPENING" in os.environ else "posterior"
    panel=gz(OUT/(prefix+"-roots.json.gz"));out=OUT/prefix;out.mkdir(exist_ok=True)
    with workers(exe=POST_EXE,scratch=OUT) as w:
        for d in w.dirs:shutil.copyfile(assets.verify(HEAD),d/"demand.json")
        for ri,s in enumerate(panel):
            dest=out/(str(s["world"])+".json.gz")
            if dest.exists():continue
            attempts=[];pool=Pool();t=time.monotonic()
            ref=run(w,[task(s,"A",0)])[0];st=ref["detail"][0]
            public_prefix=dict(map=ref["public_map"],combat_prefix=[dict(board=expanded(st["board"],ref["cards"]),
                legal=ref["menus"][st["full_menu"]],action=st["action"],history=st["history"],events=st["events"][:1])],anchor=s["anchor"])
            for off in range(0,COUNT,8):
                tasks=[]
                for game in range(off,off+8):
                    seed=int(stable("public game stream",s["world"],game)[:15],16)
                    for g in range(9):tasks.append((game,g,dict(task(s,"C",g),game_sample=seed)))
                for (game,g,j),row in zip(tasks,run(w,[j for _,_,j in tasks]),strict=True):
                    r=extract(row,s,j,"C",g,pool);r.update(game=game,game_seed=j["game_sample"])
                    attempts.append(r)
            zipout(dest,dict(spec=s,pool=vars(pool),attempts=attempts,public_prefix=public_prefix,wall_seconds=time.monotonic()-t))
            print(ri,len(panel),len(attempts),flush=True)
def main_probe():
    os.environ.pop("REP9D1_PLAIN_OPENING",None)
    os.environ["REP9D1_MAIN_PROBE"]="1"
    ss=[s for src in ("natural","historical") for s in gz(OUT/(src+".json.gz")) if s["root"]["enc"].startswith("SEAPUNK")]
    with workers(exe=POST_EXE,scratch=OUT) as w:
        rows=run(w,[dict(s["job"],posterior_probe=True) for s in ss])
    save(RESULT/"main-prior-probe.json",[dict(world=s["world"],source=s["source"],kind=s["kind"],eligible=r["eligible"],reason=r["reason"]) for s,r in zip(ss,rows,strict=True)])

if __name__=="__main__":
    if sys.argv[1]=="harvest":harvest()
    elif sys.argv[1]=="main-probe":main_probe()
    else:evaluate()
