"""Verify checkpoint, public data, native replay and worker receipts before release."""
from collections import Counter
from datetime import datetime
import hashlib

from night_paths import BASE, CONTRACT, OUT, RAW, REPO, arm_directory, read, save, sha
from night_report import ARMS, N5, N6, run_report, value_report, write
from figures import run_plot, value_plot


def canonical(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def bound(entry, directory=RAW):
    path=directory/entry["path"]
    assert path.is_file(),path
    if "bytes" in entry:
        assert path.stat().st_size==entry["bytes"],path
    assert sha(path)==entry["sha256"],path
    return path


def arm_inventory():
    value={}
    for arm in ARMS:
        folder=arm_directory(arm)
        recent=folder/"end.json"
        points={}
        for file in sorted((folder/"points").glob("*.json")):
            x=read(file)
            for key in ("training","deployment"):
                bound(x[key])
            points[str(x["step"])]=dict(train=x["training"],deploy=x["deployment"],file=sha(file))
        full=folder/"battle-full.json"
        screen=folder/"battle-screen.json"
        sizes={}
        proof_n=0
        for panel in ([read(full)["panels"]] if full.exists() else [])+list(read(screen).values() if screen.exists() else []):
            for name,val in panel.items():
                path=bound(val["records"],RAW/"value"/arm)
                rows=read(path)
                assert len(rows)==val["complete"] and all(x["verified"] for x in rows)
                proof_n+=len(rows)
                sizes[name]=max(sizes.get(name,0),len(rows))
        predicted=sorted((folder/"prediction").glob("*.json"))
        for rec in predicted:
            bound(read(rec)["raw"])
        ini=folder/"freeze.json"
        value[arm]=dict(points=points,native_verified=proof_n,panels=sizes,predicted=len(predicted),
                        end=read(recent)["step"] if recent.exists() else None,freeze=sha(ini) if ini.exists() else None)
    return value


def run_inventory():
    result={}
    seen={}
    for name,folder in (("N5",N5),("N6",N6)):
        phases=[]
        for path in (folder.glob("*.json") if name=="N5" else (folder/"phases").glob("*.json")):
            r=read(path)
            if not isinstance(r,dict) or "files" not in r:
                continue
            counters=Counter()
            for entry in r["files"]:
                pin=entry["path"]
                if pin not in seen:
                    f=bound(entry)
                    data=read(f)
                    counters_for_shard=Counter()
                    for row in data["rows"]:
                        counters_for_shard.update(rows=1,verified=int(row.get("verified",row.get("native_verified",False))))
                    seen[pin]=counters_for_shard
                counters.update(seen[pin])
            assert counters["verified"]==r.get("verified",0),path
            counts_key="completed" if name=="N5" else "executed"
            assert r.get(counts_key)==counters["rows"],path
            phases.append(dict(file=path.relative_to(OUT).as_posix(),rows=counters["rows"],verified=counters["verified"]))
        points={}
        for path in sorted((folder/"points").glob("*.json")):
            row=read(path)
            bound(row["training"])
            bound(row["deployment" if name=="N5" else "deploy"])
            points[str(row["generation"])]=sha(path)
        result[name]=dict(phases=phases,points=points,finished=(folder/"end.json").exists())
    wins=[]
    for path in sorted((RAW/"run/N6/victories").glob("*.json.gz")):
        x=read(path)
        row=x["result"]
        assert row["replay"]["status"]==row["status"]=="Victory" and row["verified"]
        wins.append(dict(path=path.relative_to(RAW).as_posix(),sha256=sha(path),role=x["role"],seed=row["seed"]))
    return result,wins


def production():
    p=OUT/"value/ordinary/index.json"
    if not p.exists():
        return None
    d=read(p)
    cnt=Counter()
    worlds=set()
    for pin in d["files"]:
        data=read(bound(pin))
        source={r["seed"]:r for r in data["rows"]}
        for seed,i in pin["positions"]:
            r=source[seed]
            assert r["native_verified"] and r["ordinary"][i]["verified"]
            worlds.add(seed)
            cnt.update(fights=1,C=len(r["ordinary"][i]["C"]))
    assert (cnt["fights"],cnt["C"],len(worlds))==(d["counts"]["verified"],d["counts"]["C"],d["worlds"])
    return dict(index=sha(p),verified=cnt["fights"],C=cnt["C"],worlds=len(worlds))


def jobs():
    manifests={}
    for p in sorted((OUT/"jobs").glob("*.json")):
        d=read(p)
        assert d["active_after"]==0
        log=RAW/d["log"]
        assert log.is_file()
        manifests[p.name]=dict(module=d["module"],exit=d["exit"],active_after=d["active_after"],
                              start=d["start"],stop=d["stop"],forced=d["forced"],cpu=d["cpu"],
                              raw_log=dict(path=d["log"],sha256=sha(log)),receipt=sha(p))
    return manifests


def timeline(lines, workers):
    budget=read(OUT/"budget.json")
    start=datetime.fromisoformat(budget["start"])
    now=datetime.now().astimezone()
    lines.extend(["","## 实际时钟与回收","",
        f"从北京时间 {start:%m-%d %H:%M:%S} 到归档 {now:%m-%d %H:%M:%S}，墙钟 {(now-start).total_seconds()/60:.1f} 分钟。"
        f"所有 {len(workers)} 份已结束的研究 Job 账本活动工作器为 0。", "",
        "| 阶段 | 实际开始 | 实际结束 | 墙钟分钟 |",
        "| --- | --- | --- | ---: |"])
    stages={"value_train","ordinary","mixed_value","value_eval","value_audit","value_review","paired_diagnostics"}
    value=[r for r in workers.values() if r["module"] in stages]
    if value:
        entered=min(r["start"] for r in value)
        finish=max(r["stop"] for r in value)
        a=datetime.fromtimestamp(entered).astimezone()
        b=datetime.fromtimestamp(finish).astimezone()
        lines.append(f"| 价值专项目标 | {a:%H:%M:%S} | {b:%H:%M:%S} | {(finish-entered)/60:.1f} |")
    for folder,stage in ((N5,"第一幕"),(N6,"完整跑局")):
        clock=folder/"clock.json"
        if not clock.exists():
            continue
        entered=read(clock)["start"]
        finish=read(folder/"end.json")["finish"] if (folder/"end.json").exists() else now.timestamp()
        a=datetime.fromtimestamp(entered).astimezone()
        b=datetime.fromtimestamp(finish).astimezone()
        lines.append(f"| {stage} | {a:%H:%M:%S} | {b:%H:%M:%S} | {(finish-entered)/60:.1f} |")
    return now


def run():
    w=jobs()
    v=arm_inventory()
    r,wins=run_inventory()
    ordinary=production()
    timing=OUT/"value/paired-order.json"
    if timing.exists():
        assert all(x["all_blocks_match"] for x in read(timing).values())
    refer=maybe_eligibility()
    value_plot()
    run_plot()
    value=value_report()
    full=run_report()
    now=timeline(value,w)
    timeline(full,w)
    value.append("")
    if refer:
        value.append("后续优先验证通过完整开发护栏的价值臂在共同开局上的配对收益，并保持精英、Boss 与普通分项。")
    else:
        value.append("后续优先检查近分误差和实际可部署决策是否在同一机制阶段共同改善。")
    if r["N6"]["finished"]:
        full.extend(["","后续优先在同一分章节合同下扩充自然 Act II/III 入口，并继续按新开局及自然续局分别报告。"])
    else:
        full.extend(["","完整跑局未形成正式结束账本，已保存的阶段、失败和检查点见归档。"])
    docs=REPO/"docs"
    targets=[docs/"m1-rep-12-temp-2c-night-results.md",docs/"m1-rep-12-temp-2c-night-run-results.md"]
    for path,lines in zip(targets,(value,full),strict=True):
        write(path,lines)
    payload=dict(base=BASE,contract=sha(CONTRACT),finished=now.isoformat(),deadline=read(OUT/"budget.json"),analysis=v,
                 run=r,ordinary=ordinary,new_victories=wins,jobs=w,active=0,reports={p.name:canonical(p) for p in targets},
                 sources={p.name:canonical(p) for p in sorted((REPO/"engine/TemporalNight").glob("*.py"))},
                 ledger={p.relative_to(OUT).as_posix():canonical(p) if p.suffix in (".md",".json") else sha(p)
                         for p in sorted(OUT.rglob("*")) if p.is_file() and p.name!="archive.json"})
    save(OUT/"archive.json",payload)
    print("Verified NIGHT archive",len(payload["ledger"]),"ledger files",len(w),"jobs",len(wins),"new victory proofs")


def maybe_eligibility():
    backend=N5/"backend.json"
    return backend.exists() and read(backend)["candidate"] is not None


if __name__=="__main__":
    run()
