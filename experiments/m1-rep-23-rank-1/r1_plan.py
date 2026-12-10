"""Freeze original training sources and new ancestor-disjoint evaluation menus."""
from collections import Counter
from hashlib import sha256

from r1_entry import ASSET, BASE, POLICY, RANK0, ROOT, open_pin, output, pin, read, save, sha
from rank_inventory import read_gzip

TIERS = ("N","E","Boss")
REGIONS = ("Overgrowth","Underdocks","HIVE")
STAGES = ("early","middle","late")
SALT = "REP-23-RANK-1/v1"
DOSES = {
    "train1": (1, (4,4,4)),
    "train2": (1, (4,4,4)),
    "train3": (1, (4,4,0)),
    "dev": (2, (16,16,16)),
    "confirm": (2, (32,32,16)),
    "breadth": (1, (8,8,4)),
}
MECHANISMS={
    "vulnerable":{"Bash","Thunderclap","Shockwave","ColossusCard","Uppercut"},
    "strength":{"Inflame","DemonForm","SpotWeakness","Flex","LimitBreak"},
    "exhaust":{"SecondWind","TrueGrit","BurningPact","EvilEye","DarkEmbrace","FeelNoPain","Corruption","FiendFire"},
    "self_damage":{"Bloodletting","Offering","Hemokinesis","Combust","Rupture","BloodWall"},
}
TARGETS = {
    "dev": ((5,6,5),(5,6,5),(5,6,5)),
    "confirm": ((7,7,7),(7,7,7),(7,8,7)),
}
RESERVE = 2


def order(*parts):
    namespace="|".join(map(str,(SALT,*parts)))
    return int.from_bytes(sha256(namespace.encode()).digest()[:8],"little")


def uniform(n,*parts):
    limit=(1<<64)//n*n
    i=0
    while True:
        v=order(*parts,i)
        if v<limit:
            return v%n
        i+=1


def region(menu):
    return "HIVE" if menu["act"]==2 else menu["public"]["region"]


def coverage(menu):
    return dict(region=region(menu),stage=menu["stage"],defense=menu["defense_count"],
                size=len(menu["public"]["deck"]),defense_op=any(menu["defense"]),
                attack_op=any(c and c["card_type"]=="Attack" for c in menu["cards"]))


def cohort(pool, role, used):
    rows=[]
    for a,area in enumerate(REGIONS):
        for b,stage in enumerate(STAGES):
            goal=TARGETS[role][a][b]
            possible=[m for m in pool if m["seed"] not in used and (region(m),m["stage"])==(area,stage)]
            assert len({m["seed"] for m in possible})>=goal+RESERVE,(role,area,stage,len(possible),len(used))
            for i in range(goal+RESERVE):
                need_defense = i%2==0
                n=max(possible,key=lambda m:(m["seed"] not in used,
                                              any(m["defense"])==need_defense,
                                              order("cohort",role,m["seed"]),order("menu",role,m["id"])))
                assert n["seed"] not in used
                used.add(n["seed"])
                rows.append(dict(menu=n,coverage=coverage(n),reserve=i>=goal,
                                 stratum=f"{area}/{stage}",rank=i))
    return rows


def conditions(menu, source, pool, role):
    folds,widths=DOSES[role]
    ordinary="weak" if source["monster_visits"] < (2 if menu["act"]==2 else 3) else "normal"
    choices=(sorted(set(pool[ordinary])),sorted(set(pool["elite"])),[pool["boss"]])
    assert all(choices) and pool["boss"]==source["boss"] and source["boss"]
    for fold in range(folds):
        for tier,width,enc,room in zip(TIERS,widths,choices,(ordinary.title(),"Elite","Boss"),strict=True):
            for index in range(width):
                atoms=(role,menu["id"],fold,tier,index)
                encounter=enc[uniform(len(enc),*atoms,"enc")]
                base=dict(tier=tier,index=index,fold=fold,encounter=encounter,room=room,mode="full")
                yield [dict(base,key=order(*atoms,"world",res),replacement=res) for res in range(3)]


def main():
    identity_path=ROOT/"identity.json"
    identity=read(identity_path)
    assert identity["base"]==BASE and identity["policy"]==sha(POLICY)
    packed_file=RANK0/"train-packed-v1/result.json"
    packed=read(packed_file)
    inherited=[read(open_pin(m)) for m in packed["native"]]
    valid=sorted([r for m in inherited for r in m["records"] if r["valid"]],key=lambda r:r["index"])
    assert len(valid)==packed["valid"]==1022
    assert sum(r["battles"]["full"] for r in valid)==32704
    old_plan=read(RANK0/"plans-v1/result.json")
    parent={k:read_gzip(ref) for k,ref in old_plan["plan"].items() if k in ("train","dev","confirm","pilot","witness")}
    assert len(parent["train"])==1024
    exclusions={m["seed"] for panel in parent.values() for m in panel}
    train=[]
    for r in valid:
        m=parent["train"][r["index"]]
        assert r["id"]==m["id"]
        train.append(dict(menu=m,coverage=coverage(m),old=r["menu"],old_proof=r["proof"],old_index=r["index"]))
    train.sort(key=lambda r:order("training-production",r["menu"]["id"]))
    inventory_file=RANK0/"corpus-v1/result.json"
    inventory=read(inventory_file)
    exclusions.update(inventory["review_seeds"])
    pool=[m for shard in inventory["shards"] for m in read_gzip(shard["path"])["rows"] if m["seed"] not in exclusions]
    assert len({m["seed"] for m in pool})>180
    confirm=cohort(pool,"confirm",exclusions)
    dev=cohort(pool,"dev",exclusions)
    assert sum(not r["reserve"] for r in dev)==48 and sum(not r["reserve"] for r in confirm)==64
    sources=dict(train=train,dev=dev,confirm=confirm)
    for role,items in sources.items():
        for i,r in enumerate(items):
            r["index"]=i
    membership={k:sorted({r["menu"]["seed"] for r in v}) for k,v in sources.items()}
    assert not set(membership["train"])&set(membership["dev"]+membership["confirm"])
    assert not set(membership["dev"])&set(membership["confirm"])
    pilot=[]
    for area in REGIONS:
        for stage in ("early","late"):
            choice=next(r for r in train if r["coverage"]["region"]==area and r["coverage"]["stage"]==stage)
            pilot.append(choice["index"])
    out=output()/"plan.json"
    save(out,dict(base=BASE,identity=pin(identity_path),old_packed=pin(packed_file),old_source=packed["native"],
         ancestor_membership=membership,source=pin(inventory_file),sources=sources,widths=DOSES,pilot=pilot,
         binary=inherited[0]["binary"],proof=inherited[0]["proof"],key_domain=SALT))
    print("plan",[(k,len(v),len(membership[k])) for k,v in sources.items()],"probe",pilot,flush=True)


if __name__=="__main__":
    main()
