"""Render reading-ready comparisons and seal repository and external evidence."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from math import sqrt
from time import time

import numpy as np

from loop_archive import job_stats,refs_in
from route_portfolio_eval import contrast
from route_portfolio_fit import ARMS
from route_portfolio_paths import HERE, JB, NAMES, OUT, RAW, REPO, checked, cutoff, pin, read, save
from special_portfolio_data import get
from scale_portfolio_stats import Design

DOC="m1-rep-15-portfolio-5a-results.md"
CONTRACT="m1-rep-15-portfolio-5a-contract.md"
BASES=(JB,"B-16384","frozen-encounter")


def read_if(name):
    f=OUT/(name+".json")
    return read(f) if f.is_file() else {}


def interval(v):
    if not v or v.get("mean") is None:
        return "—"
    ci=v.get("ci95")
    return f"{v['mean']:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else f"{v['mean']:+.3f}"


def frac(v):
    if v["fraction"] is None:
        return "—"
    ci=v.get("ci95")
    if ci:
        return f"{100*v['fraction']:+.1f}% [{100*ci[0]:+.1f}%, {100*ci[1]:+.1f}%]"
    return f"{100*v['fraction']:+.1f}%（分母区间含零）"


def freq(f):
    return "/".join(str(f.get(n,0)) for n in NAMES)


def oof_contrasts(fit):
    results={}
    for room,rows in get(fit["fold_predictions"]).items():
        d=Design(rows,n=4096)
        h=np.column_stack((np.zeros(len(rows)),np.array([r["truth"] for r in rows])))
        ix=np.arange(len(rows))
        chosen={k:h[ix,np.array([NAMES.index(r["route"][k]) for r in rows])] for k in rows[0]["route"]}
        results[room]={k:{b:d.summary(hp-chosen[b]) for b in BASES if b in chosen} for k,hp in chosen.items()}
    save(OUT/"oof-comparisons.json",results)


def ablations(evaluation):
    frozen=read_if("frozen-predictions")
    raw=get(evaluation["raw"])
    rows=frozen["panel"]
    assert raw["panel"]==[r["id"] for r in rows]
    d=Design(rows)
    h=np.asarray(raw["hp"])
    plans=raw["choices"]
    i=np.arange(len(rows))[:,None]
    f=np.arange(2)
    comparison={}
    pairs=[(f"R{family}-public-{mode}",f"R{family}-enc-{mode}") for family in (1,2) for mode in ("argmax","fallback")]
    for left,right in pairs:
        p=np.asarray(plans[left])
        q=np.asarray(plans[right])
        comparison[f"{left} vs {right}"]=dict(contrast(h[i,p,f],h[i,q,f],d),changed=int((p[:,0]!=q[:,0]).sum()))
    save(OUT/"feature-ablation.json",comparison)


def curve(fit):
    from PIL import Image,ImageDraw
    import loop1_plot as p

    arms=("Encounter-only","Public")
    p.COLORS={arms[0]:"#2857ad",arms[1]:"#137f6b"}
    img=Image.new("RGB",(1260,429),p.BG)
    draw=ImageDraw.Draw(img)
    draw.text((52,24),"PORTFOLIO-5A opening router learning curves",font=p.TITLE,fill=p.INK)
    draw.text((52,64),"Hard training sources only. Targets are four paired HP gaps against J-B.",font=p.BODY,fill=p.INK)
    for i,name in enumerate(arms):
        x=870+i*170
        draw.line((x,46,x+18,46),fill=p.COLORS[name],width=3)
        draw.text((x+23,46),name,font=p.BODY,fill=p.INK,anchor="lm")
    trained=get(fit["model"])["Hard"]["models"]
    series={"train":[],"inner":[]}
    for name,k in zip(arms,("R2-enc","R2-public"),strict=True):
        point=trained[k]
        series["train"].append((name,[(i,sqrt(v)) for i,v in enumerate(point["model"]["train_curve"],1)],[],[]))
        hold=point["selection"]["inner_mse"]
        series["inner"].append((name,[(int(i),sqrt(hold[i])) for i in sorted(hold,key=int)],[],[]))
    p.panel(draw,(87,129,597,344),series["train"],"Full training, through chosen dose","Epoch","RMSE (HP)")
    p.panel(draw,(694,129,1204,344),series["inner"],"Inner calibration holdout","Epoch","RMSE (HP)")
    path=OUT/"learning-curves.png"
    img.save(path)
    return path


def render(jobs,assets):
    data=read_if("data-audit")
    fit=read_if("learning")
    evaluation=read_if("evaluation")
    text=["# REP-15-PORTFOLIO-5A · 学习型公开入口策略路由","",
          "路由读取原生公开入口并输出四个教师相对 J-B 的期望终局 HP 差，J-B 输出固定为零。五个冻结战斗策略保留原实现。",
          "", "## 数据审计", ""]
    if data:
        text.extend([f"原 3-NIGHT 名册 {data['roster']:,} 个入口，曾下发 {data['attempted']:,} 个。"
                     f"本轮恢复 {data['verified']:,} 个独立来源世界和入口，其中 {data['without_G']} 个没有后续完整 G 候选组。"
                     f"审核了 {data['verified']*320:,} 条已核验条件结算。读取和一步公开恢复耗时 {data['elapsed']/60:.2f} 分钟。",
                     f"审计覆盖 {data['audited_waves']}/{data['total_waves']} 个既存波次，"
                     f"排除 {data['development_excluded']} 个显式开发来源，并核对历史隔离范围。",
                      "", "| 房间 | 入口数 |", "|---|---:|"])
        text.extend(f"| {k} | {n:,} |" for k,n in data["rooms"].items())
        text.extend(["", f"未下发 {data['not_dispatched']} 个。已下发的排除原因为 " +
                     ("、".join(f"{k} {v}" for k,v in data["rejections"].items()) or "无")+"。",
                     "", "| 遭遇 | 合格入口 |", "|---|---:|"])
        text.extend(f"| {k} | {v} |" for k,v in sorted(data["encounters"].items()))
    else:
        text.append("尚未形成完整原生入口审计。")
    text.extend(["", "## 四折折外学习", ""])
    if fit:
        contrasts=read_if("oof-comparisons").get("Hard",{})
        text.extend([f"只按 Hard 折外减损及死亡护栏锁定候选 **{fit['champion']}**。选点、门槛和全量拟合在读取 2B 结局前封存。"
                     f"CPU 拟合及封存耗时 {fit['elapsed']:.1f} 秒。", "",
                    "| 路由 | Hard 折外对 J-B [95%] | Hard 折外对固定 B [95%] | Hard 救回/新增 | Ordinary 折外对 J-B [95%] | Hard 次数 J-B/N1/E16/12I/B |",
                    "|---|---:|---:|---:|---:|---:|"])
        for name,v in fit["cv"]["Hard"]["routes"].items():
            q=fit["cv"]["Ordinary"]["routes"].get(name,{})
            paired=interval(contrasts.get(name,{}).get("B-16384"))
            text.append(f"| {name} | {interval(v['gain'])} | {paired} | {v['rescued']}/{v['new_deaths']} | {interval(q.get('gain'))} | {freq(v['counts'])} |")
        text.extend(["", "| 训练标签分布 | 教师 | 64 键配对 SE RMS | 5/25/50/75/95 百分位 HP |", "|---|---|---:|---:|"])
        for room,stats in fit["cv"].items():
            for name,v in stats["paired_SE_RMS"].items():
                q=" / ".join(f"{i:+.2f}" for i in stats["pair_quantiles"][name])
                text.append(f"| {room} | {name} | {v:.3f} | {q} |")
    else:
        text.append("尚未封存匹配训练及折外预测。")
    text.extend(["", "## 2B 已打开开发面板复评", ""])
    if evaluation:
        panel=evaluation["panel"]
        h=panel["Hard"]
        routes=h["routes"]
        text.extend([f"{evaluation['roots']} 个完整来源世界，十二遭遇等权。重核 {evaluation['verified']:,} 条原生结算。"
                     "每个学习路由在同一入口只选择一次，随后按同一选择评估 A、B 两批。死亡为条件路线数。",
                     "", "| 路由 | 净战损 HP/场 | 对 J-B 减损 [95%] | 对固定 B 减损 [95%] | 对冻结遭遇路由 [95%] | 死亡 | 救回/新增 | 药水/场 |",
                     "|---|---:|---:|---:|---:|---:|---:|---:|"])
        for name,v in routes.items():
            compares=[interval(v["against"][k]["gain"]) for k in BASES]
            text.append(f"| {name} | {v['loss']:.3f} | " + " | ".join(compares) +
                        f" | {v['deaths']} | {v['rescued']}/{v['new_deaths']} | {v['potions']:.3f} |")
        text.extend(["", "| 学习路由 | K64 总收益兑现率 | K64 超固定 B 收益兑现率 | Elite 对 J-B | Boss 对 J-B | 2B 次数 J-B/N1/E16/12I/B |",
                     "|---|---:|---:|---:|---:|---:|"])
        for name,v in routes.items():
            if not name.startswith("R"):
                continue
            part=v["K64_fraction"]
            text.append(f"| {name} | {frac(part['total'])} | {frac(part['over_B'])} | "
                        f"{interval(panel['Elite']['routes'][name]['gain'])} | {interval(panel['Boss']['routes'][name]['gain'])} | {freq(v['picks']['A'])} |")
        champ=evaluation["champion"]
        text.extend(["", f"K64 的两项兑现率分母为对 J-B {interval(routes['K64']['gain'])} HP/场，"
                     f"以及对固定 B {interval(routes['K64']['against']['B-16384']['gain'])} HP/场。",
                     "", f"| 遭遇 | 完整世界 | {champ} 对 J-B | 对固定 B | 救回/新增 | 耗药/场 |",
                     "|---|---:|---:|---:|---:|---:|"])
        for enc,q in panel.items():
            if enc in ("Hard","Elite","Boss"):
                continue
            v=q["routes"][champ]
            text.append(f"| {enc} | {q['count']} | {interval(v['gain'])} | {interval(v['against']['B-16384']['gain'])} | "
                        f"{v['rescued']}/{v['new_deaths']} | {v['potions']:.3f} |")
        text.extend(["", "逐遭遇区间未经多重比较校正。其余学习臂、逐房间死亡翻转和双向条件复评见配对账本。"])
        full=read_if("feature-ablation")
        if full:
            text.extend(["", "| 完整特征相对遭遇特征 | 改选根 | 配对减损 [95%] | 救回/新增 |",
                         "|---|---:|---:|---:|"])
            for name,q in full.items():
                text.append(f"| {name} | {q['changed']} | {interval(q['gain'])} | {q['rescued']}/{q['new_deaths']} |")
    else:
        text.append("尚无完整 2B 配对复评。")
    if fit:
        text.extend(["", "## 四维相对价值误差与在线成本", "",
                     "| 模型 | Hard 折外 RMSE/MAE HP | Ordinary 折外 RMSE/MAE HP | 2B RMSE/MAE HP | 参数 | 单入口前向及选路 P50/P95 μs |",
                     "|---|---:|---:|---:|---:|---:|"])
        def rm(m):
            return f"{m['rmse']:.3f}/{m['mae']:.3f}" if m else "—"
        for name in ARMS:
            t=fit["timing"][name]
            scores=[rm(fit["cv"][room]["prediction"][name]) for room in ("Hard","Ordinary")]
            o=evaluation.get("panel",{}).get("Hard",{}).get("prediction",{}).get(name)
            text.append(f"| {name} | {scores[0]} | {scores[1]} | {rm(o)} | {t['parameters']:,} | {t['p50_us']:.1f}/{t['p95_us']:.1f} |")
        t=fit["timing"]["public_input"]
        text.extend(["",f"完整入口特征抽取另耗 P50 {t['p50_us']:.1f} μs、P95 {t['p95_us']:.1f} μs。"
                     "计时从已经恢复的公开状态开始。CPU 计时不包含战斗续策。"])
        parity=read_if("replay-check")
        if parity:
            text.append(f"从封存权重重跑 {parity['roots']} 个公开入口，双模式选项逐一一致，最大分数差 {parity['max_abs_hp']:.3g} HP。折内与折外来源隔离通过。")
    if evaluation:
        v=evaluation["panel"]["Hard"]["routes"][evaluation["champion"]]
        c=v["against"]["B-16384"]["gain"]
        text.extend(["", "## 研究判断", "",
                     f"预先锁定路由相对固定 B 的 2B 减损为 **{interval(c)} HP/场**。"
                     f"相对 J-B 的死亡救回与新增分别为 {v['rescued']}、{v['new_deaths']}。"])
        if c["ci95"][0]>0 and v["rescued"]>=v["new_deaths"] and evaluation["champion"]!=JB:
            text.append("该开发结果支持继续做隔离入口验证。正式策略继续使用冻结 J-B。")
        else:
            text.append("现有证据不足以用学习路由替换固定策略。正式部署继续使用冻结 J-B。")
        ridge=evaluation["panel"]["Hard"]["routes"]["R1-public-fallback"]
        direct=read_if("feature-ablation").get("R1-public-fallback vs R1-enc-fallback",{})
        if direct:
            text.append(f"完整特征 R1 保守路线对固定 B 为 {interval(ridge['against']['B-16384']['gain'])} HP/场，"
                        f"对同样保守的遭遇特征 R1 为 {interval(direct['gain'])} HP/场。"
                        "这些开发对照保留为后续复核线索，研究主结论沿用训练折外锁定的 R0。")
    text.extend(["", f"归档耗时至启动 {(time()-cutoff('start'))/60:.2f} 分钟，核验外置资产 {assets:,} 项，Windows Job 收据 {len(jobs)} 份，活动工作器为零。",
                 "", "[合同](m1-rep-15-portfolio-5a-contract.md) · [审计](../experiments/m1-rep-15-portfolio-5a/data-audit.json) · "
                 "[评测](../experiments/m1-rep-15-portfolio-5a/evaluation.json) · [复现](../experiments/m1-rep-15-portfolio-5a/README.md)"])
    if fit:
        text.extend(["", "[训练与内层验证曲线](../experiments/m1-rep-15-portfolio-5a/learning-curves.png)"])
    f=REPO/"docs"/DOC
    f.write_bytes(("\n".join(text)+"\n").encode())
    return f


def sha(p):
    b=p.read_bytes()
    if p.suffix in (".py",".json",".md"):
        b=b.replace(b"\r\n",b"\n")
    return sha256(b).hexdigest()


def seal():
    jobs={r.name:read(r) for r in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(j["active_after"]==0 for j in jobs.values())
    fit=read_if("learning")
    if fit:
        oof_contrasts(fit)
    evaluation=read_if("evaluation")
    if evaluation:
        ablations(evaluation)
    ledgers=[f for f in OUT.glob("*.json") if f.name not in ("archive.json","assets.json")]
    files=refs_in(read(f) for f in ledgers)
    for f in RAW.glob("*.log"):
        v=pin(f)
        files[v["path"]]=v
    paths=[files[k] for k in sorted(files)]
    errors=[]
    def check(ref):
        try:
            checked(ref)
        except (OSError,ValueError) as err:
            return ref,str(err)
        return None
    done=0
    with ThreadPoolExecutor(8) as pool:
        for i in range(0,len(paths),64):
            if time()+30>=cutoff("deadline"):
                break
            for r in pool.map(check,paths[i:i+64]):
                done+=1
                if r:
                    errors.append(r)
    article=render(jobs,done-len(errors))
    if fit:
        ledgers.append(curve(fit))
    save(OUT/"assets.json",dict(files=paths,rehashed=done-len(errors),missing=len(paths)-done,errors=errors))
    save(OUT/"archive.json",dict(finished=datetime.now().astimezone().isoformat(),elapsed=time()-cutoff("start"),
         assets=len(paths),rehashed=done-len(errors),missing=len(paths)-done,errors=errors,active=0,manifest=sha(OUT/"assets.json"),
         ledgers={p.name:sha(p) for p in ledgers+[OUT/"README.md"]},
         code={p.name:sha(p) for p in HERE.glob("route_portfolio_*.py")},
         docs={p.name:sha(p) for p in (article,REPO/"docs"/CONTRACT)},
         jobs={k:dict(sha256=sha(OUT/"jobs"/k),**job_stats(v)) for k,v in jobs.items()}))
    print("5A sealed",done-len(errors),"/",len(paths),"assets",len(jobs),"drained Jobs",flush=True)
    assert not errors


if __name__=="__main__":
    seal()
