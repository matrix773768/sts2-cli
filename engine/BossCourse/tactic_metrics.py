"""Describe actual unique routes, denominators, turn effects and paired validation arms."""
from collections import Counter,defaultdict
from statistics import mean
import sqlite3
from common import *
from library import DB,GROUPS,get_route
from metrics import q
from replay import episode

def main():
    out={}
    with sqlite3.connect(DB) as db:
        def col(sql):return db.execute(sql).fetchone()[0]
        ref="(select distinct route from comparison where better_local or better_final)"
        valid=f"(r.flags>0 or r.id in {ref})"
        out["counts"]={k:col("select count(*) from "+k) for k in ("episode","public_state","route","occurrence","edge")}
        out["valid"]=col("select count(*) from route r where "+valid)
        out["valid_occ"]=col("select count(*) from occurrence o join route r on r.id=o.route where "+valid)
        out["roots_worlds_builds"]=db.execute("select count(distinct root),count(distinct world),count(distinct build) from episode").fetchone()
        out["sources"]=[]
        for group in GROUPS:
            attempts=read(WORK/("attempts-"+group+".json.gz"))
            n,w,b,roots,wins=db.execute("select count(*),count(distinct world),count(distinct build),count(distinct root),sum(win) from episode where arm_group=?",(group,)).fetchone()
            occ,routes=db.execute("select count(*),count(distinct o.route) from occurrence o join episode e on e.id=o.ep where e.arm_group=?",(group,)).fetchone()
            out["sources"].append(dict(group=group,n=n,worlds=w,builds=b,roots=roots,wins=wins,occ=occ,distinct=routes,
                               steps=attempts["steps"],seconds=attempts["seconds"]))
        out["class"]={c:col(f"select count(*) from route where flags & {mask}") for c,mask in (("A",1),("B",2),("C",4),("E",16))}
        out["class"]["D"]=col("select count(*) from "+ref)
        out["lengths"]=db.execute("select length,count(*) from route r where "+valid+" group by length order by length").fetchall()
        out["boundaries"]=db.execute("select kind,count(*),count(distinct key) from edge group by kind").fetchall()
        full=" from occurrence o join edge d on d.ep=o.ep and d.ordinal=o.boundary where o.begin=d.turn_start"
        out["full_turns"]=db.execute("select count(*),count(distinct route)"+full).fetchone()
        filters={"eligible":valid,"full_turn":"r.id in (select distinct route"+full+")"}
        out["effects"]={}
        for key,where in filters.items():
            metrics=defaultdict(list)
            for (val,) in db.execute("select z from route r where "+where):
                z=json.loads(val)
                for k in ("damage","bar_damage","hp","block","energy","strength","drinks","player_hit_loss","settlement_hit_loss","settlement_enemy_loss"):
                    if z[k] is not None:metrics[k].append(z[k])
                for k in ("targeted_kills","permanent_kills","phase_changes","exhausted","inventory","unassigned_events"):
                    metrics[k].append(int(bool(z[k])))
            out["effects"][key]={k:dict(n=len(v),nonzero=sum(x!=0 for x in v),q=q(v),max=max(v),avg=round(mean(v),4)) for k,v in metrics.items()}
        db.executescript("""create temp table competitors as select c.root,c.h,r.state,r.horizon,count(*) n,
          sum(c.greedy) baseline,sum(c.pareto) front,sum(c.better_local) local,sum(c.better_final) final
          from comparison c join route r on c.route=r.id group by c.root,c.h,r.state,r.horizon;""")
        out["compared"]=db.execute("select count(*),sum(n),sum(front),sum(local),sum(final),sum(local>0),sum(final>0) from competitors where n>1 and baseline>0").fetchone()
        out["pareto"]=db.execute("select count(*),sum(n),sum(front) from competitors where n>1").fetchone()
        out["old52"]=db.execute("""select count(distinct e.root),count(distinct e.world),count(distinct e.build),count(distinct o.route)
          from episode e join occurrence o on o.ep=e.id where e.arm_group in ('primary','prior-remainder')""").fetchone()
        designs=read(WORK/"menu-design.json.gz");width=Counter();ranks=[]
        for case in designs:
            xs=db.execute("select id,win from episode where root=? and arm_group='menu'",(case["root"],)).fetchall()
            for eid,won in xs:
                ep=episode(eid);step=ep["steps"][case["step"]];idx=step["chosen_slot"];value=step["logits"][idx]
                rank=1+sum(s>value for s in step["logits"]);ranks.append(rank)
                if rank>3:width["outside"]+=1;width["outside_win"]+=won
            width["any_win"]+=any(w for _,w in xs)
        out["width"]=dict(width,actions=len(ranks),max_rank=max(ranks),menu_q=q([x["size"] for x in designs]))
        design=read(WORK/"verification.json.gz");verification={}
        for arm in ("base","alternative"):
            totals=Counter()
            for row in design:
                template=row["arms"][arm];trials=template["trials"]
                counts=Counter({k:sum(x[k] for x in trials) for k in ("win","exact","effect")})
                s=get_route(db,template["template"],template["template_ep"])
                free=any(len(z["menu"])>1 for z in s["actions"][1:])
                totals.update(counts);totals["roots"]+=1;totals["n"]+=len(trials)
                totals["free"]+=free;totals["effect6"]+=counts["effect"]>=6
                totals["exact2"]+=free and counts["exact"]>=2;totals["exact6"]+=free and counts["exact"]>=6
                totals["win6"]+=counts["win"]>=6;totals["any_win"]+=counts["win"]>0
            verification[arm]=totals
        pair=Counter();rootdiff=Counter()
        for row in design:
            a=row["arms"]["alternative"]["trials"];b=row["arms"]["base"]["trials"]
            delta=sum(x["win"] for x in a)-sum(x["win"] for x in b);rootdiff[str((delta>0)-(delta<0))]+=1
            for x,y in zip(a,b):pair[str(int(x["win"]))+"/"+str(int(y["win"]))]+=1
        out["verification"]=verification;out["paired_wins"]=pair;out["rootdiff"]=rootdiff
        # Example chosen for exposition from actual paired alternative/reference turn endpoints.
        examples=[]
        for row in design:
            arms={};passes=True
            for arm,v in row["arms"].items():
                s=get_route(db,v["template"],v["template_ep"]);z=s["effect"]
                if s["boundary_index"]<0:passes=False;break
                cards=[]
                for a in s["actions"]:
                    cards.append(dict(action=a["action"],binding=a["binding"],rank=a["rank"]))
                arms[arm]=dict(id=s["id"],ep=s["episode"],state=s["start"]["key"],length=len(cards),actions=cards,
                              hp=z["resolution_hp"],damage=z["damage"],block=z["block"],p=z["progress1"],win=s["final"]["win"],
                              reward=s["final"]["reward"],exact=sum(x["exact"] for x in v["trials"]),wins=sum(x["win"] for x in v["trials"]))
            if passes and arms["alternative"]["state"]==arms["base"]["state"]:
                examples.append(dict(root=row["root"],base=arms["base"],alternative=arms["alternative"]))
        out["example"]=max(examples,key=lambda x:(x["alternative"]["hp"]-x["base"]["hp"],x["alternative"]["wins"]))
        cross=read(WORK/"rescored.json.gz");ranks=[s["rank"] for row in cross for s in row["scores"]]
        out["rescored"]=dict(episodes=len(cross),n=len(ranks),top1=ranks.count(1),top3=sum(r<=3 for r in ranks),max=max(ranks),q=q(ranks))
        c=read(WORK/"c-restores.json.gz")
        out["restore"]={str(sample):dict(n=sum(t["sampled"]==sample for t in c),same=sum(t["sampled"]==sample and t["same"] for t in c)) for sample in (True,False)}
    write(WORK/"tactic-metrics.json.gz",out)
if __name__=="__main__":main()
