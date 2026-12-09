"""Predeclare ancestor-isolated cohorts using public fields and fixed hash order."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from time import perf_counter

from rank_inventory import menu_record, read_gzip
from rank_job import ARM, BASE, POLICY, REVIEW, ROOT, open_pin, output, pin, read, save, sha

SALT="REP-23-RANK-0/ancestor-and-menu/v1"
STAGES=("early","middle","late")
WITNESSES=(("case-01",10,{"ShrugItOff","Breakthrough"}),("case-01",17,{"ColossusCard","Anger"}),
           ("case-03",None,set()),("case-08",23,{"EvilEye"}),("case-08",25,{"TrueGrit","BloodWall"}),
           ("case-11",25,{"Taunt","BloodWall","PerfectedStrike"}))


def key(*fields):
    return sha256("|".join((SALT,*map(str,fields))).encode()).digest()


def order(*fields):
    return int.from_bytes(key(*fields),"big")


def balanced(rows, role, n, used, *, defense=False, per_ancestor=1, stratify_defense=False):
    assert n%2==0
    groups=defaultdict(list)
    for r in rows:
        if r["seed"] in used or (defense and not any(r["defense"])):
            continue
        if stratify_defense:
            spec=(any(r["defense"]),r["defense_count"]<=2)
        else:
            spec=()
        group=(r["act"],r["stage"],*spec)
        groups[group].append(r)
    for k,items in groups.items():
        # Ancestor rank is common to all its menu rows within this cohort.
        items.sort(key=lambda r:(order(role,r["seed"]),order(role,r["id"])),reverse=True)
    counts=Counter()
    picks={1:[],2:[]}
    for act in (2,1):
        categories=sorted((g for g in groups if g[0]==act),key=lambda g:order(role,g))
        for _ in range(n//2):
            choices=[g for g in categories if groups[g]]
            if not choices:
                break
            def earliest(g):
                return sum((r["stage"],*( (any(r["defense"]),r["defense_count"]<=2) if stratify_defense else () ))==g[1:]
                           for r in picks[act])
            while choices:
                k=min(choices,key=earliest)
                items=groups[k]
                while items and counts[items[-1]["seed"]]>=per_ancestor:
                    items.pop()
                if items:
                    chosen=items.pop()
                    picks[act].append(chosen | {"cohort":role})
                    counts[chosen["seed"]]+=1
                    break
                choices.remove(k)
        assert len(picks[act])==n//2,(role,act,len(picks[act]),n)
    used.update(counts)
    return [r for pair in zip(picks[1],picks[2],strict=True) for r in pair]


def witness_plans(rows, review):
    result=[]
    absent=[]
    for case,floor,want in WITNESSES:
        matches=[r for r in rows if r["seed"]==review[case] and (floor is None or r["floor"]==floor)
                 and want <= {c["kind"] for c in r["cards"] if c}]
        if floor is None:
            matches=[r for r in matches if any(r["defense"])]
        if not matches:
            absent.append(dict(case=case,floor=floor,wanted=sorted(want),reason="outside complete pure four-option contract"))
            continue
        selected=min(matches,key=lambda r:(not any(r["defense"]),order("witness",r["id"])))
        result.append(selected | dict(cohort="witness",review_case=case))
    return result,absent


def extras(rows,max_per_act,upper):
    selected=set()
    for act in (1,2):
        low=[r for r in rows if r["act"]==act and 0 < r["public"]["hp"]/r["public"]["max"]<=upper]
        low.sort(key=lambda r:order("actual-hp",r["id"]))
        selected.update(r["id"] for r in low[:max_per_act])
    return [r | {"actual_hp_test":r["id"] in selected} for r in rows]


def supplemental_witness(plan_id):
    original=ROOT/plan_id/"result.json"
    plan=read(original)
    inventory=read(open_pin(plan["inventory"]))
    seed=plan["review_seeds"]["case-01"]
    shard=next(r for r in inventory["shards"] if seed in r["ancestors"])
    index=read_gzip(shard["path"])
    source=index["source"]
    archived=next(r for r in read_gzip(source) if r["seed"]==seed)["arms"][ARM]
    assert archived["verified"] and archived["verification"]=="FULL"
    world=archived["world"]
    native=next(r for r in world["rows"] if r["step"]==248)
    witness,status=menu_record(native,world,seed,source,diagnostic_aux=True)
    assert status=="admitted" and witness["floor"]==17 and witness["act"]==2
    assert witness["diagnostic_auxiliary_actions"]==["DiscardPotion { potion_slot: 0 }"]
    assert [c and c["kind"] for c in witness["cards"]]==["ColossusCard","Anger","Thunderclap",None]
    rows=read_gzip(plan["plan"]["witness"])
    rows.append(witness | dict(cohort="witness",review_case="case-01"))
    path=output()/"witness.json.gz"
    save(path,rows)
    plan["plan"]["witness"]=pin(path)
    plan["counts"]["witness"]["menus"]=len(rows)
    plan["counts"]["witness"]["act"]["2"]+=1
    coverage=plan["counts"]["witness"]["coverage"]
    name="2/early/witness/defense=True"
    coverage[name]=coverage.get(name,0)+1
    plan.update(parent=pin(original),missing_witness=[],
                supplemental_witness="case-01 step 248 includes four legal card choices and one separate legal potion discard")
    save(output()/"result.json",plan)


def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("inventory",nargs="?")
    arg.add_argument("--witness-supplement")
    args=arg.parse_args()
    if args.witness_supplement:
        assert not args.inventory
        supplemental_witness(args.witness_supplement)
        return
    started=perf_counter()
    path=ROOT/args.inventory/"result.json"
    corpus=read(path)
    assert corpus["policy"]==sha(POLICY)
    rows=[r for p in corpus["shards"] for r in read_gzip(p["path"])["rows"]]
    assert len(rows)==corpus["menus"]==len({r["id"] for r in rows})
    documented={r["case"]:r["seed"] for r in read(REVIEW/"selection.json")["cases"]}
    used=set(documented.values())
    plans={}
    plans["pilot"]=balanced(rows,"pilot",32,used)
    plans["dev"]=extras(balanced(rows,"dev",64,used),4,.6)
    natural=balanced(rows,"confirm-random",48,used)
    defense=balanced(rows,"confirm-defense",16,used,defense=True)
    plans["confirm"]=extras(natural+defense,8,.6)
    plans["train"]=balanced(rows,"train",1024,used,per_ancestor=2,stratify_defense=True)
    plans["witness"],not_admitted=witness_plans(rows,documented)
    plans["boss"]=[r | {"cohort":"boss"} for act in (1,2)
                   for r in sorted((r for r in plans["confirm"] if r["act"]==act),key=lambda r:order("boss-diagnostic",r["id"]))[:8]]
    by_seed={role:{r["seed"] for r in rs} for role,rs in plans.items() if role!="boss"}
    for role,seeds in by_seed.items():
        assert all(seeds.isdisjoint(ss) for name,ss in by_seed.items() if name!=role)
    refs={}
    counters={}
    for role,selected in plans.items():
        dest=output()/f"{role}.json.gz"
        save(dest,selected)
        refs[role]=pin(dest)
        counters[role]=dict(menus=len(selected),ancestors=len({r["seed"] for r in selected}),
            act=Counter(r["act"] for r in selected),coverage=Counter(f'{r["act"]}/{r["stage"]}/{r["cohort"]}/defense={any(r["defense"])}' for r in selected),
            actual_hp_tests=sum(bool(r.get("actual_hp_test")) for r in selected))
    save(output()/"result.json",dict(base=BASE,policy=sha(POLICY),inventory=pin(path),salt=SALT,plan=refs,
         counts=counters,review_seeds=documented,missing_witness=not_admitted,train_nested_backup=512,
         fresh_natural=[4022900000,512],diagnostic_key_namespaces=["pilot","train","dev","confirm","boss","witness"],
         development_gate="full max-HP M gain at least 0.5 HP against B-XL on eligible development menus, gain positive in both folds, and FULL route smoke",
         seconds=perf_counter()-started))
    print({k:(v["menus"],v["ancestors"],v["actual_hp_tests"]) for k,v in counters.items()},flush=True)


if __name__=="__main__":
    main()
