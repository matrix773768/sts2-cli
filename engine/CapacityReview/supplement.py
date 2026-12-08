"""Bind human-named legal actions and extra phase-window roots before condition labels."""
from collections import Counter
import re

from review_paths import OUT,RAW,read,receipt,save,seal,verify_asset
from classic import ARCHIVED,JB,OLD,ROUTE,conditions,configure,entries,models,root_job
from conditional import OldCRuntimes,setup
from native_eval import frozen_assets
from pipeline import digest

CASE_ROUTES={
    ("01",OLD,9):[("human Bash plus Twin Strike",("Bash","TwinStrike"))],
    ("02",JB,10):[],
    ("04",OLD,4):[],
    ("04",JB,4):[],
    ("03",OLD,4):[("human Feeding Frenzy, Bash, Bully, Defend",
                    ("FeedingFrenzyCard","Bash","Bully","DefendIronclad"))],
}


def by_turn(c,side,turn):
    a=c["full"][ARCHIVED[side]]
    at,row=next((i,q) for i,q in enumerate(a["run"]["rows"]) if q["board"]["round"]==turn)
    r=root_job(c,dict(scene=f"{side}-R{turn}",prefix=a["verified"]["actions"][:at]))
    return r,row,a["run"]


def native_pick(state,card):
    hand=state["board"]["hand"]
    menu=state["full_menu"]
    if card=="EndTurn":
        return menu.index(card)
    for k,binding in enumerate(menu):
        m=re.match(r"PlayCard \{ hand_idx: (\d+),",binding)
        if m and hand[int(m[1])]["kind"]==card:
            return k
    raise ValueError(f"Unavailable card {card}; menu {menu}")


def manual(runtime,root,initial,card_ids,label):
    state=initial
    path=[]
    bindings=[]
    for card in (*card_ids,"EndTurn"):
        k=native_pick(state,card)
        path.append(k)
        bindings.append(state["full_menu"][k])
        if card=="EndTurn":
            break
        q=dict(root["job"],prefix=root["job"]["prefix"]+path,open=True,search=False,
               witness=True,one_step=True,detail=False)
        state=runtime.verify_original(q)["rows"][0]
    physical=runtime.verify_original(dict(root["job"],open=True,search=False,force=path,witness=True,detail=False))
    f,=physical["settled"]
    assert [x[1] for x in f["actions"]][:len(path)]==path
    reached=[c for step,c in f["cs"] if step<len(path)]
    assert len(reached)==1 and f["cs"][0][0]==len(path)-1
    return dict(id="human",family="D96",path=path,endpoint=reached[0],
                bindings=bindings,reasons=[label],original_native_hash=physical["hash"])


def terminal_transition(board):
    return any(e["hp"]>0 and (e["max_hp"]==999999999 or e["intent"]=="DeathBlow")
               for e in board.get("enemies",[]))


def new_options(m,which,public,nets,run,at):
    from classic import scorer
    opts=m["options"]
    ids={}
    picks={}
    deck=public["deck"]
    for a in (OLD,JB,ROUTE,"W160-DEPTH@65536","A256@65536","B256@65536","L40@65536","L256@65536"):
        if not opts:
            break
        lane,score=scorer(*nets[a])
        try:
            if lane:
                lane.clock=Counter()
            i,v=score(dict(c_menu=opts,deck=deck))
            picks[a]=dict(index=i,scores=v)
        finally:
            if lane:
                lane.close()
    def keep(i,label):
        if i is None:
            return
        o=opts[i]
        ident=digest(o["end"])
        if ident not in ids:
            ids[ident]=dict(id=str(i),family="D96",path=o["actions"],endpoint=o["end"],reasons=[],aliases=[])
        ids[ident]["reasons"].append(label)
        if i not in ids[ident]["aliases"]:
            ids[ident]["aliases"].append(i)
    for a,x in picks.items():
        keep(x["index"],a)
    historical=next((s for s in run["search_log"] if s["step"]==at and "chosen" in s),None)
    if historical:
        target=historical["options"][historical["chosen"]]
        keep(next((i for i,o in enumerate(opts) if o==target),None),"historical deployed")
    if which=="02":
        for category in (True,False):
            found=[i for i,x in enumerate(opts) if not x["end"].get("terminal")
                   and terminal_transition(x["end"])==category]
            if found:
                keep(max(found,key=lambda i:opts[i]["end"]["hp"]),
                     "enter DeathBlow" if category else "defer DeathBlow")
    return list(ids.values()),picks


def get_extras(cases,nets):
    rt=OldCRuntimes(frozen_assets())
    chosen=[]
    faults=[]
    try:
        for (cid,side,turn),interventions in CASE_ROUTES.items():
            case=next(c for c in cases if c["case"]["case"]==cid)
            root,row,run=by_turn(case,side,turn)
            public,menu,_=setup(rt,root)
            assert public["board"]==row["board"]
            offset=len(root["job"]["prefix"])-len(case["entry"]["job"]["prefix"])
            options,picks=new_options(menu,cid,public,nets,run,offset)
            for label,names in interventions:
                try:
                    spec=manual(rt,root,row,names,label)
                    eq=next((o for o in options if o["endpoint"]==spec["endpoint"]),None)
                    spec["archived_equivalence"]=eq["id"] if eq else None
                    options.append(spec)
                except (ValueError,AssertionError,IndexError) as error:
                    faults.append(dict(id=root["id"],route=label,names=names,error=repr(error)))
            if options:
                chosen.append(dict(root=root,public=public,options=options,case=cid,scene=f"{side}-R{turn}",
                                   deployable="chosen" in menu and menu["has_reference"],menu=menu,picks=picks))
        case=next(c for c in cases if c["case"]["case"]=="05")
        s=next(t for t in case["scenes"] if t["scene"]=="S03")
        r=root_job(case,s)
        r["id"]+="-reveal"
        public,menu,_=setup(rt,r)
        options=[]
        for tr in s["traces"]:
            if not tr["blocked"] or len(tr["path"])!=1:
                continue
            m=re.match(r"PlayCard \{ hand_idx: (\d+),",tr["steps"][0]["action"])
            assert m
            card=s["board"]["hand"][int(m[1])]["kind"]
            if card in ("StrikeIronclad","Hemokinesis"):
                options.append(dict(id=card,family="R",path=tr["path"],endpoint=None,
                                    bindings=[tr["steps"][0]["action"]],reasons=["random reveal"]))
        assert {x["id"] for x in options}=={"StrikeIronclad","Hemokinesis"}
        chosen.append(dict(root=r,public=public,options=options,case="05",scene="random action",
                           deployable=False,menu=menu,picks={}))
    finally:
        rt.close()
    p=RAW/"supplement-plan.json.gz"
    save(p,chosen)
    seal(OUT/"supplement-plan.json",dict(raw=receipt(p),root_ids=[x["root"]["id"] for x in chosen],
         failed_human_routes=faults,scope="physical historical root, labels unseen; conditional reveal separated"))
    return chosen


if __name__=="__main__":
    configure()
    nets,_=models()
    p=OUT/"supplement-plan.json"
    tasks=read(verify_asset(read(p)["raw"])) if p.exists() else get_extras(entries(),nets)
    dose=read(OUT/"conditional-allocation.json")["dose_per_batch"]
    conditions(tasks,dose,"supplement-old-C")
    conditions(tasks,dose,"supplement-B40",nets[ROUTE][0])
