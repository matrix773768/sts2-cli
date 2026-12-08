"""World-clustered analysis for fixed battles and same-physical-world forks."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import sqrt
from statistics import fmean, variance

import numpy as np

from paths20 import OUT, open_pin, read, save, sha
from sources20 import KINDS, order

FULL="B2-NBC"
PASS="Boss1Clear"
BATTLES=("ordinary","elite","boss")
METRICS=("hp","win","pots","seconds")


def average(values):
    rows=list(values)
    return fmean(rows) if rows else None


def interval(rows, salt):
    groups=defaultdict(list)
    for world,value in rows:
        groups[world].append(float(value))
    x=np.asarray([fmean(groups[w]) for w in sorted(groups)])
    if not len(x):
        return dict(worlds=0,mean=None,ci=None)
    rng=np.random.default_rng(int.from_bytes(order(salt)[:8],"little"))
    sampled=np.concatenate([x[rng.integers(len(x),size=(1000,len(x)))].mean(1) for _ in range(10)])
    return dict(worlds=len(x),mean=float(x.mean()),ci=np.quantile(sampled,[.025,.975]).tolist())


def interaction(groups,salt):
    if set(groups)!={"natural","legal"}:
        return None
    bootstrap=[]
    points=[]
    rng=np.random.default_rng(int.from_bytes(order("interaction",salt)[:8],"little"))
    for label in ("natural","legal"):
        by=defaultdict(list)
        for world,value in groups[label]:
            by[world].append(value)
        observed=np.asarray([fmean(by[w]) for w in sorted(by)])
        points.append(float(observed.mean()))
        bootstrap.append(observed[rng.integers(len(observed),size=(10000,len(observed)))].mean(1))
    return dict(mean=points[1]-points[0],ci=np.quantile(bootstrap[1]-bootstrap[0],[.025,.975]).tolist())

def measures(rows):
    verified=[r for r in rows if r["verified"]]
    win=[r for r in verified if r["win"]]
    return dict(n=len(rows),verified=len(verified),wins=len(win),death=len(verified)-len(win),
        unresolved=len(rows)-len(verified),death_rate=average(not r["win"] for r in verified),
        hp_y=average(r["hp"] for r in verified),initial_hp=average(r["start"] for r in verified),
        win_loss=average(r["start_max"]-r["hp"] for r in win),
        start_loss=average(r["start"]-r["hp"] for r in win),
        pots=sum(r["pots"] for r in verified),proof_seconds=sum(r.get("proof_s",0) for r in rows),
        deployment_seconds=sum(r.get("seconds",0) for r in rows))


def paired(a,b,keys,metrics):
    baseline={tuple(r[k] for k in keys):r for r in a if r["verified"]}
    challenger={tuple(r[k] for k in keys):r for r in b if r["verified"]}
    common=sorted(baseline.keys()&challenger.keys())
    pairs=[(baseline[k],challenger[k]) for k in common]
    diffs={m:interval(((x["seed"],y[m]-x[m]) for x,y in pairs),("paired",keys,m)) for m in metrics}
    return dict(n=len(pairs),base_only=len(baseline)-len(pairs),challenger_only=len(challenger)-len(pairs),
                differences=diffs, rescue=sum(not x["win"] and y["win"] for x,y in pairs),
                added_death=sum(x["win"] and not y["win"] for x,y in pairs))


def passive(row):
    raw=read(open_pin(row["file"]))
    src=raw["entry"]["source"]
    end=raw["after"]
    fairy=max(0,src["potions"].count("FairyInABottle")-end["potions"].count("FairyInABottle"))
    before={k:(v,state) for k,v,state in src["native_counters"]}
    after={k:(v,state) for k,v,state in end["native_counters"]}
    tail=(before.get("LizardTail"),after.get("LizardTail"))
    return dict(fairy=fairy,tail=tail,hp=raw["hp"],policy=raw["arm"],file=row["file"])


def build_analysis(panel="formal"):
    design=read(OUT/f"build-plan-{panel}.json.gz")
    fetched=read(OUT/f"build-results-{panel}.json.gz")
    builds={b["id"]:b for b in design["builds"]}
    rows=fetched["rows"]
    official=[r for r in rows if r["arm"]==FULL]
    full=[r for r in official if r["hp_kind"]=="full"]
    actu=[r for r in official if r["hp_kind"]=="actual"]
    metadata=lambda r:builds[r["build"]]
    panel_by_kind={}
    for kind in ("natural","legal_card","legal_rest"):
        panel_by_kind[kind]={label:measures([r for r in full if r["class_"]==label and metadata(r)["kind"]==kind])
                             for label in BATTLES}
    ordinary={str(k):measures([r for r in full if r["class_"]=="ordinary" and
                 (metadata(r)["record"]["source"]["monster_visits"]<3)==(k=="WEAK")]) for k in ("WEAK","NORMAL")}
    by_stage={}
    for stage in ("initial","early","middle","late"):
        by_stage[stage]={k:measures([r for r in full if r["class_"]==k and metadata(r)["kind"]=="natural"
                                    and metadata(r)["stage"]==stage]) for k in BATTLES}
    by_outcome={status:measures([r for r in full if metadata(r)["kind"]=="natural" and
                                metadata(r)["natural_outcome"]==status]) for status in ("Boss1Clear","Death")}
    policy={}
    for base in ("B2-NB","J0"):
        for kind in ("all","natural","legal_card","legal_rest"):
            for cls in BATTLES:
                matches=lambda r:r["hp_kind"]=="full" and r["class_"]==cls and (kind=="all" or metadata(r)["kind"]==kind)
                x=[r for r in rows if r["arm"]==base and matches(r)]
                y=[r for r in full if matches(r) and r["replicate"]<4]
                if x:
                    policy[f"{FULL}-{base}/{kind}/{cls}"]=paired(x,y,("build","replicate"),METRICS)
    adaptation=[]
    for cls in BATTLES:
        policy_by_source=defaultdict(dict)
        for r in full:
            if r["class_"]==cls and r["replicate"]<4 and r["verified"]:
                policy_by_source[r["build"]][r["replicate"]]=r
        effects=defaultdict(list)
        for r in rows:
            if r["arm"]=="B2-NB" and r["verified"] and r["hp_kind"]=="full" and r["class_"]==cls:
                baseline=r
                candidate=policy_by_source[r["build"]].get(r["replicate"])
                if candidate:
                    src="natural" if metadata(r)["kind"]=="natural" else "legal"
                    effects[src].append((r["seed"],candidate["hp"]-baseline["hp"]))
        groups={k:interval(v,(panel,cls,k)) for k,v in effects.items()}
        adaptation.append(dict(encounter_class=cls,sources=groups,
            interaction=interaction(effects,(panel,cls))))
    actual={}
    for cls in BATTLES:
        x=[r for r in actu if r["class_"]==cls]
        keys={(r["build"],r["replicate"]) for r in x}
        y=[r for r in full if r["class_"]==cls and (r["build"],r["replicate"]) in keys]
        nonfull={(r["build"],r["replicate"]) for r in x if r.get("start",0)<r.get("start_max",0)}
        actual[cls]=dict(all=measures(x),full_controls=measures(y),
            nonfull=measures([r for r in x if (r["build"],r["replicate"]) in nonfull]),
            contrasts=paired([r for r in y if (r["build"],r["replicate"]) in nonfull],
                             [r for r in x if (r["build"],r["replicate"]) in nonfull],
                             ("build","replicate"),METRICS))
    repeats=defaultdict(list)
    for r in full:
        if r["verified"]:
            repeats[(r["build"],r["class_"])].append(r)
    noise={}
    for cls in BATTLES:
        groups=[rs for (_,room),rs in repeats.items() if room==cls and set(range(8))<={r["replicate"] for r in rs}]
        half=[abs(fmean(r["hp"] for r in rs if r["replicate"]<4)-
                  fmean(r["hp"] for r in rs if 4<=r["replicate"]<8)) for rs in groups]
        noise[cls]=dict(groups=len(groups),within_hp_sd=sqrt(fmean(variance(r["hp"] for r in rs) for rs in groups)) if groups else None,
                        abs_4v4=average(half),mixed_outcome=sum(any(r["win"] for r in rs) and not all(r["win"] for r in rs)
                                                                for rs in groups))
    marginal={}
    for kind in ("legal_card","legal_rest"):
        for cls in BATTLES:
            x=[r for r in full if metadata(r)["kind"]==kind and metadata(r)["deployed"] and r["class_"]==cls]
            y=[r for r in full if metadata(r)["kind"]==kind and not metadata(r)["deployed"] and r["class_"]==cls]
            common=paired(x,y,("group","replicate"),METRICS)
            first=paired([r for r in x if r["replicate"]<8],[r for r in y if r["replicate"]<8],("group","replicate"),METRICS)
            second=paired([r for r in x if r["replicate"]>=8],[r for r in y if r["replicate"]>=8],("group","replicate"),METRICS)
            marginal[kind+"/"+cls]=dict(all=common,first=first,second=second)
    action_effect={}
    for kind in ("legal_card","legal_rest"):
        def add_or_upgrade(r):
            b=metadata(r)
            if kind=="legal_card":
                return "idx: None" not in b["branch"]
            option=int(b["branch"].split("idx: ")[1].split()[0])
            return b["root"]["offers"]["rest"][option].startswith("Smith")
        for cls in BATTLES:
            subset=[r for r in full if metadata(r)["kind"]==kind and r["class_"]==cls]
            if not subset:
                continue
            x=[r for r in subset if not add_or_upgrade(r)]
            y=[r for r in subset if add_or_upgrade(r)]
            common=paired(x,y,("group","replicate"),METRICS)
            first=paired([r for r in x if r["replicate"]<8],[r for r in y if r["replicate"]<8],("group","replicate"),METRICS)
            second=paired([r for r in x if r["replicate"]>=8],[r for r in y if r["replicate"]>=8],("group","replicate"),METRICS)
            wins=lambda rs:[dict(r,net_loss=r["start_max"]-r["hp"]) for r in rs if r.get("win")]
            paired_loss=paired(wins(x),wins(y),("group","replicate"),("net_loss",))
            action_effect[kind+"/"+cls]=dict(all=common,first=first,second=second,both_win=paired_loss)
    inventory_cases=[]
    for r in rows:
        if r["verified"] and (any(k=="LizardTail" for k,_,_ in r["after_relics"]) or
                    "FairyInABottle" in metadata(r)["record"]["source"]["potions"]):
            inventory_cases.append(passive(r))
    unique=Counter(b["kind"] for b in builds.values())
    out=dict(plan_sha=fetched["plan"],total=measures(rows),wall_s=fetched["wall_s"],allocated=fetched["assigned"],
        observed=len(rows),builds=dict(unique),groups=len({b["group"] for b in builds.values()}),
        encounter_ids={k:sorted({b["encounters"][k] for b in builds.values()}) for k in BATTLES},
        nonfinite=sum("error" in r for r in rows),native_invalid=sum(r.get("invalid",0) for r in rows),
        conditional=dict(b=sum(r.get("b_roots",0) for r in rows),c=sum(r.get("c_roots",0) for r in rows),
                         verified=sum(r.get("short_verified",0) for r in rows),
                         rejected_samples=sum(r.get("unsupported",0) for r in rows)),
        max_hp_changes=sum(r["start_max"]!=r["after_max"] for r in rows if r["verified"]),
        deck_changes=sum(r["changed_deck"] for r in rows if r["verified"]),
        longest_rejection=max((r.get("longest",0) for r in rows),default=0),
        by_class={k:measures([r for r in full if r["class_"]==k]) for k in BATTLES},
        by_kind=panel_by_kind,ordinary_tiers=ordinary,by_stage=by_stage,by_outcome=by_outcome,
        actual=actual,marginal=marginal,action_effect=action_effect,policies=policy,adaptation=adaptation,noise=noise,
        revives=dict(fairy_totals=sum(x["fairy"] for x in inventory_cases),
            fairy_examples=[x for x in inventory_cases if x["fairy"]][:8],
            lizard_changes=sum(x["tail"][0]!=x["tail"][1] for x in inventory_cases)))
    save(OUT/f"build-analysis-{panel}.json",out)
    return out


def outcome(row):
    return dict(clear=row["status"]==PASS,hp=row["end"]["hp"] if row["status"]==PASS else 0,
                raw_hp=row["end"]["hp"],gold=row["end"]["gold"],cards=row["end"]["cards"],
                upgraded=row["end"]["up"],relics=row["end"]["relics"],potions=row["end"]["potions"],
                active_potions=row["active_potions"],floor=row["end"]["floor"])


def outer_analysis():
    plan=OUT/"outer-plan.json.gz"
    build=OUT/"outer-results-r2.json.gz"
    expected={(r["seed"],r["step"]):r for r in read(plan)["roots"]}
    data=read(build)
    out={}
    for kind in KINDS:
        rows=[r for r in data["rows"] if r["kind"]==kind]
        complete=[r for r in rows if "choices" in r and all(c["verified"] and c["status"] in (PASS,"Death") for c in r["choices"])]
        matched=[]
        actual=[]
        for row in complete:
            root=expected[(row["seed"],row["step"])]
            base=next(c for c in row["choices"] if c["action"]==row["baseline"])
            top=max(row["choices"],key=lambda c:(c["status"]==PASS,c["end"]["hp"] if c["status"]==PASS else 0,
                                                   c["action"]==row["baseline"]))
            matched.append((row["seed"],outcome(base),outcome(top)))
            first=next(c for c in row["choices"] if c["action"]!=row["baseline"])
            if kind=="rest":
                option=root["readout"]["offers"]["rest"]
                states={option[int(root["menu"][str(c["action"])].split("idx: ")[1].split()[0])]:c for c in row["choices"]}
                base,first=states["Smith { enabled: true }"],states["Rest"]
            if kind=="card":
                skip=next(c for c in row["choices"] if "idx: None" in root["menu"][str(c["action"])] )
                take=next(c for c in row["choices"] if c!=skip)
                base,first=skip,take
            actual.append((row["seed"],outcome(base),outcome(first)))
        def summarize(pairs):
            return dict(baseline_clear=sum(x["clear"] for _,x,_ in pairs),alternative_clear=sum(y["clear"] for _,_,y in pairs),
                        rescue=sum(not x["clear"] and y["clear"] for _,x,y in pairs),
                        added_death=sum(x["clear"] and not y["clear"] for _,x,y in pairs),
                        differences={key:interval(((s,float(y[key])-float(x[key])) for s,x,y in pairs),(kind,key))
                                     for key in ("clear","hp","gold","cards","upgraded","relics","potions","active_potions","floor")})
        out[kind]=dict(assigned=sum(r["kind"]==kind for r in expected.values()),n=len(complete),attempts=len(rows),
            candidates=sum(len(r.get("choices",[])) for r in rows),
            statuses=dict(Counter(c["status"] for r in rows for c in r.get("choices",[]))),
            route_next_battle=dict(Counter((c["next_fight"] or {}).get("room","unreached") for r in rows for c in r.get("choices",[]))),
            hindsight=summarize(matched),matched_alternative=summarize(actual),
            contrast={"card":"take minus skip", "rest":"rest minus smith", "route":"fixed alternative minus deployed"}[kind])
    save(OUT/"outer-analysis.json",dict(differences=out,source=sha(build),plan=sha(plan),wall_s=data["wall_s"]))
    return out


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("part",choices=("pilot","formal","outer","extra"))
    args=cli.parse_args()
    if args.part=="outer":
        outer_analysis()
    else:
        build_analysis(args.part)
