"""Reduce one immutable prefix tree to per-first-action, per-depth evidence."""
from collections import Counter, defaultdict

DEPTHS = (1, 2, 3, 4, 5)
BUDGETS = (32, 128, 512)

def names(root):
    live = [j for j, hp in enumerate(root[3]) if hp > 0]
    return ["total", "block", "threat", "loss", "safe_damage"] + [
        f"{kind}/{j}" for j in live for kind in ("damage", "kill")]

def endpoint(base, end, pre_end, settled, ordinary, targets):
    hp, block, threat, enemies, _, hits = base
    player = pre_end
    damage = None if enemies is None or player[3] is None else [
        a-b for a,b in zip(enemies,player[3])]
    total = sum(damage) if damage is not None else None
    loss = max(0, hp-end[0]) if settled else None
    result = dict(total=total, block=player[1]-block,
                  threat=None if None in (threat,player[2]) else threat-player[2],
                  loss=loss,safe_damage=total if settled and hits==end[5] and loss==0 else None)
    for j in targets:
        result[f"damage/{j}"] = None if damage is None else damage[j]
        result[f"kill/{j}"] = (int(player[3][j]==0) if damage is not None and ordinary[j]
                                and enemies[j]>0 else None)
    return result

def reduce_tree(r,budget):
    cut, ns = next(((n,t) for b,n,t in r["ticks"] if b==budget),(len(r["edges"]),r["ns"]))
    edges = r["edges"][:cut]
    root = r["root"]
    objectives = names(root)
    targets = [i for i,hp in enumerate(root[3]) if hp>0]
    by_first = defaultdict(list)
    for eid,e in enumerate(edges):
        by_first[e[0][0]].append((eid,e))
    rows = []
    for i in range(len(r["menu"])):
        branch = by_first[i]
        first = next((e for _,e in branch if len(e[0])==1),None)
        active = bool(first and first[6] and first[1]=="ok")
        choice = active and first[4]>=2
        facts = {():root}
        clean = {():True}
        entries = []
        for eid,(path,status,end,n,_,cost,meaningful,is_end) in sorted(branch,key=lambda v:len(v[1][0])):
            p = tuple(path)
            if end is None:
                entries.append((eid,p,status,n,None,False))
                continue
            facts[p] = end
            clean[p] = clean[p[:-1]] and meaningful
            player = facts[p[:-1]] if is_end else end
            settled = is_end or end[4] is not None
            vals = [endpoint(base,end,player,settled,r["ordinary"],targets)
                    for base in (root,first[2])]
            if len(p)==1 and is_end:
                # No additional native decision is available after this first settlement.
                vals[1] = {k:None for k in objectives}
            entries.append((eid,p,status,n,vals,clean[p]))
        levels = {}
        for d in DEPTHS:
            current=[v for v in entries if len(v[1])<=d]
            # Count expected versus visited menu slots per depth within this first-action subtree.
            full = (len(current)==1+sum(v[3] for v in current if len(v[1])<d)
                    and not any(v[2] in ("open","chance") for v in current))
            values = []
            for origin in (0,1):
                summary = {}
                for k in objectives:
                    iskill=k.startswith("kill/")
                    options=[(v[4][origin][k],v[0]) for v in current if v[4] and v[4][origin][k] is not None]
                    if not options:
                        continue
                    val, eid=(min(options) if k=="loss" else max(options,key=lambda x:x[0]))
                    complete=full
                    if k not in ("loss","safe_damage"):
                        complete &= all(v[4][origin][k] is not None for v in current if v[4])
                    if k=="safe_damage":
                        # An untrackable enemy roster at a qualifying settlement invalidates maximality.
                        complete &= all(v[4][origin]["total"] is not None for v in current if v[4])
                    if iskill:
                        ev="positive" if val else "finite_negative" if complete else "unknown"
                    else:
                        ev="exact" if complete else "upper" if k=="loss" else "lower"
                    if ev!="unknown":summary[k]=[ev,val,eid]
                values.append(summary)
            # Strict coverage requires a quantitative improvement on every shorter observed
            # all-action prefix for this objective, plus an all-active witness of exactly d.
            short=[v for v in current if len(v[1])<d and v[4]]
            combo=False
            if d>1 and choice and short:
                for v in current:
                    if not v[5] or len(v[1])!=d:continue
                    for k,val in v[4][0].items():
                        if k in ("loss","safe_damage") or val is None:continue
                        prior=[u[4][0][k] for u in short if u[4][0][k] is not None]
                        if prior and val>max(prior):combo=True;break
                    if combo:break
            levels[d]=dict(full=full,values=values,combo=combo,
                           reach=bool(choice and any(v[5] and len(v[1])==d for v in current)))
        rows.append(dict(first=i,cost=sum(e[5] for _,e in branch),choice=bool(choice),
                         unresolved_first=first is None or first[1] in ("open","chance"),levels=levels))
    return rows,ns,edges
