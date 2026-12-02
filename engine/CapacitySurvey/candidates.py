"""Native paired candidate execution with self-contained, split-indexed root shards."""
from collections import Counter,defaultdict
import gzip,json,shutil,time,hashlib
from survey import *
from archive import projection
from effects import delta,effect,kind
from demand_config import remaining

def fingerprint(value):
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    return hashlib.sha256(raw).hexdigest()

class Pool:
    def __init__(self):
        self.boards={};self.context={};self.menus={}
    def put(self,bank,value):
        key=fingerprint(value)
        getattr(self,bank).setdefault(key,value)
        return key

def seed_for(s,rep):
    return int(stable("9d1-policy",s["source"],s["world"],rep)[:15],16)
def task(s,arm,rep):
    goal=GRID[rep] if arm=="C" else None
    return dict(s["job"],rng=seed_for(s,rep),sample=False,eval=True,goal=goal,use_head=arm=="C",
                survey_sample=arm=="B",temperature=1.5,witness=True,effect_events=True,survey=True,resident=True)

def extract(row,s,j,arm,rep,pool):
    begin=len(j["script"]);start_c=s["kind"]=="C";cards=row["cards"];detail=row["detail"];menus=row["menus"]
    assert row["script_hits"]==begin
    cuts=defaultdict(list)
    for i,c in row["boundaries"]:cuts[i].append(c)
    goal=j["goal"]
    if start_c:
        assert row["callback_lock"]==dict(step=begin-1,cut=j["restore_c"]["ordinal"],goal=goal)
        begin_cut=j["restore_c"]["ordinal"]
        src=cuts[begin-1][begin_cut]
        assert dict(src,board=expanded(src["board"],cards))==j["restore_c"]["state"]
        board=src["board"];ids=src["ids"];start_flag=[src["draw"],src["side_fired"]]
    else:
        assert row["callback_lock"] is None and begin==0
        board=detail[begin]["board"];ids=detail[begin]["enemy_ids"];start_flag=None
        assert stable(dict(board=expanded(board,cards),menu=menus[detail[begin]["full_menu"]]))==s["anchor"]
    ep=dict(cards=cards,enc=s["root"]["enc"],ordinary_labels=s["root"]["room"]!="Boss",
            first=next((e["max_hp"] for e in detail[0]["board"]["enemies"] if kind(e)=="TestSubject"),0))
    def proj(b,uid):return projection(b,uid,ep["enc"],ep["first"],cards)
    initial=proj(board,ids);p=initial
    start_board=pool.put("boards",expanded(board,cards))
    run_context=pool.put("context",detail[max(0,begin-1)]["run_public"])
    a=l=recovery=heal=0;changes=[];path=[];events=[];automatic=None;stop=None
    for i in range(begin-int(start_c),len(detail)):
        st=detail[i];auto=i<begin;skip=begin_cut+1 if auto else 0
        segments=st["events"][skip:]
        assert segments
        label,hits,log=segments[0]
        if label!=-2:
            stop=cuts[i][skip];assert stop["draw"]==label
            end=stop["board"];end_ids=stop["ids"]
        else:
            assert i+1<len(detail)
            end=detail[i+1]["board"];end_ids=detail[i+1]["enemy_ids"]
        q=proj(end,end_ids);action="AutomaticTurnSetup" if auto else st["action"]
        d=delta(p,q,dict(action=action,enemy_ids=list(p["enemy"])),ep,[h for h in hits if h[1]!="rep9d_hp"])
        hp=p["board"]["hp"];gross=up=0
        for _,who,old,new,_,origin,_,_ in hits:
            if who!="rep9d_hp":continue
            assert old==hp,(s["world"],i,hp,old)
            gross+=max(0,old-new);up+=max(0,new-old)
            if origin=="heal":heal+=max(0,new-old)
            hp=new
        assert hp==end["hp"];d["player_loss"]=gross
        bkey=pool.put("boards",expanded(p["board"],cards));ekey=pool.put("boards",expanded(end,cards))
        ev=dict(log=log,hits=hits,from_board=bkey,to_board=ekey,damage=sum(d["actual"].values()),loss=gross,recovery=up)
        events.append(ev)
        if auto:automatic=ev
        else:
            rem=remaining(goal,a,l) if goal is not None else None
            assert st.get("remaining")== (list(rem) if rem is not None else None)
            legal=dict(full=menus[st["full_menu"]],candidate=menus[st["menu"]],binding=st["physical"])
            slot=st["chosen_slot"]
            assert legal["full"][st["native"]]==legal["candidate"][slot]==action and st["physical"][slot][2]==st["native"]
            path.append(dict(key=st["key"],board=bkey,context=pool.put("context",st["run_public"]),
                legal=pool.put("menus",legal),slot=slot,native=st["native"],action=action,card=d["card"],remaining=rem,
                logits=st["logits"],prep=bool(d["prep"] and stop is None),event=len(events)-1))
        a+=ev["damage"];l+=gross;recovery+=up;changes.append(d);p=q
        if stop is not None:break
    assert stop is not None and row["measured"]==[a,l]
    horizon="C" if stop["draw"]>=0 else "win" if row["status"]=="BattleVictory" else "death"
    if horizon=="death":assert row["status"]=="Death"
    z=effect(initial,p,changes,"C" if horizon=="C" else "terminal",int(horizon=="win"))
    assert (a,l)==(z["damage"],z["player_hit_loss"]) and p["board"]["hp"]-initial["board"]["hp"]==recovery-l
    live=p["board"]["hp"]>0 and horizon!="death"
    def meets(g):return live and a>=g[0] and l<=g[1]
    end_board=pool.put("boards",expanded(p["board"],cards))
    # Context at combat entry is common; changing in-combat resources belong to the public board.
    successor=fingerprint([s["root"]["enc"],s["build"],end_board,stop["draw"],stop["side_fired"]]) if horizon=="C" else None
    return dict(arm=arm,rep=rep,actor_rng=j["rng"] if arm=="B" else None,goal=goal,strict=meets(goal) if goal else None,
        grid_met=[meets(g) for g in GRID],start=start_board,start_context=run_context,start_flags=start_flag,
        first_legal=path[0]["legal"] if path and not start_c else None,callback_lock=row["callback_lock"],automatic=automatic,
        path=path,events=events,physical_route=fingerprint([[r["key"],r["native"]] for r in path]),boundary=horizon,
        successor=successor,end=end_board,end_flags=[stop["draw"],stop["side_fired"]],alive=live,early_win=horizon=="win",
        effects=dict(z,player_healing=heal,hp_recovery=recovery),setup=any(r["prep"] for r in path),
        setup_payoff=any(r["prep"] and any(e["damage"]>0 or pool.boards[e["to_board"]]["block"]>pool.boards[e["from_board"]]["block"] for e in events[r["event"]+1:]) for r in path))

def block_run(specs,w,off):
    pools=[Pool() for s in specs];records=[[] for s in specs];timing={}
    for arm in (("A","B","C") if off%2==0 else ("A","C","B")):
        tasks=[(i,rep,task(s,arm,rep)) for i,s in enumerate(specs) for rep in range(1 if arm=="A" else 9)]
        t=time.monotonic();rows=run(w,[j for _,_,j in tasks]);native=time.monotonic()-t
        t=time.monotonic()
        for (i,rep,j),row in zip(tasks,rows,strict=True):records[i].append(extract(row,specs[i],j,arm,rep,pools[i]))
        timing[arm]=dict(native_seconds=native,decode_seconds=time.monotonic()-t,trials=len(rows))
    groups=[]
    for s,r,p in zip(specs,records,pools):
        assert len({v["start"] for v in r})==len({v["start_context"] for v in r})==1
        groups.append(dict(spec=s,pool=vars(p),attempts=r))
    return dict(groups=groups,timing=timing)
def main(source,limit=None):
    specs=gz(OUT/(source+".json.gz"))
    if limit:specs=specs[:limit]
    specs.sort(key=lambda s:(s["part"],s["kind"],s["world"]))
    start=time.monotonic()
    with workers(exe=EXE,scratch=OUT) as w:
        for d in w.dirs:shutil.copyfile(assets.verify(HEAD),d/"demand.json")
        for p in ("learning","validation"):
            part=[s for s in specs if s["part"]==p]
            directory=OUT/("pilot" if limit else "shards")/p
            directory.mkdir(parents=True,exist_ok=True)
            for off in range(0,len(part),8):
                path=directory/(source+"-%04d.json.gz"%(off//8))
                if path.exists():continue
                block=block_run(part[off:off+8],w,off//8)
                zipout(path,block)
                if off%64==0:print(source,p,off,len(part),round(time.monotonic()-start,1),flush=True)
if __name__=="__main__":main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else None)
