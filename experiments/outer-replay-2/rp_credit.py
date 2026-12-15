"""Post-hoc selection study. Parents here never cross into the fresh A/C/H study."""
from rp_chains import *
from rp_tables import tail
from collections import defaultdict

AREA=JOB/"credit"
SCREEN="candidates"
CONFIRM="credit"
WEIGHT=.35
LIMIT=6


def pool():
    jobs=read(ONE/"results/witnesses/branches.json.gz")
    samples=defaultdict(list)
    for name,job in sorted(jobs.items()):
        rows=[t for t in job["rows"] if len(t.get("marks",[]))==2 and t["status"] in ("Death","Victory")]
        if not rows:
            continue
        seed=old_record(rows[0]["ref"])["seed"]
        for t in rows:
            m=t["marks"][-1]
            hp=m["hp"]+40*tail(dict(native_counters=m["charge"]))+12*len(m["belt"])
            samples[seed].append(dict(ref=t["ref"],origin=name,trace=t["trace"],trial=t["trial"],
                seed=seed,resources=hp,z=m["z"],hp=m["hp"],victory=t["status"]=="Victory"))
    winners={d["seed"] for d in freeze_roots().values()}
    others=sorted(set(samples)-winners,key=lambda seed:(-max(t["z"] for t in samples[seed]),seed))
    for seed in sorted(winners)+others[:2]:
        choices=samples[seed]
        seen=set()
        def unique():
            for rank,fn in enumerate([lambda t:t["z"],lambda t:t["resources"],lambda t:t["z"],
                             lambda t:t["resources"]+90*t["z"],lambda t:t["resources"],lambda t:t["z"]]):
                for t in sorted(choices,key=fn,reverse=True):
                    w=old_record(t["ref"])
                    assert w["verified"] and w["seed"]==seed and w["status"] in ("Death","Victory")
                    q=point(w["world"])
                    s=q["ov_pre"]
                    k=sig([sorted((c["kind"],c["level"]) for c in s["deck"]),
                           s["relics"],s["potions"],s["max"]])
                    if k in seen:
                        continue
                    seen.add(k)
                    yield dict(**t,key=f"{seed}-{rank}",rank=rank,id=STOCK,cut=q["step"],state=sig(s),group=k)
                    break
        group_rows=list(unique())
        assert len(group_rows)==LIMIT and group_rows[0]["victory"]==(seed in winners)
        yield from group_rows


def start_plan():
    settings=list(pool())
    rule=dict(created=now().isoformat(),settings=settings,source=sha(HERE/"rp_credit.py"),
         origin="RP1 appendices; all four solved ancestors plus two unsolved with largest last z. Different builds.",
         control="largest original last z (the one win, if available)",
         condition="8 independent full chains, 8 isolated final shuffles, each with common random numbers within seed",
         basic="average of win_chain + .10*I(first won)*z_last",
         bonus="basic + .35*average(win_shuffle + .10*z_shuffle)",
         priority="maximum score; then original z, then lower rank",
         validation="all distinct selections incl control: fresh full chain 16+48, separate final shuffle 24",
         criterion="chain >=1/16 AND >=5/48 as before; separately >=8/24 shuffle wins is a descriptive flag only")
    print(put(AREA/"design.json",rule),flush=True)
    print(locked(SCREEN,settings,[("credit-find",8)]),flush=True)


def choose():
    plan=read(AREA/"design.json")
    assert plan["source"]==sha(HERE/"rp_credit.py")
    cover=JOB/"chain"/SCREEN
    shuffle=AREA/"discover"
    proof=[pin(p/"complete.json") for p in (cover,shuffle)]
    table=defaultdict(list)
    for t in plan["settings"]:
        k=t["key"]
        chains=[read(cover/"credit-find"/k/f"{j}.json") for j in range(8)]
        reruns=[read(shuffle/k/f"{j}.json") for j in range(8)]
        assert all(c["origin"]==t["ref"] for c in chains+reruns)
        wc=sum(c["win"] for c in chains)
        ws=sum(c["win"] for c in reruns)
        zc=sum(c["bouts"][1]["mark"]["z"] for c in chains if len(c["bouts"])==2)
        zs=sum(c["mark"]["z"] for c in reruns)
        base=(wc+.10*zc)/8
        score=base+WEIGHT*(ws+.10*zs)/8
        table[t["seed"]].append(dict(**t,first=sum(len(c["bouts"])==2 for c in chains),
            chain=wc,shuffle=ws,z_conditional=zc/8,z_shuffle=zs/8,basic=base,bonus=score))
    settings=[]
    winners=[]
    for seed,rows in sorted(table.items()):
        arms={kind:max(rows,key=lambda x:(x[kind],x["z"],-x["rank"]))["key"] for kind in ("z","basic","bonus")}
        winners.append(dict(seed=seed,**arms))
        settings.extend(t for t in rows if t["key"] in arms.values())
        print(seed,arms,max(t["chain"] for t in rows),max(t["shuffle"] for t in rows),flush=True)
    print(put(AREA/"selected.json",dict(time=now().isoformat(),winners=winners,settings=settings,
            source=pin(AREA/"design.json"),table=sum(table.values(),[]),proof=proof)),flush=True)
    print(locked(CONFIRM,settings,[("credit-screen",16),("credit-verify",48)]),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    tag=sys.argv[1]
    if not (JOB/"chain"/tag/"plan.json").exists():
        if tag==SCREEN:
            start_plan()
        elif tag==CONFIRM:
            choose()
        else:
            raise ValueError(tag)
    if len(sys.argv)>2:
        run(tag,int(sys.argv[2]))
