"""Snapshot the pre-confirmation evidence at the scheduled 150-minute checkpoint."""
from datetime import datetime
import sys

from capacity_study import ARM_ORDER,OUT,POINTS,REPO,cutoff,read,save

DEST=REPO/"docs/m1-rep-17-capacity-1-midterm.md"


def optional(path,default):
    return read(path) if path.is_file() else default


def observe_snapshot():
    now=datetime.now().astimezone()
    latest={}
    all_curves={}
    for a in ARM_ORDER:
        n=optional(OUT/"latest"/f"{a}.json",{})
        points=optional(OUT/"curves"/f"{a}.json",[])
        points=[p for p in points if p["step"]<=n.get("updates",0)]
        trained=sum(r["block_s"] for r in points)
        reached=points[-1]["step"] if points else 0
        latest[a]=dict(committed=n.get("updates",0),curve_through=reached,last_deploy=max(
            (s for s in POINTS if (OUT/"points"/a/f"{s:06}.json").is_file()),default=None),
            updates_per_s=reached/trained if trained>0 else None,training_s=trained,
            last_loss=None if not points else points[-1])
        all_curves[a]=points
    points=[int(x.stem) for x in (OUT/"common").glob("*.json")]
    preds={}
    for p in (OUT/"prediction").glob("*/*.json"):
        preds.setdefault(p.parent.name,{})[p.stem]=read(p)
    native={}
    for path in (OUT/"development-battle"/"screen").glob("*/*.json"):
        native.setdefault(path.parent.name,{})[path.stem]=read(path)
    raw_condition={tag:optional(OUT/f"condition-{tag}-progress.json",{}) for tag in ("base","extension")}
    public_condition={tag:{k:v for k,v in d.items() if k not in ("files","failures")} for tag,d in raw_condition.items()}
    telemetry=optional(OUT/"control-resources.json",[])
    errors=[read(path) for path in (OUT/"failures").glob("*.json")]
    return dict(at=now.isoformat(),arms=latest,common=max(points,default=0),curves=all_curves,
                prediction=preds,native=native,condition=public_condition,telemetry=telemetry,trainer_failures=errors,
                latest_bound=int(now.timestamp()))


def lines(snapshot):
    s=snapshot
    def fmt(x, digits=2):
        return f"{x:.{digits}f}" if x is not None else "—"
    def minutes(x):
        return fmt(x/60,1)
    title=["# REP-17-CAPACITY-1 · 150 分钟中期研究报告","",
           f"生成时间 {s['at']}。最近四臂共同剂量为 **{s['common']:,} 步**。训练进度按已原子提交的恢复点统计，已提交的开发结果按其实际对应剂量引用。最终独立能力结果留待模型身份冻结。",
           "","## A. 四臂训练进度","",
           "| 模型 | 已完成更新 | 实际更新/s | 累计训练分钟 | 最近正式部署点 |",
           "| --- | ---: | ---: | ---: | ---: |"]
    for a,v in s["arms"].items():
        title.append(f"| {a} | {v['committed']:,} | {fmt(v['updates_per_s'])} | {minutes(v['training_s'])} | {v['last_deploy']} |")
    report=title+["","## B. 同剂量学习曲线","",
        "绝对、六对差与近分差均为 HP RMSE。开发集使用单次历史物理结算。组均值、中心化和 N 是原 HP²。",
        "","| 剂量 | 模型 | 训练探针 | 开发绝对 | 开发六对差 | 开发近分差 | 选择收益 HP | G 均值 / 中心化 / N |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    matched=[]
    for k,matrix in sorted(s["prediction"].items()):
        if not k.isdigit() or not all(a in matrix for a in ARM_ORDER):
            continue
        n=int(k)
        matched.append(n)
        for a in ARM_ORDER:
            q=matrix[a]["results"]["existing"]["all"]
            curve=next((b for b in s["curves"][a] if b["step"]==n),None)
            d=curve["diagnostics"][-1] if curve else {}
            parts=" / ".join(fmt(d.get(k)) for k in ("G_mean_MSE","G_center_MSE","N_MSE"))
            report.append(f"| {n:,} | {a} | {fmt(d.get('panel_rmse_HP'))} | {fmt(q['absolute_rmse'])} | {fmt(q['six_pair_rmse'])} | {fmt(q['near_rmse'])} | {fmt(q['pick_gain_HP'],3)} | {parts} |")
    report.extend(["","冻结快照包含全部已提交训练诊断和既有 191/1,024 组预测曲线。 [逐点数据](../experiments/m1-rep-17-capacity-1/first/midterm-data.json.gz) · [曲线](../experiments/m1-rep-17-capacity-1/first/midterm-curves.png)",
                   "","## C. 优化机制","",
                   "| 模型 | 最新裁剪率 | 初期裁剪率 | 最后一次诊断单步 RMS HP | 累计变更 RMS HP |",
                   "| --- | ---: | ---: | ---: | ---: |"])
    for a,points in s["curves"].items():
        if not points:
            continue
        end=points[-1]
        diag=end["diagnostics"][-1]
        report.append(f"| {a} | {end['clip_rate']:.1%} | {points[0]['clip_rate']:.1%} | {fmt(diag['single_update_HP'],4)} | {fmt(diag['cumulative_HP'])} |")
    for a,points in s["curves"].items():
        if not points or a=="W40":
            continue
        mods=points[-1]["diagnostics"][-1]["after_repr"]
        detail="、".join(f"{k} {fmt(v['duplicate_representation_rms'],4)}" for k,v in mods.items())
        report.append(f"\n{a} 复制通道差 RMS 为 {detail}。")
        if a=="W160-DEPTH":
            residual="、".join(f"{k} {fmt(v['residual_rms'],4)}" for k,v in mods.items())
            report.append(f"四条残差输出 RMS 为 {residual}。")
    problems=s["trainer_failures"]
    report.append(f"\n截至快照，训练失败收据 {len(problems)} 份。" +
                  ("需要先排查失败对应的原子块。" if problems else "已提交块包含有限梯度与有限预测。"))
    report.extend(["","## D. 历史开发实战","",
                   "| 剂量 | 模型 | Hard HP | Elite HP | Boss HP | 普通 HP | Hard 救回/新增死亡 | Hard 耗药/场 | Hard 实跑场/s | 原生合法核验 |",
                   "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
    for step,matrix in sorted(s["native"].items()):
        for a,b in matrix.items():
            h,o=(b["entries"][k] for k in ("Hard","Natural"))
            if "Hard" not in h["vs_JB"] or "Ordinary" not in o["vs_JB"]:
                continue
            v=h["vs_JB"]["Hard"]
            out=v["outcome"]
            proof=[k["proof"] for k in (h,o)]
            report.append(f"| {int(step):,} | {a} | {fmt(v['mean'],3)} | {fmt(h['vs_JB']['Elite']['mean'],3)} | {fmt(h['vs_JB']['Boss']['mean'],3)} | {fmt(o['vs_JB']['Ordinary']['mean'],3)} | {out.get('rescued',0)}/{out.get('new_deaths',0)} | {fmt(v['potion'],3)} | {fmt(proof[0]['battles_s'])} | {sum(k['verified'] for k in proof)}/{sum(k['attempted'] for k in proof)}，非法 {sum(k['stats']['invalid'] for k in proof)} |")
    report.extend(["","## E. 设备性能与剩余工时",""])
    for target in (65536,131072):
        if all(x["updates_per_s"] for x in s["arms"].values()):
            remaining=sum(max(0,target-x["committed"])/x["updates_per_s"] for x in s["arms"].values())
            full=sum(target/x["updates_per_s"] for x in s["arms"].values())
            report.append(f"- 四臂各 {target:,} 步，按累计真实吞吐折算全剂量纯更新 {full/3600:.2f} 小时，还需约 {remaining/3600:.2f} 小时。")
    info=s["condition"]["base"]
    verified=info.get("slots",{}).get("verified",0)
    if verified:
        rate=verified/info["wall_s"]
        report.append(f"- 条件基础批已有 {info['roots']} 根、{verified:,} 条独立核验。当前整机约 {rate:.2f} 条/s，基础 65,536 槽位约 {65536/rate/3600:.2f} 小时，统一追加同量约 {65536/rate/3600:.2f} 小时。")
        extra=s["condition"]["extension"]
        if extra.get("slots",{}).get("verified"):
            n=extra["slots"]["verified"]
            report.append(f"- 统一追加已有 {extra['roots']} 根、{n:,} 条独立核验，实测 {extra['wall_s']/3600:.2f} 小时。基础与追加合计 {verified+n:,} 条。")
    else:
        report.append("- 当下尚无完整条件标签波次落盘，预算沿用 CAPACITY-0 的核验吞吐。")
    if s["telemetry"]:
        mem=[x["gpus"][0]["used_mb"] for x in s["telemetry"] if x.get("gpus")]
        ram=[x["ram_mb"] for x in s["telemetry"] if x.get("ram_mb") is not None]
        if mem and ram:
            report.append(f"- 阶段整机采样显存峰值 {max(mem):.0f} MiB，最低可用 RAM {min(ram):.0f} MiB。")
    remain=(cutoff("eval_stop")-s["latest_bound"])/3600
    report.extend([f"- 评测停止分配线前剩余 {remain:.2f} 小时。独立实战预留约 1 小时，归档回收另预留 15 分钟。条件追加按实际计时与保留窗口决定。",
                   "","## F. 中期研究判断",""])
    if matched:
        m=max(matched)
        d=s["prediction"][f"{m:06}"]
        metric=lambda a:d[a]["results"]["existing"]["all"]["six_pair_rmse"]
        base=metric("W40")
        report.append(f"最近共同预测点 {m:,} 步四臂的六对差 RMSE 依次为 {', '.join(fmt(metric(a),3) for a in ARM_ORDER)} HP。W160 相对 W40 的差为 {metric('W160')-base:+.3f} HP，W160-DEPTH 相对 W160 的差为 {metric('W160-DEPTH')-metric('W160'):+.3f} HP。单标签开发曲线和已用历史实战只形成先导证据。")
    full_screens=[(step,matrix) for step,matrix in s["native"].items() if all(a in matrix for a in ARM_ORDER)]
    if full_screens:
        step,last=max(full_screens)
        qualified=[]
        for a, v in last.items():
            h,n=v["entries"]["Hard"],v["entries"]["Natural"]
            gain=h["vs_JB"]["Hard"]
            ord_gain=n["vs_JB"]["Ordinary"]["mean"]
            out=gain["outcome"]
            if gain["mean"]>0 and ord_gain>=-.25 and out.get("rescued",0)>=out.get("new_deaths",0):
                if all(x["proof"]["attempted"]==x["proof"]["verified"] for x in (h,n)):
                    qualified.append(a)
        names=", ".join(qualified) if qualified else "零臂"
        report.append(f"\n最新完整开发实战点 {int(step):,} 步满足 Hard、死亡及普通三项开发门槛的为 {names}。此阶段保留全部训练臂，并用同一冻结规则比较后续点。")
    report.extend(["","后续仍按固定剂量让四臂达到 131,072 步，并保留 65,536 步学习率切换。现阶段继续使用统一 B。大模型的容量结论需结合较长剂量和低噪声、独立战斗双证据。当前报告用于观察，正式权重由冻结开发规则选定。",
                   "","优先保证匹配训练和独立实战，再按已锁规则决定同根标签追加。研究预算保留了正式档位和安全归档时段。若后续出现会威胁共同剂量的恢复或性能异常，将单独报告。"])
    return "\n".join(report).rstrip()+"\n"


def main():
    target=OUT/"midterm-data.json.gz"
    if target.is_file() and DEST.is_file():
        print("Midterm snapshot already exists",flush=True)
        return
    snapshot=optional(target,None) or observe_snapshot()
    if not target.exists():
        save(target,snapshot)
    temp=DEST.with_suffix(".writing")
    temp.write_text(lines(snapshot),encoding="utf8")
    temp.replace(DEST)
    picture(snapshot,OUT/"midterm-curves.png")
    print("Midterm captured",snapshot["at"],snapshot["common"],flush=True)


def picture(snapshot,destination):
    sys.path.append(str(REPO/"engine/TemporalNight"))
    from figures import picture as render
    arm_order=ARM_ORDER
    curves=snapshot["curves"]
    predictions=snapshot["prediction"]
    cap=max((c["step"] for points in curves.values() for c in points),default=0)
    if not cap:
        return
    steps=sorted({0,cap,*[k for k in POINTS if 8192<=k<cap]})
    train=[(a,[(c["step"],c["diagnostics"][-1]["panel_rmse_HP"]) for c in curves[a]]) for a in arm_order]
    condition=[("Training probe absolute RMSE (HP)  |  Optimizer step",steps,train)]
    for field,heading in (("absolute_rmse","Development absolute RMSE (HP)"),
                          ("six_pair_rmse","Development six-pair RMSE (HP)"),
                          ("near_rmse","Development nearest-runner-up delta RMSE (HP)"),
                          ("pick_gain_HP","Development fixed-menu selected gain (HP)")):
        condition.append((heading+"  |  Optimizer step",steps,
             [(a,[(int(k),m[a]["results"]["existing"]["all"][field]) for k,m in predictions.items()
                   if k.isdigit() and a in m]) for a in arm_order]))
    render("CAPACITY-1  |  150-minute matched checkpoint snapshot",condition,destination)


if __name__=="__main__":
    main()
