"""Generate independent Act-I sources and freeze public candidate menus."""
from collections import Counter
from hashlib import sha256
import traceback

from paths20 import DOMAINS, OUT, RAW, open_pin, pin, read, save
from runtime20 import natural


KINDS=("card","rest","route")


def order(*items):
    return sha256(repr(items).encode()).digest()


def record_key(row):
    return row["step"],row["pre"]["phase"],row["pre"]["floor"]


def options(row):
    available={i:a for i,a in enumerate(row["menu"]) if i!=row["mask"]}
    deployed=row["action"]
    by_type={
        "card":{i:a for i,a in available.items() if a.startswith("PickCardReward {")},
        "rest":{i:a for i,a in available.items()
                if a.startswith("RestOption {") and
                row["offers"]["rest"][int(a.split("idx: ")[1].split()[0])] in
                ("Rest","Smith { enabled: true }")},
        "route":{i:a for i,a in available.items() if a.startswith("Move {")},
    }
    for kind,menu in by_type.items():
        if deployed in menu and len(menu)>1:
            if kind=="card" and not any("idx: None" in a for a in menu.values()):
                return None
            rest=sorted(set(menu)-{deployed},key=lambda i:(
                0 if kind=="card" and "idx: None" in menu[i] else 1,order("menu",record_key(row),menu[i])))
            return dict(kind=kind,step=row["step"],floor=row["pre"]["floor"],deployed=deployed,
                        menu=menu,actions=[deployed,*rest[:2]],readout=row)
    return None


def collect_source(session,domain,seed):
    path=RAW/"sources"/domain/f"{seed}.json.gz"
    if path.is_file():
        packet=read(path)
    else:
        try:
            packet=natural(session,seed)
        except Exception:
            fail=path.with_name(f"{seed}-failure.json")
            if not fail.exists():
                save(fail,dict(seed=seed,domain=domain,error=traceback.format_exc()))
            session.reset()
            return dict(seed=seed,failure=pin(fail))
        save(path,packet)
    world=packet["world"]
    roots=[(row["step"],r["kind"]) for row in world["rows"] if (r:=options(row))]
    return dict(seed=seed,status=packet["status"],roots=roots,
                steps=world["steps"],source=pin(path),seconds=packet["seconds"],proof_s=packet["proof_s"])


def source_range(domain,count):
    start,n=DOMAINS[domain]
    assert 0<count<=n
    return range(start,start+count)


def assign_roots(records,target):
    candidates={k:[] for k in KINDS}
    for rec in records:
        if "failure" in rec:
            continue
        for step,kind in rec["roots"]:
            candidates[kind].append((rec["seed"],step,rec["source"]))
    chosen=[]
    used=set()
    for kind in ("rest","card","route"):
        group=[]
        for seed,step,source in sorted(candidates[kind],key=lambda row:order("root",kind,*row[:2])):
            if seed not in used:
                packet=read(open_pin(source))
                row=next(r for r in packet["world"]["rows"] if r["step"]==step)
                root=options(row)
                assert root["kind"]==kind
                group.append(dict(root,seed=seed,source=source,prefix=packet["world"]["tape"][:step],
                                  baseline_status=packet["status"]))
                used.add(seed)
            if len(group)==target:
                break
        chosen.extend(group)
    return chosen


def source_summary(rows):
    return dict(worlds=len(rows), status=dict(Counter(r.get("status","engineering_failure") for r in rows)),
                menus=dict(Counter(k for r in rows for _,k in r.get("roots",[]))),
                deployment_s=sum(r.get("seconds",0) for r in rows),proof_s=sum(r.get("proof_s",0) for r in rows))
