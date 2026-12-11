"""Temporal reward accounting over native outside states and combat settlements."""
from bisect import bisect_right
from collections import defaultdict
from math import fsum, isclose


def inventory(state):
    return sum(c["level"] > 0 for c in state["deck"]), len(state["relics"])


def totals(floors, bosses, upgraded, relics, damage):
    progress = floors + bosses
    return [progress, progress + .02 * min(upgraded,5) + .02 * min(relics,6) - .10 * min(damage,1.5)]


def ledger(world, decisions, replay=None, audit=None):
    assert world["status"] in ("Death","Boss2Clear")
    if replay:
        states = [(r["step"], r["pre"], r["post"]) for r in replay["outside"]]
        final = replay["end"]
        entries = {r["step"]:r["entry"] for r in replay["natural"]}
    else:
        states = [(r["step"],r["ov_pre"],r["ov_post"]) for r in world["rows"]]
        final = world["ov_end"]
        entries = {r["step"]:r["entry"] for r in world["ov_fights"]}
    height = [next(pos[1] for pos,room,_ in m if room=="Boss") for m in world["maps"]]
    u0,n0 = inventory(states[0][1])
    timeline = {}
    for step,pre,post in states:
        timeline[step] = pre
        timeline[step+1] = post
    timeline[world["steps"]] = final
    # Each mark is first observed at a native boundary, before taking that step's action.
    wins, ordinary, boss = defaultdict(list), {}, {}
    for j,f in enumerate(world["settled"]):
        entry = entries[f["entry_step"]]
        if audit:
            start,_,enc,room,b,hin = audit["entries"][j]
            last,hout = audit["settlements"][j]
            assert start==f["entry_step"] and enc==f["enc"] and f["entry"]==hin
            won = hout>0
        else:
            last,hin,hout,won,room,b = f["actions"][-1][0],f["entry"],f["hp"],f["win"],f["room"],f["boss"]
        t = last+1
        act, pos = entry["act"], entry["pos"]
        if room in ("Normal","Weak","Ordinary"):
            assert f["before"][0]==entry["max"], "native battle maximum HP differs from replayed permanent maximum"
            ordinary[t] = max(0, hin-(hout if won else 0))/(entry["max"] if audit else f["before"][0])
        if won and pos is not None and (b or timeline.get(t,{}).get("phase") in ("Rewards","MapChoice")):
            wins[t].append((act,pos[1]))
        if b and won:
            boss[t]=b
    steps = sorted(set(timeline)|set(wins)|set(ordinary)|set(boss))
    complete=set()
    bosses=set()
    damage=0.
    upper={"U":None,"N":None,"D":None}
    u=n=0
    before=[0.,0.]
    moments = [r["step"] for r in decisions]
    assert moments==sorted(set(moments))
    returns = [[0.,0.] for _ in moments]
    prefix=[0.,0.]
    changes=[]
    for t in steps:
        state=timeline.get(t)
        if state is not None:
            ut,nt=inventory(state)
            u,n=max(0,ut-u0),max(0,nt-n0)
            if state["phase"]=="MapChoice" and state["pos"]:
                complete.add((state["act"],state["pos"][1]))
        complete.update(wins.get(t,()))
        if t in boss:
            bosses.add(boss[t])
        damage += max(0,ordinary.get(t,0)-.15)
        floors=fsum(1/height[a-1] for a,l in complete if l>0)
        for a in bosses:
            assert {l for k,l in complete if k==a and l>0}==set(range(1,height[a-1]+1))
        assert all(0<=l<=height[a-1] for a,l in complete)
        current=totals(floors,len(bosses),u,n,damage)
        for key,value,bound in (("U",u,5),("N",n,6),("D",damage,1.5)):
            if upper[key] is None and value>=bound:
                upper[key]=dict(step=t,floor=timeline[max(k for k in timeline if k<=t)]["floor"])
        diff=[cur-old for cur,old in zip(current,before)]
        if any(diff):
            owner=bisect_right(moments,t-1)-1
            destination=returns[owner] if owner>=0 else prefix
            for arm in range(2):
                destination[arm]+=diff[arm]
            changes.append([t,*diff])
        before=current
    # Independent terminal floor formula uses the terminal act-local coordinate.
    act=final["act"]
    local=(final["pos"] or [0,0])[1]
    # A genuine death before clearing its final room earns no floor for entry.
    final_floor=2. if world["status"]=="Boss2Clear" else (act-1)+max(0,local-1)/height[act-1]
    assert isclose(floors,final_floor,abs_tol=1e-9),(floors,final_floor,complete,final["phase"])
    assert len(bosses)==sum(world["act2_milestones"][k] is not None for k in ("boss1","boss2"))
    for arm in range(2):
        assert isclose(prefix[arm]+fsum(pair[arm] for pair in returns),before[arm],abs_tol=1e-9)
    future=[0.,0.]
    transitions=[]
    for row,delta in reversed(list(zip(decisions,returns))):
        future=[a+b for a,b in zip(delta,future)]
        transitions.append(dict(step=row["step"],reward=delta,G=future.copy()))
    return dict(F=floors,B=len(bosses),U=u,N=n,D=damage,R=before,first_cap=upper,changes=changes,
                prefix=prefix,transitions=transitions[::-1])
