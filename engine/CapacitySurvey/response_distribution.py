"""Summarize preassigned demands across independent samples of the restricted public prior."""
from collections import Counter,defaultdict
import math,shutil
from survey import *
from candidates import fingerprint, task, extract, Pool
from posterior_build import POST_EXE

def interval(k,n):
    z=1.95996398454;p=k/n;c=1+z*z/n
    m=(p+z*z/(2*n))/c
    e=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/c
    return [max(0.,m-e),min(1.,m+e)]

def main():
    os.environ["REP9D1_PLAIN_OPENING"]="1"
    rows=[];roots=[];total=Counter();first_observed=Counter();first_expected=Counter()
    with workers(exe=POST_EXE,scratch=OUT) as workers_:
        for d in workers_.dirs:shutil.copyfile(assets.verify(HEAD),d/"demand.json")
        for path in sorted((OUT/"plain").glob("*.json.gz")):
            g=gz(path);s=g["spec"];attempts=g["attempts"];p=g["pool"]
            start=p["boards"][attempts[0]["start"]]
            assert not start["top"] and not start["bottom"] and not start["hand"]
            pool=Counter({fingerprint(card):n for card,n in start["bag"]})
            order=set();firsts=Counter()
            games=defaultdict(list)
            for r in attempts:games[r["game"]].append(r)
            assert len(games)==64 and len({r["start"] for r in attempts})==1
            assert len({r["game_seed"] for r in attempts})==64
            for rr in games.values():
                assert len(rr)==9 and len({r["automatic"]["to_board"] for r in rr})==1
                assert len({r["game_seed"] for r in rr})==1
                r=rr[0];nextb=p["boards"][r["automatic"]["to_board"]];hand=nextb["hand"]
                keys=[fingerprint(c) for c in hand]
                assert len(keys)==r["start_flags"][0] and not (Counter(keys)-pool)
                assert all(x["callback_lock"]["goal"]==x["goal"] for x in rr)
                order.add(tuple(keys));firsts[hand[0]["kind"]]+=1
            for card,n in start["bag"]:
                first_expected[card["kind"]]+=64*n/sum(pool.values())
            first_observed.update(firsts)
            # Equivalence on repeated game seeds is tested with separate worker jobs and fresh policy state.
            refs=[r for r in attempts if r["game"] in (0,63) and r["rep"] in (0,4,8)]
            jobs=[dict(task(s,"C",r["rep"]),game_sample=r["game_seed"]) for r in refs]
            for r,j,row in zip(refs,jobs,run(workers_,jobs),strict=True):
                new=extract(row,s,j,"C",r["rep"],Pool())
                assert all(fingerprint(new[k])==fingerprint(r[k]) for k in new)
            roots.append(dict(world=s["world"],draw_orders=len(order),games=len(games),first_cards=firsts,
                              wall_seconds=g["wall_seconds"],reproduced=len(refs)))
            for rep,goal in enumerate(GRID):
                rr=[r for r in attempts if r["rep"]==rep];n=len(rr);k=sum(r["strict"] for r in rr)
                cells=Counter((r["effects"]["damage"],r["effects"]["player_hit_loss"],r["boundary"]) for r in rr)
                rows.append(dict(world=s["world"],rep=rep,goal=goal,n=n,strict=k,estimate=k/n,wilson95=interval(k,n),
                                 mean_damage=sum(a*v for (a,l,b),v in cells.items())/n,
                                 mean_loss=sum(l*v for (a,l,b),v in cells.items())/n,
                                 distribution=[dict(damage=a,loss=l,boundary=b,n=v) for (a,l,b),v in sorted(cells.items())]))
                total[rep]+=k
    assert len(roots)==16 and len(rows)==144
    save(RESULT/"conditional-response.json",dict(domain="A0 without Neow; certified Seapunk opening; deterministic native EndTurn to C",
        roots=roots,goal_totals=[dict(goal=g,n=64*len(roots),strict=total[i]) for i,g in enumerate(GRID)],
        first_card_marginal=dict(expected_counts=first_expected,observed_counts=first_observed),
        probability_cells=rows,nondegenerate_strict=sum(0<r["strict"]<r["n"] for r in rows),
        nondegenerate_effects=sum(len(r["distribution"])>1 for r in rows)))
if __name__=="__main__":main()
