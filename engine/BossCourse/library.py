"""Extract and query observed native fragments from outcome-independent exploration and selected historical pairs."""
import argparse
import hashlib
import sqlite3
import tempfile
import time
from collections import Counter
from functools import lru_cache
from common import *
from effects import project,delta,effect,kind
from replay import episode,expanded

DB=WORK/"witness-v01.sqlite"
GROUPS=("primary","prior-remainder","explore","fresh","retest","menu")
FLAGS="ABCDE"
def js(x):return json.dumps(x,separators=(",",":"),sort_keys=True)

DDL="""
create table episode(id text primary key, root text, world integer, build text, h integer,
 stage integer, enc text, model text, source text, arm_group text, rng integer, win integer, reward real);
create table route(id integer primary key,sig text unique, state text, successor text, horizon text,
 length integer, z text, flags integer, damage integer, hp integer, block integer, energy integer,
 dp real, spent integer);
create table occurrence(ep text, route integer, begin integer, end integer, boundary integer,
 primary key(ep,begin,end,boundary));
create table comparison(root text,h integer,route integer,pareto integer,extrema text,
 greedy integer,better_local integer,better_final integer, primary key(root,h,route));
create table edge(ep text,ordinal integer,step integer,turn_start integer,kind text,
 key text,primary key(ep,ordinal));
create table public_state(key text primary key, projection text, ep text, step integer);
create table verification(root text,arm text,template integer,ep text,route integer,rng integer,
 exact integer,effect integer,win integer,reward real,primary key(root,arm,rng));
"""
def flags(mask):return "".join(ch for i,ch in enumerate(FLAGS) if mask&(1<<i))

def extract(db,ep,arm,events=None,projection=None):
    if projection is None:projection=project
    eid=ep["id"];steps=ep["steps"];win=int(ep["status"]=="BattleVictory")
    db.execute("insert into episode values (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (eid,ep["root"],ep["world"],ep["build"],ep["policy"]["pct"],ep["stage"],ep["enc"],
         ep["model"],ep["source"],arm,ep["policy"]["rng"],win,ep["reward"]))
    ep["first"]=next((e["max_hp"] for e in steps[0]["board"]["enemies"] if kind(e)=="TestSubject"),0)
    if events is None:events=read(WORK/"events"/(eid+".json.gz"))
    assert events["episode"]==eid and len(events["steps"])==len(steps)
    nodes=[projection(s["board"],s["enemy_ids"],ep["enc"],ep["first"],ep["cards"]) for s in steps]
    for k,s in enumerate(steps):
        public_digest=digest([expanded(s["board"],ep["cards"]),s["full_menu"]])
        db.execute("insert or ignore into public_state values (?,?,?,?)",(s["key"],public_digest,eid,k))
        if db.execute("select projection from public_state where key=?",(s["key"],)).fetchone()[0]!=public_digest:
            raise ValueError(("public state key collision",eid,k))
    taps={};edge={}
    for bi,(k,c) in enumerate(ep["boundaries"]):
        typ="terminal" if c["draw"]<0 else "C"
        v=projection(c["board"],c["ids"],ep["enc"],ep["first"],ep["cards"])
        key=digest([expanded(c["board"],ep["cards"]),ep["entry"]["card_names"],c["draw"],c["side_fired"]])
        taps[bi]=(v,typ,key)
        edge.setdefault(k,[]).append(bi)
    moves=[(s["key"],s["native"]) for s in steps]
    occ=[];turn_start=0;atom=[]
    def emit(i,j,bi,end_node,endkey,typ,last):
        changes=atom[i:j-1]+[last]
        z=effect(nodes[i],end_node,changes,typ,win)
        if typ!="decision":
            end_turn=next((k for k in range(turn_start,j) if steps[k]["action"]=="EndTurn"),None)
            settlement=None if end_turn is None else atom[end_turn:j-1]+[last]
            # A post-EndTurn choice can split one enemy resolution into several native steps.
            z.update(settlement_hit_loss=sum(c["player_loss"] for c in settlement) if settlement else None,
                     settlement_enemy_loss=sum(c["incoming"] for c in settlement) if settlement else None,
                     settlement_hp_delta=end_node["board"]["hp"]-nodes[end_turn]["board"]["hp"] if settlement else None,
                     settlement_began_before_fragment=end_turn<i if settlement else None)
        mask=int(bool(z.get("observed_down") or z["permanent_kills"] or z["victory"]))
        large=z["damage"]>=10 or z["block"]>=8 or z["energy"]>=1 or z["strength"]>=1
        if large:mask|=2
        if typ!="decision":mask|=4
        if len(changes)>1 and any(c["prep"] for c in changes[:-1]):
            prep=next(k for k,c in enumerate(changes[:-1]) if c["prep"])
            if any(c["dmg"]>=5 or c["block"]>=5 or c["kills"] for c in changes[prep+1:]):
                mask|=16
        # Single-step and full turn observations remain available as exact baselines.
        if not mask and j-i>1:return
        horizon=typ if typ!="decision" else "steps/"+str(j-i)
        encoded=js(z)
        sig=digest([moves[i:j],endkey,horizon,encoded])
        rid=route_id(sig,moves[i][0],endkey,horizon,j-i,encoded,mask,z["damage"],z["hp"],z["block"],z["energy"],
                     (0.0 if z["progress0"] is None else round(z["progress1"]-z["progress0"],9)),z["drinks"]+z["discard_potions"])
        occ.append((eid,rid,i,j,bi))
    @lru_cache(maxsize=256)
    def route_id(*row):
        sig=row[0]
        prior=db.execute("select id from route where sig=?",(sig,)).fetchone()
        if prior:return prior[0]
        return db.execute("insert into route(sig,state,successor,horizon,length,z,flags,damage,hp,block,energy,dp,spent) values (?,?,?,?,?,?,?,?,?,?,?,?,?)",row).lastrowid
    for k,s in enumerate(steps):
        if k in edge:
            endpoints=[(bi,*taps[bi]) for bi in edge[k]]
        elif k+1<len(steps):
            endpoints=[(-1,nodes[k+1],"decision",steps[k+1]["key"])]
        else:raise ValueError(("missing terminal successor",eid,k))
        for ordinal,(bi,last_node,typ,endkey) in enumerate(endpoints):
            if bi>=0:
                db.execute("insert into edge values (?,?,?,?,?,?)",(eid,bi,k,turn_start,typ,endkey))
            parts=events["steps"][k]
            # For a C route stop the event stream inside the action, before the draw.
            segment=parts[:ordinal+1] if bi>=0 else parts
            last=delta(nodes[k],last_node,s,ep,[e for label,rows in segment for e in rows])
            starts=range(turn_start,k+1) if typ!="decision" else range(max(turn_start,k-3),k+1)
            for i in starts:emit(i,k+1,bi,last_node,endkey,typ,last)
        atom.append(last)
        if k in edge:turn_start=k+1
    db.executemany("insert into occurrence values (?,?,?,?,?)",occ)
    return len(occ)

def dominates(v,w):return all(a>=b for a,b in zip(v,w)) and v!=w
def compare_all(db):
    db.executescript("""
    create index r_state on route(state,horizon);
    create index o_route on occurrence(route);
    create index e_root on episode(root,h);
    create temp table peers as select e.root,e.h,r.state,r.horizon,r.id,r.dp,r.hp,r.block,r.energy,-r.spent as economy,r.damage,
      max(e.source='reference') as base,max(e.win) as win,max(case when e.source='reference' then e.win else -1 end) as bwin
      from occurrence o join episode e on e.id=o.ep join route r on r.id=o.route
      group by e.root,e.h,r.state,r.horizon,r.id;
    create index peer_group on peers(root,h,state,horizon);
    """)
    from itertools import groupby
    cols=("boss_progress","hp","block","energy","potion_economy","damage")
    data=db.execute("select * from peers order by root,h,state,horizon")
    buf=[]
    for (root,h,_,_),rows in groupby(data,lambda row:row[:4]):
        rows=list(rows)
        vectors=[tuple(r[5:11]) for r in rows]
        distinct=set(vectors);front=[v for v in distinct if not any(dominates(w,v) for w in distinct)]
        best=list(map(max,zip(*distinct)))
        baseline=[(r,v) for r,v in zip(rows,vectors) if r[11]]
        for r,v in zip(rows,vectors):
            local=int(any(dominates(v,w) for _,w in baseline))
            long=int(any(r[4]!=b[4] and r[12]>b[13] for b,_ in baseline))
            extremes=",".join(n for n,val,m in zip(cols,v,best) if val==m)
            buf.append((root,h,r[4],int(v in front),extremes,r[11],local,long))
        if len(buf)>4000:
            db.executemany("insert into comparison values (?,?,?,?,?,?,?,?)",buf);buf=[]
    db.executemany("insert into comparison values (?,?,?,?,?,?,?,?)",buf)
    db.execute("create index comp_route on comparison(route)")

def build():
    tick=time.monotonic()
    # A fresh destination preserves the current usable database throughout a rebuild.
    fd,name=tempfile.mkstemp(dir=DB.parent,prefix="witness-",suffix=".building.sqlite")
    os.close(fd);tmp=Path(name)
    db=sqlite3.connect(tmp);db.executescript(DDL);totals={}
    try:
        for group in GROUPS:
            data=read(WORK/("attempts-"+group+".json.gz"));n=0
            for i,row in enumerate(data["attempts"]):
                n+=extract(db,episode(row["id"]),group)
                if (i+1)%64==0:db.commit()
            db.commit();totals[group]=n
            print(group,n,time.monotonic()-tick,flush=True)
        compare_all(db);db.commit()
        assert db.execute("pragma integrity_check").fetchone()==("ok",)
    finally:db.close()
    tmp.replace(DB);write(WORK/"extract-cost.json.gz",dict(seconds=time.monotonic()-tick,occurrences=totals))

def by_state(db,state):
    return db.execute("select id,sig,horizon,length from route where state=? order by horizon,id",(state,)).fetchall()

@lru_cache(maxsize=1)
def course_index():
    return {r["id"]:r for r in read(WORK/"course-roots.json.gz")}

@lru_cache(maxsize=1)
def mechanism_index():
    return read(WORK/"landmarks.json.gz")

def decision_state(step):
    return {k:step[k] for k in ("key","board","full_menu","menu","physical","enemy_ids")}

def get_route(db,rid,eid=None,archive=None):
    cond=" and o.ep=?" if eid else ""
    row=db.execute("select o.ep,o.begin,o.end,o.boundary,r.sig,r.z,r.flags from occurrence o join route r on r.id=o.route where o.route=?"+cond+" order by o.ep limit 1",((rid,eid) if eid else (rid,))).fetchone()
    if not row:raise KeyError(rid)
    eid,i,j,bi,sig,z,mask=row
    record=archive.get(eid) if archive is not None else None
    ep=record["episode"] if record else episode(eid)
    actions=[]
    for s in ep["steps"][i:j]:
        slot=s["chosen_slot"];v=s["logits"][slot]
        actions.append(dict(s,board=expanded(s["board"],ep["cards"]),chosen_score=v,
                       rank=1+sum(x>v for x in s["logits"]),binding=s["physical"][slot]))
    end=ep["boundaries"][bi][1] if bi>=0 else ep["steps"][j]
    end=dict(end,board=expanded(end["board"],ep["cards"]))
    if bi<0:end=decision_state(end)
    meta={k:ep[k] for k in ("root","world","build","stage","enc","model","weights","source","policy","native","entry","interventions")}
    root=record["root"] if record else course_index()[ep["root"]]
    meta["replay_root"]={k:root.get(k) for k in ("seed","prefix","boss","enc","act","floor","room","assist","history","stock","origin","ancestor")}
    meta["artificial"]=ep["policy"]["pct"]>0 or root.get("origin")=="assisted-descendant"
    ledger=record["events"] if record else read(WORK/"events"/(eid+".json.gz"));end_events=ledger["steps"][i:j]
    if bi>=0:
        ordinal=sum(1 for k,c in ep["boundaries"][:bi] if k==j-1)
        end_events[-1]=end_events[-1][:ordinal+1]
    for s,events in zip(actions,end_events):s["post_action_damage_events"]=events
    previous_edge=max((k for k,c in ep["boundaries"] if k<i),default=-1)
    checked=db.execute("select arm,count(*),sum(exact),sum(effect),sum(win) from verification where root=? and template=? group by arm",(ep["root"],rid)).fetchall()
    free_choice=any(len(s["menu"])>1 for s in actions[1:])
    repeated=free_choice and any(row[2]>=2 for row in checked)
    stable=free_choice and any(row[2]>=6 for row in checked)
    labels=db.execute("select pareto,extrema,greedy,better_local,better_final from comparison where root=? and h=? and route=?",(ep["root"],ep["policy"]["pct"],rid)).fetchone()
    # A decision at j follows a pre-draw tap inside action j-1; never label a C with
    # mechanism information first seen after that draw.
    marks=record["landmarks"]["first_observed"] if record else mechanism_index()[eid]["first_observed"]
    upto=j-1 if bi>=0 else j
    local=json.loads(z)
    local["mechanism_already_seen"]=[name for pos,name in marks if pos<=i]
    local["mechanism_newly_observed"]=[name for pos,name in marks if i<pos<=upto]
    return dict(id=rid,signature=sig,episode=eid,start=decision_state(actions[0]),actions=actions,successor=end,effect=local,
                classes=flags(mask|(8 if labels and (labels[3] or (labels[4] and ep["status"]=="BattleVictory")) else 0)),selection=labels,
                source=meta,boundary_index=bi,complete_turn=bi>=0 and i==previous_edge+1,evidence=checked,
                evidence_grade="replicated" if repeated else "observed",stable_on_sampled_suffix=stable,
                begin=i,end=j,final=dict(win=ep["status"]=="BattleVictory",reward=ep["reward"],settled=ep["settled"]))

def alternatives(db,root,h,state,horizon):
    return db.execute("""select c.route,c.pareto,c.extrema,c.greedy,c.better_local,c.better_final
      from comparison c join route r on r.id=c.route where c.root=? and c.h=? and r.state=? and r.horizon=?""",
      (root,h,state,horizon)).fetchall()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["build","state","route"]);p.add_argument("key",nargs="?");a=p.parse_args()
    if a.action=="build":build()
    else:
        with sqlite3.connect(DB) as conn:print(js(by_state(conn,a.key) if a.action=="state" else get_route(conn,int(a.key))))
