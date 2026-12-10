"""Record continuous FULL production and the scheduled midpoint inventory."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from itertools import combinations
from time import perf_counter

import numpy as np

from r1_entry import LOCAL, ROOT, clock, output, pin, read, save
from rank_inventory import read_gzip


def run_inventory(name):
    run=ROOT/name
    config_path=run/"config.json"
    config=read(config_path)
    jobs=[read(p) for p in (run/"jobs").glob("*.json")]
    counts=Counter()
    by_room=defaultdict(Counter)
    tiers=Counter()
    menus=Counter()
    label_capacity=Counter()
    invalid=[]
    rows=[]
    for path in (run/"progress").glob("*.json"):
        try:
            row=read(path)
        except (OSError,ValueError):
            continue
        rows.append(row)
        counts.update(row["counts"])
        menus[row["role"],bool(row["valid"])]+=1
        label_capacity[row["role"]]+=row["retained"]
        tiers.update({k:row["counts"].get(k,0) for k in ("N","E","Boss")})
        for tier,metadata in row["cost"].items():
            by_room[tier].update(metadata)
        if not row["valid"]:
            invalid.append(dict(role=row["role"],index=row["index"],error=row["error"]))
    live_start=datetime.fromtimestamp(config_path.stat().st_mtime,LOCAL)
    nominal_end=datetime.now(LOCAL) if not jobs else datetime.fromtimestamp(max(j["stop"] for j in jobs),LOCAL)
    intake=ROOT/"recovery-intake-v1/recovery.json"
    interrupted=not jobs and intake.is_file() and read(intake)["source"]==name
    if interrupted:
        nominal_end=datetime.fromisoformat(read(intake)["last_durable"])
    wall=(nominal_end-live_start).total_seconds()
    intervals={}
    for minutes in (15,30,60):
        tail=[p for p in (run/"progress").glob("*.json")
              if datetime.fromtimestamp(p.stat().st_mtime,LOCAL)>nominal_end-timedelta(minutes=minutes)]
        actual=Counter()
        for path in tail:
            try:
                row=read(path)
            except (OSError,ValueError):
                continue
            actual.update(row["counts"])
        width=min(wall,60*minutes)
        intervals[str(minutes)]=dict(FULL=actual["FULL"],per_second=actual["FULL"]/width if width>0 else 0)
    return dict(config=pin(config_path),wall_s=wall,counts=counts,by_room=by_room,tiers=tiers,
                menus={f"{k[0]}/{k[1]}":v for k,v in menus.items()},role_labels=label_capacity,
                total_tasks=len(config["selected"]),settled=len(rows),roles=config["roles"],technical_menus=invalid,
                rate=counts["FULL"]/wall if wall>0 else 0,windows=intervals,
                job_cpu=sum(j["cpu"] for j in jobs) if jobs else None,
                active_after=[j["active_after"] for j in jobs],
                status="interrupted" if interrupted else "drained" if jobs else "live")


def label_precision(names):
    accepted={}
    for name in names:
        for path in (ROOT/name/"progress").glob("dev-*.json"):
            try:
                r=read(path)
            except (OSError,ValueError):
                continue
            if r["valid"]:
                accepted[r["id"]]=r
    pair=list(combinations(range(4),2))
    j,k=tuple(zip(*pair))
    squared=defaultdict(list)
    zero=0
    for item in accepted.values():
        r=read_gzip(item["menu"])
        zero+=all(o["death"] for x in r["scenarios"] if x["scenario"]["tier"]=="Boss" for o in x["options"])
        for tier in ("N","E","Boss"):
            both=[]
            for f in (0,1):
                part=sorted((x for x in r["scenarios"] if (x["scenario"]["tier"],x["scenario"]["fold"])==(tier,f)),
                            key=lambda v:v["scenario"]["index"])
                both.append(np.array([[c["Y"] for c in x["options"]] for x in part]))
            for use in (4,16):
                for a,b in (both,both[::-1]):
                    x,y=a[:use].mean(0),b.mean(0)
                    squared[tier,use].extend(((x[list(j)]-x[list(k)])-(y[list(j)]-y[list(k)]))**2)
    return dict(menus=len(accepted),zero_boss_menus=zero,
                rmse={f"{t}/K{use}":float(np.sqrt(np.mean(v))) for (t,use),v in squared.items()})


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("runs",nargs="+")
    cli.add_argument("--midpoint",action="store_true")
    args=cli.parse_args()
    started=perf_counter()
    time=datetime.now(LOCAL)
    bounds=clock()
    if args.midpoint:
        midpoint=datetime.fromisoformat(bounds["midpoint"])
        assert abs((time-midpoint).total_seconds())<=8*60
    runs={name:run_inventory(name) for name in args.runs}
    left=(datetime.fromisoformat(bounds["hard"])-time).total_seconds()
    rate=max((r["windows"]["30"]["per_second"] for r in runs.values()),default=0)
    formal=40960/rate if rate else None
    remaining_target=max(0,190208-288-sum(r["counts"]["FULL"] for r in runs.values()))
    full_left=remaining_target/rate if rate else None
    likely_reduce=full_left is None or full_left>max(0,left-3600)
    precision=label_precision(args.runs) if args.midpoint else {}
    save(output()/"result.json",dict(time=time.isoformat(),clock=bounds,runs=runs,midpoint=args.midpoint,
          remaining_s=left,nominal_confirmation_s=formal,nominal_all_s=full_left,
          training_likely_reduced=likely_reduce,precision=precision,snapshot_s=perf_counter()-started))
    parts=["# RANK-1 FULL 生产中期记录" if args.midpoint else "# RANK-1 FULL 生产记录","",
           f"上海时间 {time:%Y-%m-%d %H:%M:%S}。距离八小时硬截止剩余 {left/3600:.2f} 小时。","",
           "| 作业 | 已结菜单 | 接纳训练标签 | 接纳开发标签 | 普通 FULL | 精英 FULL | Boss FULL | 技术尝试 | 30 分钟吞吐 |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name,r in runs.items():
        parts.append(f"| {name} | {r['settled']}/{r['total_tasks']} | "
                     f"{sum(v for k,v in r['role_labels'].items() if k.startswith('train'))} | "
                     f"{r['role_labels'].get('dev',0)} | {r['tiers']['N']} | {r['tiers']['E']} | {r['tiers']['Boss']} | "
                     f"{r['counts']['technical']} | {r['windows']['30']['per_second']:.2f}/秒 |")
    for name,r in runs.items():
        parts.extend(("",f"## {name}","","| 房型 | 原生收集服务秒 | 独立证明服务秒 | 短报价证明数 |",
                       "| --- | ---: | ---: | ---: |"))
        for tier in ("N","E","Boss"):
            v=r["by_room"][tier]
            parts.append(f"| {tier} | {v['native_s']:.2f} | {v['proof_s']:.2f} | {int(v['short_verified'])} |")
    if formal is not None:
        parts.extend(("",f"按最近 30 分钟的生产速度，40,960 场独立确认名义约需 {formal/3600:.2f} 小时。"
                          "该外推包含当前房型和构筑阶段组合，实际确认时间还取决于困难战斗和工作器负载。"))
        parts.append(f"全部原目标的剩余生产名义需 {full_left/3600:.2f} 小时。"
                     +("预计压缩追加训练，优先保留完整确认和后续验证。" if likely_reduce
                       else "当前投影可容纳原目标，按主生产结束后的实测速度复查。"))
    if precision.get("menus"):
        parts.extend(("","## 独立折观察", "",
                     f"截至快照有 {precision['menus']} 个完整开发菜单。其中 "
                     f"{precision['zero_boss_menus']} 个菜单的两个 Boss 折四个候选均未获胜。",
                     "候选差 RMSE 以首四键或全十六键同另一折 K16 比较，互换两折后合并。",
                     "","| 房型 | K4 对另折 K16 | K16 对另折 K16 |","| --- | ---: | ---: |"))
        for name in ("N","E","Boss"):
            parts.append(f"| {name} | {precision['rmse'][name+'/K4']:.2f} HP | {precision['rmse'][name+'/K16']:.2f} HP |")
    (output()/"progress.md").write_text("\n".join(parts)+"\n",encoding="utf8")
    print("inventory",[(k,v["settled"],v["counts"]["FULL"],round(v["rate"],2)) for k,v in runs.items()],
          "remaining_hours",left/3600,"nominal_confirmation_hours",formal/3600 if formal else None,flush=True)


if __name__=="__main__":
    main()
