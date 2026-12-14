"""Collect frozen evidence. The final step writes a one-way stop marker."""
from os1_follow import *
import gzip

ARCH=JOB/"archive"
BUNDLE=HERE/"results"


def development():
    active()
    assert (JOB/"locksheets/control.json").is_file()
    if (ARCH/"screen.json").exists():
        assert (ARCH/"development.json.gz").exists()
        return
    root=rows("dev-raw")
    panels={}
    records={}
    for f in sorted(JOB.glob("audits/dev-*.json.gz")):
        tag=f.name.split('.')[0]
        panel=rows(tag)
        records[tag]=[[s,int(x['win']) if x["ok"] else -1,x.get("overrides")] for s,x in panel.items()]
        if tag=="dev-raw":
            continue
        diff=[x['win']-root[s]['win'] for s,x in panel.items() if x["ok"] and root[s]["ok"]]
        complete=[x for s,x in panel.items() if x["ok"] and root[s]["ok"]]
        panels[tag]=dict(n=len(diff),raw=sum(root[r["seed"]]['win'] for r in complete),
            gain=diff.count(1),loss=diff.count(-1),net=sum(diff),changed=sum(r['overrides']>0 for r in complete),
            actions=sum(r["overrides"] for r in complete))
    assert len(panels)==27
    history={}
    for k in ("early","complete"):
        r=read(JOB/f"fits/{k}/fitted.json")
        for ref in read(open_pin(r['inputs'])):
            open_pin(ref)
        open_pin(r["normal"])
        history[k]={s:r[s] for s in ('worlds','ancestors','menus','randomized')}
        history[k]['panels']=len(r["groups"])
    pair=read(JOB/"fits/pair/matrix.json")
    history["pairs"]=dict(rows=pair["n"],instances=pair["pairs"],names=len(pair["table"]))
    old=set()
    for ref in read(JOB/"history/inputs.json")["plans"]:
        old.update(read(open_pin(ref))["seeds"])
    actual=set(s for f in JOB.glob("panels/*/plan.json") for s in read(f)["seeds"])
    assert old.isdisjoint(actual)
    fixed(ARCH/"development.json.gz",records)
    fixed(ARCH/"screen.json",dict(panels=panels,history=history,used_ids=len(old),
        physical_starts=len(actual),overlap_by_id=len(old&actual)))


def inventory():
    counts=Counter()
    sections={}
    panels={}
    seen=set()
    for f in sorted(JOB.glob("panels/*/plan.json")):
        tag=f.parent.name
        seen.update(read(f)["seeds"])
        c=read(JOB/"inventory"/(tag+".json"))
        assert c["panel"]==tag
        open_pin(c["audit"])
        open_pin(c["receipts"])
        counts.update(c["counts"])
        sections.setdefault(tag.split("-")[0],Counter()).update(c["counts"])
        panels[tag]=c
    assert len(panels)==len(list(JOB.glob("audits/*.json.gz")))==len(list(JOB.glob("inventory/*.json")))
    assert counts["physical"]==counts["effective"]+sum(len(p["unresolved"]) for p in panels.values())
    assert counts["full"]==counts["physical"]-counts["quarantine_attempts"]//2
    fixed(ARCH/"inventory.json",dict(counts=counts,sections=sections,panels=panels,distinct=len(seen)))


def preflight():
    active()
    verify_backend()
    start=read(JOB/"start.json")
    assert start["head"]==HEAD==subprocess.check_output(["git","rev-parse","HEAD"],cwd=REPO,text=True).strip()
    assert sha256(POLICY.read_bytes()).hexdigest()==start["policy"]
    assert sha256(CONTRACT.read_bytes()).hexdigest()==start["contract"]
    assert read(JOB/"storage.json")["note"]==sha256(AMENDMENT.read_bytes()).hexdigest()
    for ref in read(JOB/"main-sealed.json")["refs"]:
        open_pin(ref)
    for term in ("main","end","transfer"):
        assert (JOB/f"comparisons/{term}.json").is_file()
    if read(JOB/"locksheets/control.json")["seeds"][1]:
        assert (JOB/"comparisons/control.json").is_file()
    from os1_final import check
    check()


def prepare():
    preflight()
    development()
    inventory()
    files=[]
    for path in sorted(JOB.iterdir()):
        if path.name in ("runtime","tasks","locks","archive","panels"):
            continue
        if path.is_dir():
            files.extend(f for f in sorted(path.rglob("*")) if f.is_file())
        else:
            files.append(path)
    files+=sorted(JOB.glob("panels/*/plan.json"))+sorted(JOB.glob("panels/*/result.json"))
    assert all(f.suffix not in (".tmp",".partial",".writing") for f in files)
    fixed(ARCH/"assets.json.gz",[pin(f) for f in files])
    print("prepared",read(ARCH/"inventory.json")["counts"],flush=True)


def costs():
    modules=Counter()
    phases=Counter()
    completed=[]
    all_samples=ac=0
    minimum=10**15
    for folder in sorted((JOB/"tasks").iterdir()):
        f,=folder.glob("jobs/*.json")
        r=read(f)
        assert not r["active_after"] and not r["forced"] and not r["deadline_fired"]
        if r["exit"]:
            # The first read-only inventory met ActionLimit and lacked optional telemetry.
            assert r["module"]=="os1_inventory" and r["exit"]==1
        tag=r["module"]
        modules[tag]+=r["cpu"]
        if tag in ("os1_selected","os1_dynamic","os1_worker"):
            phases[r['args'][0].split('-')[0]]+=r["cpu"]
        all_samples+=len(r["samples"])
        ac+=sum(s["power"]["ac"]==1 for s in r["samples"])
        minimum=min(minimum,*(s["free_bytes"] for s in r["samples"]))
        completed.append(dict(task=tag,args=r["args"],cpu=r["cpu"],peak_mb=r["peak_mb"],
            start=r["start"],stop=r["stop"],exit=r["exit"],after=r["active_after"],forced=r["forced"],
            timed_out=r["deadline_fired"],record=pin(f),log=pin(next(folder.glob("*.log")))))
    assert ac==all_samples and minimum>STOP_GB*1e9
    return dict(jobs=len(completed),cpu_s=sum(modules.values()),modules=modules,production_s=phases,
        min_bytes=minimum,samples=all_samples,ac=ac,peak_job_mb=max(t["peak_mb"] for t in completed),
        failed=sum(t["exit"]!=0 for t in completed),rows=completed)


def storage():
    # Count logical bytes and files, without descending into other studies.
    total={}
    for root,dirs,files in os.walk(JOB):
        rel=Path(root).relative_to(JOB)
        top=rel.parts[0] if rel.parts else "_"
        entry=total.setdefault(top,Counter())
        with os.scandir(root) as scan:
            for f in scan:
                if f.is_file(follow_symlinks=False):
                    entry["bytes"]+=f.stat(follow_symlinks=False).st_size
                    entry["files"]+=1
    return total


def publish(path,blob):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        part=path.with_suffix(path.suffix+".partial")
        part.write_bytes(blob)
        part.replace(path)
    assert path.read_bytes()==blob


def export():
    closed=read(JOB/"closed.json")
    for ref in closed["artifacts"]:
        open_pin(ref)
    collect="""start storage warning slices relearn transfer control main-sealed parity closed
        stages/challenge stages/chosen locksheets/main locksheets/end locksheets/control
        bank/v1-fit bank/physical-check branch/ranking control/calibration archive/screen archive/inventory
        archive/resources comparisons/main comparisons/main-slices comparisons/end comparisons/transfer
        comparisons/focus""".split()
    compressed="""branch/oof archive/development archive/assets comparisons/main-events comparisons/main-pairs
        comparisons/end-pairs comparisons/rank comparisons/focus-events""".split()
    if (JOB/"comparisons/control.json").exists():
        collect.append("comparisons/control")
        compressed.append("comparisons/control-pairs")
    sources={s+".json":(JOB/(s+".json")).read_bytes() for s in collect}
    sources.update({s+".json.gz":(JOB/(s+".json.gz")).read_bytes() for s in compressed})
    sources["branch/policy.json.gz"]=gzip.compress((JOB/"branch/policy.json").read_bytes(),9,mtime=0)
    index={}
    for name,blob in sorted(sources.items()):
        publish(BUNDLE/name,blob)
        index[name]=sha256(blob).hexdigest()
    publish(BUNDLE/"manifest.json",orjson.dumps(index,option=orjson.OPT_INDENT_2)+b"\n")
    print("export",len(sources),sum(map(len,sources.values())),pin(JOB/"closed.json"),flush=True)


def close():
    from monitoring import SystemMonitor
    preflight()
    for ref in read(ARCH/"assets.json.gz"):
        open_pin(ref)
    resources=costs()
    m=SystemMonitor()
    try:
        s=sample(m,"close")
    finally:
        m.close()
    active()
    assert s["power"]["ac"]==1 and s["free_bytes"]>STOP_GB*1e9
    resources.update(end_power=s["power"],end_bytes=s["free_bytes"],storage=storage())
    save(ARCH/"resources.json",resources)
    active()
    paths=sorted(p for p in ARCH.iterdir() if p.is_file())
    fixed(JOB/"closed.json",dict(state="closed-research-only",time=now().isoformat(),head=HEAD,
        automatic_promotion=False,deleted=0,artifacts=[pin(p) for p in paths]))
    print("closed",resources["jobs"],resources["cpu_s"],resources["end_bytes"],flush=True)
    export()


if __name__=="__main__":
    {"development":development,"prepare":prepare,"close":close,"export":export}[sys.argv[1]]()
