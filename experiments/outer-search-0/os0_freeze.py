"""Declare doses, endpoint and panels before examining main battle outcomes."""
from os0_check import execute,delta
from os0_run import *


def original_schedule(root,fold,k):
    # Retain the original preflight fingerprint, before collision resolution.
    return schedule(root,fold,k)[0],int(order("actor",root["root"],fold,k)[:8],16)


def freeze():
    xs=read(ROOT/"qualified.json.gz")["roots"]
    pilot=read(ROOT/"pilot.json.gz")
    done={r["seed"] for r in pilot}
    pool=[r for r in xs if r["seed"] not in done]
    receipts=read(ROOT/"battles/pilot/result.json")
    assert receipts["completed"]==receipts["expected"]==256
    assert len(done)==16 and len(pool)>=192
    # Earmark a separate menu cohort so primary pair evidence stays independent.
    roles=dict(dev=pool[:64],confirm=pool[64:192],wide=pool[192:204])
    assert len(roles["wide"])==12
    schedule_keys=[original_schedule(r,f,k) for domain in [pilot,*roles.values()] for r in domain
                   for f in (0,1) for k in range(64)]
    assert len(set(schedule_keys))==len({k for k,_ in schedule_keys})==len(schedule_keys)
    roles_ids={name:[r["seed"] for r in rows] for name,rows in roles.items()}
    assert len(set(sum(roles_ids.values(),[]))|done)==220
    fixed(ROOT/"freeze.json",dict(policy=sha256(POLICY.read_bytes()).hexdigest(),
        base=BASE,source=pin(ROOT/"qualified.json.gz"),pilot=pin(ROOT/"pilot.json.gz"),
        pilot_rate=256e9/receipts["phases"][0]["wall_ns"],pilot_bytes=read(ROOT/"battles/pilot/resources.json")["bytes"],
        engines={k:pin(binary(k)) for k in TAGS},doses=DOSES,folds=2,holdout=64,
        primary=64,margin=0,tie="legacy, then rest, then REP-5, then native order",
        wide=dict(select=[4,8,16],holdout=16,all_legal=True),roles=roles_ids,
        bootstrap=20000,bootstrap_seed=2740111,unit="ancestor",interval="percentile 95%",
        hp_bins=[0,.4,.7,1.01],size_cut=25,endpoint="Boss kill",natural_gate="confirm primary lower>0 and legal online",
        technical="retain failures, exclude whole incomplete root, no replacements",
        schedule_hash=order(schedule_keys),internal_key_duplicates=len(schedule_keys)-len({j for _,j in schedule_keys})))
    if not (ROOT/"frozen-time.json").exists():
        save(ROOT/"frozen-time.json",dict(time=datetime.now(TZ).isoformat(),freeze=pin(ROOT/"freeze.json")))
    print("frozen",pin(ROOT/"freeze.json"),flush=True)


def roster(role):
    freeze=read(open_pin(read(ROOT/"frozen-time.json")["freeze"]))
    return [read(ROOT/"roots"/f"{seed}.json.gz") for seed in freeze["roles"][role]]


def bind_keys():
    assert not (ROOT/"plans/confirm0.json.gz").exists()
    keys=[]
    for role in ["pilot","dev","confirm","wide"]:
        rows=read(ROOT/"pilot.json.gz") if role=="pilot" else roster(role)
        for r in rows:
            for f in range(2):
                for k in range(64):
                    keys.append(schedule(r,f,k))
    assert all(len(set(v))==len(keys) for v in zip(*keys))
    fixed(ROOT/"key-audit.json",dict(freeze=pin(ROOT/"freeze.json"),n=len(keys),
        before=read(ROOT/"freeze.json")["schedule_hash"],after=order(keys),
        rule="Use second 32-bit word of colliding confirmation policy digest. No boss key changed.",
        code=sha256((HERE/"os0_run.py").read_bytes()).hexdigest()))


def check_entry(s,r):
    # A separate engineering-only key, not used in selection or payout.
    for i,c in enumerate(r["choices"]):
        a,q=query(r,i,2,0)
        sample=execute(s,a,q)
        require("outer_root" in sample,"unsupported_entry")
        root=sample["outer_root"]
        equal(root["pre_move"],c["state"])
        require(delta(root["pre_move"],root["entered"])==["floor"],"movement_resource_trigger")
        require(root["initial"]["board"]["hp"]>0 and root["entry_hp"]==c["state"]["hp"],"entry_hp")
        assert root["encounter"]==r["boss"] and root["room"]=="Boss"


def prepare(role):
    if role!="dev":
        assert (ROOT/"key-audit.json").exists()
    records={r["seed"]:r for r in read(ROOT/"inventory.json.gz")["records"]}
    homes=roster(role)
    qualified=[]
    rejects=[]
    with tools() as (s,q):
        for r in homes:
            assert not (ROOT/"stop.json").exists()
            try:
                if role=="wide":
                    full=recover(s,q,records[r["seed"]],True)
                    assert full["choices"][:2]==r["choices"]
                    r=full
                check_entry(s,r)
                qualified.append(r)
            except Unsupported as e:
                rejects.append([r["seed"],str(e)])
    assert qualified
    fixed(ROOT/(role+".json.gz"),dict(roots=qualified,exclusions=rejects))
    print(role,len(qualified),rejects,flush=True)
    block=4 if role=="wide" else 32
    for idx in range(0,len(qualified),block):
        rows=qualified[idx:idx+block]
        path=ROOT/"plans"/f"{role}{idx//block}.json.gz"
        if not path.exists():
            plan(path,rows,0,16 if role=="wide" else 64)


if __name__=="__main__":
    for role in sys.argv[1:]:
        if role=="freeze":
            freeze()
        elif role=="keys":
            bind_keys()
        else:
            prepare(role)
