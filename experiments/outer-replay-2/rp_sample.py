"""External measurement plans never read back into the search populations."""
from rp_chains import *
from rp_growth import anchors

PANEL=JOB/"study/paired"
SELECT=JOB/"sampling.json"
DEPTH=480
TEST_FOLD="rp2-standard/test"


def preregister():
    plan=read(PANEL/"plan.json")
    assert DEPTH in plan["points"]
    high={f"{arm}/{dirname.name}":max([read(f)["cpu"] for f in dirname.glob("*.receipt.json")]+[0])
          for arm in "CH" for dirname in (PANEL/arm).glob("*")}
    assert max(high.values())<DEPTH
    return put(SELECT,dict(when=now().isoformat(),panel=pin(PANEL/"plan.json"),last=high,
        chain="by seed and arm, max (number reached, last z), earliest tie. 8 keys, descriptive, SF8",
        growth="by seed: earliest first boss, then different entry preferring H regression/dip, H, earliest.",
        growth_scope="O96, four paired keys per enemy, encountered stages only, external worlds never fitted",
        resources="4 old positives plus second-neighbor, O96 + P6 and both LizardTail cases also T12; 8 paired keys",
        budget=DEPTH,source=sha(HERE/"rp_sample.py")))


def panel(batch):
    plan=read(SELECT)
    assert plan["source"]==sha(HERE/"rp_sample.py")
    assigned=read(open_pin(plan["panel"]))["pool"]
    for entry in assigned[6*batch:6*batch+6]:
        seed=entry["seed"]
        for arm in "CH":
            d=PANEL/arm/str(seed)
            files=sorted(d.glob("*.receipt.json"))
            assert (d/"complete.json").exists() or (files and read(files[-1])["cpu"]>=DEPTH),(seed,arm)
            rows=[]
            for f in files:
                a=read(f)
                if a["cpu"]>DEPTH:
                    break
                if a.get("marks") and a["status"] in ("Death","Victory"):
                    rows.append(a)
            yield seed,arm,rows


def new_growth(batch):
    seen={}
    for seed,arm,rows in panel(batch):
        seen.setdefault(seed,[]).extend(rows)
    for seed,items in seen.items():
        if not items:
            continue
        key=lambda t:(t["index"],t["arm"])
        first=min(items,key=key)
        yield dict(seed=seed,ref=first["file"],source="early-"+first["arm"])
        def dip(t):
            lin=t.get("lineage",{})
            return bool(lin.get("regress") or lin.get("past_dip"))
        # Include a distinct pre-fight state, never a differently ordered copy of the entry.
        state=point(old_record(first["file"])["world"])["ov_pre"]
        for t in sorted(items,key=lambda t:(not dip(t),t["arm"]!="H",key(t))):
            if t["trace"]==first["trace"]:
                continue
            other=point(old_record(t["file"])["world"])["ov_pre"]
            if other!=state:
                yield dict(seed=seed,ref=t["file"],source=("dip-" if dip(t) else "alternative-")+t["arm"])
                break


def new_actors(batch):
    for seed,arm,rows in panel(batch):
        if not rows:
            continue
        t=max(rows,key=lambda t:(len(t["marks"]),t["marks"][-1]["z"],-t["index"]))
        q=point(old_record(t["file"])["world"])
        yield dict(seed=seed,ref=t["file"],key=f"{arm}-{seed}",id=FIX,cut=q["step"],state=sig(q["ov_pre"]))


def resources_panel():
    for t in read(JOB/"chain/historical/plan.json")["settings"]:
        if t["key"].endswith("positive") or t["key"]=="second-neighbor":
            for who in ([STOCK,BELT,TAIL] if t["key"].startswith("second-") else [STOCK,BELT]):
                yield dict(t,key=t["key"]+"-"+who,id=who)


def setup(tag):
    if tag=="resources":
        settings=list(resources_panel())
        folds=[("cost-v1",8)]
    elif tag.startswith("fresh"):
        settings=list(new_actors(int(tag[-1])))
        folds=[("independent-new",8)]
    else:
        raise ValueError(tag)
    print(locked(tag,settings,folds),flush=True)


if __name__=="__main__":
    verify_backend()
    check()
    name=sys.argv[1]
    if name=="preregister":
        print(preregister())
    else:
        if not (JOB/"chain"/name/"plan.json").exists():
            setup(name)
        if len(sys.argv)>2:
            run(name,int(sys.argv[2]))
