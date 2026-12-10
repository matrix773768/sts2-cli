"""Render the settled RANK-1 chapter from signed production and evaluation ledgers."""
from collections import Counter
from datetime import datetime

from r1_entry import BASE, HERE, LOCAL, REPO, ROOT, clock as active_clock, pin, read, save
from r1_progress import run_inventory
from r1_recovery import DIRECTORY, INTERRUPTED

DOC = REPO/"docs/m1-rep-23-rank-1-results.md"
ROOMS=("N","E","Boss")
AREAS={"Overgrowth":"密林","Underdocks":"暗港","HIVE":"Hive"}
WHY={"eligible":"通过研究准入","development_boss_harm":"开发两折显示 Boss 能力明确下降",
     "confirmation_boss_harm":"独立确认显示 Boss 能力明确下降",
     "too_few_real_changes":"保守规则的有效改选少于两处",
     "incomplete_confirmation":"完整的独立确认受预算或技术未决限制",
     "engineering_smoke":"自然开局工程验收存在技术未决",
     "time_left_for_safe_archive":"剩余时间优先完成归档和工作器安全回收",
     "no complete confirmation menu":"独立确认没有已接纳的完整菜单"}


def artifact(name):
    path=ROOT/name/"result.json"
    return read(path) if path.is_file() else None


def format_gains(stats):
    point,bounds=(stats[k] for k in ("mean","ci"))
    values=[]
    for i,(x,(lo,hi)) in enumerate(zip(point,bounds,strict=True)):
        scale=100 if i==4 else 1
        values.append(f"{x*scale:+.2f} [{lo*scale:+.2f}, {hi*scale:+.2f}]")
    return values


def inventory(lines,campaign):
    train,dev,confirm=(artifact(x) for x in ("train-packed-v1","dev-packed-v1","confirm-packed-v1"))
    pilot=artifact("pilot-v2")
    lines.extend(["## 原生库存与用时","",
                  "计入以下训练库存的原样历史数据为 1,022 个菜单和 32,704 场标准化 FULL。"
                  "新增证据使用 Native-CRN 和固定剂量，每一接受的条件含四个独立原生结算。",""])
    if train:
        doses=", ".join(f"{k} 共 {v} 个菜单" for k,v in sorted(train["menu_doses"].items()))
        lines.extend([f"训练共 {train['valid']} 个菜单、{train['distinct_ancestors']} 个祖先。"
                      f"普通／精英／Boss 每候选键数分布为 {doses}。"
                      f"三个房型计入训练的候选场数分别为 {', '.join(str(4*x) for x in train['verified_conditions'])}。",""])
    for name,entry in (("开发",dev),("独立确认",confirm)):
        if entry:
            battles="／".join(str(4*k) for k in entry["verified_conditions"])
            lines.extend([f"{name}接纳 {entry['valid']}/{entry['expected']} 个菜单，涉及 "
                          f"{entry['distinct_ancestors']} 个祖先，普通／精英／Boss 分别为 {battles} 场 FULL。",""])
    mid=artifact("midpoint-v1") or artifact("midpoint-backup-v1")
    if mid and mid.get("precision",{}).get("menus"):
        t=mid["precision"]
        lines.extend([f"中期 {t['menus']} 个已完开发菜单的 K4 对独立 K16 候选差 RMSE 为 "
            f"{t['rmse']['N/K4']:.2f}／{t['rmse']['E/K4']:.2f}／{t['rmse']['Boss/K4']:.2f} HP。"
            f"用 K16 后为 {t['rmse']['N/K16']:.2f}／{t['rmse']['E/K16']:.2f}／{t['rmse']['Boss/K16']:.2f} HP。"
            f"同批中 {t['zero_boss_menus']} 个菜单四个候选均无 Boss 击破样本。",""])
    lines.extend(["| 生产窗口 | 整菜单完成 | 物理 FULL | 技术尝试 | 墙钟分钟 | CPU 小时 |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"])
    names=("production-v1","dev-reserves-v1","production-round2-v1",INTERRUPTED,
           "production-round3-resumed-v1","production-round3-reserves-v1",
           "confirm-v1","confirm-reserves-v1")
    service={k:Counter() for k in ROOMS}
    total=0
    for name in names:
        if not (ROOT/name/"config.json").is_file():
            continue
        r=run_inventory(name)
        total+=r["counts"]["FULL"]
        cpu=f"{r['job_cpu']/3600:.2f}" if r["job_cpu"] is not None else "缺失收据"
        lines.append(f"| {name} | {r['settled']}/{r['total_tasks']} | {r['counts']['FULL']} | "
                     f"{r['counts']['technical']} | {r['wall_s']/60:.1f} | {cpu} |")
        for tier,v in r["by_room"].items():
            service[tier].update(v)
        for tier in ROOMS:
            service[tier]["FULL"]+=r["tiers"][tier]
    if pilot:
        lines.extend(["",f"另外保留先导的 {sum(x['retained'] for x in pilot['accepted'])} 场可复用 FULL。"
                     f"表中主窗口完成 {total} 场物理 FULL，包括随后被整个技术块替换的已证明候选。"])
    if total:
        lines.extend(["","| 房型 | 每场收集服务秒 | 每场独立证明服务秒 | 短报价证明合计 |",
                      "| --- | ---: | ---: | ---: |"])
        for t,s in service.items():
            if s["FULL"]:
                lines.append(f"| {t} | {s['native_s']/s['FULL']:.3f} | {s['proof_s']/s['FULL']:.3f} | {int(s['short_verified'])} |")
        lines.extend(["","收集和证明服务秒按工作器累加。整批吞吐包含入口恢复、排队、压缩及回收。"])
    decision=campaign.get("planned_round2",campaign.get("train2"))
    if decision is not None:
        lines.extend(["",f"时间预算下准许的第二轮追加规模为 {decision} 个菜单。"
                      "使用的实际剂量以训练紧凑库存为准。正式确认保留优先级。"])
    breadth=artifact("breadth-native-v1")
    if breadth:
        valid=[r for r in breadth["accepted"] if r["valid"]]
        number=sum(r["retained"] for r in valid)
        lines.extend(["",f"主要研究流程后，剩余窗口生产了 {len(valid)} 个祖先独立的额外构筑菜单，"
            f"共 {number} 场 FULL。每房型剂量为普通 K8、精英 K8、Boss K4。"
            "作为额外构筑覆盖单独归档，封存权重与独立确认面板沿用各自原库存。"])
    lines.append("")


def evaluation(lines):
    model=artifact("weights-v1")
    primary=artifact("confirm-eval-v1")
    dev=artifact("dev-eval-v1")
    had_confirm=primary is not None
    lines.extend(["## 能力比较与独立兑现",""])
    if not model:
        lines.extend(["模型封存作业尚无完整结果。训练库存及未决工作的原始证据已保留。",""])
        return None
    chosen=model["chosen"]
    lines.extend([f"两臂最终均训练 {model['steps']} 步。使用同一优化器、采样顺序和参数容量。"
                  f"开发封存 {chosen['arm']} 第 {chosen['step']} 步。"
                  f"开发时保守改选 {chosen['hybrid']['changes']} 处，综合兑现 {chosen['hybrid']['m']:+.2f} HP。",""])
    if not primary:
        if dev:
            primary=dev
        else:
            lines.append("带标签的能力比较作业尚无完整结果。")
            return model
    source="独立确认" if had_confirm else "开发"
    acts=primary["models"]
    lines.extend([f"以下为{source}的 {primary['count']} 个完整菜单。HP 为实际终局 HP，概率变化以百分点报告。"
                  "兑现区间按祖先以及房内共同键重采样。","",
                  "| 模型 | 普通差值 RMSE | 精英差值 RMSE | 综合差值 RMSE | Boss HP 差值 RMSE | Boss 概率差值 RMSE | Boss Brier |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for name,e in acts.items():
        z=e["prediction"]["all"]
        a,b,m,bb,pp=z["relative"]
        lines.append(f"| {name} | {a:.2f} | {b:.2f} | {m:.2f} | {bb:.2f} | {100*pp:.2f} pp | {z['boss_brier']:.3f} |")
    lines.extend(["","| 模型和选择 | 改选 | 普通 HP | 精英 HP | 综合 HP | Boss HP | Boss 胜率 pp |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for arm in ("Absolute","Joint"):
        for mode in ("pure","hybrid"):
            stats=acts[arm]["decisions"][mode]["all"]
            repr_mode="纯模型" if mode=="pure" else "保守接管"
            values=" | ".join(format_gains(stats["gains"]))
            lines.append(f"| {arm} {repr_mode} | {stats['changes']} | {values} |")
    focus=primary["frozen_selection"]
    frozen=focus["summary"]
    gap=primary["matched_final"]["hybrid"]["gains"]
    low,high=gap["ci"][2]
    lines.extend(["",f"同剂量收尾时，Joint 相对 Absolute 的保守接管综合兑现为 "
                  f"{gap['mean'][2]:+.2f} HP，区间 {low:+.2f} 至 {high:+.2f}。"
                  f"开发封存臂在{source}改选 {frozen['changes']} 处，"
                  f"综合实际误选代价为 {frozen['crossfit_regret']['mean'][2]:+.2f} HP，"
                  "用另一折评价由独立折选出的参照候选。"])
    if frozen["changed_gain"]:
        g=frozen["changed_gain"]
        lines.append(f"改选子集综合兑现 {g[2]:+.2f} HP，Boss HP {g[3]:+.2f}，Boss 胜率 {100*g[4]:+.2f} 个百分点。")
    early=primary["early_boss_zero"]
    lines.append(f"第一幕早期 {early['menus']} 个菜单中，{early['all_candidates_zero']} 个菜单的四候选在两折 Boss 均未获胜。"
                 "这些记录提供已采条件的零击破证据，候选方向由独立折的可分辨差异判断。")
    lines.extend(["",f"### {source}的区域和构筑覆盖","",
                  "| 分层 | 菜单数 | 综合差值 RMSE | 明确方向正确率 | 保守改选 | 保守综合兑现 |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"])
    arm=acts[focus["arm"]]
    for k,z in arm["prediction"].items():
        if not k.startswith(("region/","stage/","defense_op/","deck/")):
            continue
        name=k.split("/",1)[1]
        name=AREAS.get(name,name)
        d=arm["decisions"]["hybrid"][k]
        correct=f"{100*z['direction'][2]:.1f}%" if z["direction"][2] is not None else "样本不足"
        lines.append(f"| {k.split('/')[0]} {name} | {z['menus']} | {z['relative'][2]:.2f} HP | {correct} | "
                     f"{d['changes']} | {d['gains']['mean'][2]:+.2f} HP |")
    lines.extend(["","同一面板上原 RANK-0 Absolute 和 Delta 的纯选择综合兑现分别为 "
                  f"{primary['continuity']['Absolute']['selection']['gains']['mean'][2]:+.2f}、"
                  f"{primary['continuity']['Delta']['selection']['gains']['mean'][2]:+.2f} HP。"
                  "共同面板消除了验证样本差异，标签剂量、能力读出和训练目标仍共同变化。","",
                  "| 每房型键数 | 原生首选折间一致率 | 独立兑现 HP | 独立候选差 RMSE HP |",
                  "| ---: | ---: | ---: | ---: |"])
    for r in primary["stability"]["overall"]:
        lines.append(f"| {r['k']} | {100*r['agreement']:.1f}% | {r['gain']:+.2f} | {r['pair_rmse']:.2f} |")
    lines.append("")
    return model


def natural(lines,campaign):
    result=artifact("natural-v1") or artifact("natural-recovered-v1")
    lines.extend(["## 前两幕自然验证",""])
    if not result:
        reason=campaign.get("reason",campaign.get("error","待结算"))
        lines.extend([f"512 个新共同开局未形成正式对照。{WHY.get(reason,reason)}。"
                      "研究结果以已冻结的能力评价及实际改选证据为限。",""])
        return
    m=result["metrics"]
    count=result["completed"]
    lines.extend([f"计划 {result['planned']} 对，接纳 {count} 对 FULL 自然开局。"
                  f"技术未决和未结算共同开局共 {result['planned']-count} 对。","",
                  "| 指标 | Old | Hybrid | 配对变化 |","| --- | ---: | ---: | ---: |"])
    metrics={"clear_act1":"第一幕通过率","clear_act2":"两幕综合通过率","ordinary_loss":"普通累计战损",
             "elite_loss":"精英累计战损","deck":"终止卡组规模","camp_rest":"营火休息",
             "camp_upgrades":"营火升级","active_potions":"主动耗药","defense_picks":"防御牌选取",
             "changed_card_choices":"每局改选次数"}
    for k,name in metrics.items():
        if k not in m:
            continue
        r=m[k]
        d=r["difference"]
        s=100 if k.startswith("clear_act") else 1
        unit="%" if s==100 else ""
        diff=f"{s*(r['hybrid']-r['old']):+.2f}"
        if isinstance(d,dict) and d.get("ci"):
            diff+=f" [{s*d['ci'][0]:+.2f}, {s*d['ci'][1]:+.2f}]"
        lines.append(f"| {name} | {r['old']*s:.2f}{unit} | {r['hybrid']*s:.2f}{unit} | {diff} |")
    lines.extend(["","| Boss 抵达后击破 | Old | Hybrid |","| --- | ---: | ---: |"])
    for act,row in result["boss_conversion"].items():
        natural_old,natural_new=(row[k] for k in ("Old","Relative"))
        lines.append(f"| 第 {act} 幕 | {natural_old['wins']}/{natural_old['reached']} | "
                     f"{natural_new['wins']}/{natural_new['reached']} |")
    if m.get("card_contract/admitted",{}).get("hybrid",0):
        rate=m["changed_card_choices"]["hybrid"]/m["card_contract/admitted"]["hybrid"]
        lines.extend(["",f"在自然开局被接管规则实际审查的卡奖中，改选率 {100*rate:.2f}%。"])
    lines.append("")


def resources(status,original,restarted):
    intake_file=ROOT/DIRECTORY/"recovery.json"
    intake=read(intake_file)
    start=datetime.fromisoformat(restarted["started"])
    interrupted=datetime.fromisoformat(intake["last_durable"])
    beginning=datetime.fromisoformat(original["started"])
    settled=datetime.fromisoformat(status["time"])
    before,after=[],[]
    for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        for path in sorted((folder/"jobs").glob("*.json")):
            receipt=read(path)
            assert receipt["active_after"]==0
            entry=dict(job=folder.name,exit=receipt["exit"],receipt=pin(path),active_after=0,
                       cpu_s=receipt["cpu"],wall_s=receipt["stop"]-receipt["start"])
            (before if receipt["start"]<start.timestamp() else after).append(entry)
    inventories={p.name:run_inventory(p.name) for p in sorted(ROOT.iterdir())
                 if (p/"config.json").is_file() and (p/"progress").is_dir()}
    new_prod=[x for k,x in inventories.items()
              if k.startswith(("production-round3-resumed","production-round3-reserves","confirm-"))]
    pre=sum(x["cpu_s"] for x in before)
    post=sum(x["cpu_s"] for x in after)
    restored=intake["restored_battles"]
    elapsed_pre=(interrupted-beginning).total_seconds()
    elapsed_post=(settled-start).total_seconds()
    original_prod=[inventories[name] for name in ("production-v1","production-round2-v1",INTERRUPTED)]
    pilot=read(ROOT/"pilot-v2/result.json")["accepted"]
    original_full=sum(x["counts"]["FULL"] for x in original_prod)+sum(x["counts"]["FULL"] for x in pilot)
    original_kept=sum(sum(x["role_labels"].values()) for x in original_prod)+sum(x["retained"] for x in pilot)
    assert (original_kept,original_full)==(139072,139074)
    newly_full=sum(x["counts"]["FULL"] for x in new_prod)
    newly_kept=sum(sum(x["role_labels"].values()) for x in new_prod)
    result=dict(before=dict(study_wall_s=elapsed_pre,accepted_native_full=original_kept,
                            physical_logged_native_full=original_full,
                            known_job_cpu_s=pre,job_cpu_missing=[INTERRUPTED],receipts=before),
                after=dict(study_wall_s=elapsed_post,accepted_native_full=newly_kept,physical_logged_native_full=newly_full,
                           known_job_cpu_s=post,receipts=after),
                total=dict(study_wall_s=elapsed_pre+elapsed_post,accepted_native_full=original_kept+newly_kept,
                           physical_logged_native_full=original_full+newly_full,known_job_cpu_s=pre+post),
                restart_pause_s=(start-interrupted).total_seconds(),budget_seconds=restarted["budget_seconds"],
                intake=pin(intake_file),restored_menus=len(intake["accepted"]),restored_FULL=restored,
                job_receipt_status="missing_at_restart",recovery_process_check=intake["process_check"],
                recorded_at=datetime.now(LOCAL).isoformat())
    save(HERE/"resource-ledger.json",result)
    return result


def main():
    state_path=ROOT/"resume-state.json"
    status=read(state_path if state_path.is_file() else ROOT/"campaign.json")
    clock=read(ROOT/"clock.json")
    assert status["status"] in ("research_complete","unresolved_confirmation","with_unresolved_stage")
    start=datetime.fromisoformat(clock["started"])
    end=datetime.fromisoformat(status["time"])
    resume=active_clock() if state_path.is_file() else None
    ledger=resources(status,clock,resume) if resume else None
    duration=(ledger["total"]["study_wall_s"] if ledger else (end-start).total_seconds())/3600
    lines=["# REP-23-RANK-1 研究结果","",f"基点 `{BASE}`。上海时间 {start:%Y-%m-%d %H:%M:%S} "
           f"启动，主研究流程于 {end:%H:%M:%S} 结束，墙钟 {duration:.2f} 小时。"
           "正式身份为 B-XL@32000、REP-5、B2-NBC。"
           " [合同](m1-rep-23-rank-1-contract.md) · [架构](m1-rep-23-rank-1-architecture.md) · "
           "[复现与归档](../experiments/m1-rep-23-rank-1/README.md)",""]
    if ledger:
        lines.extend(["## 重启前后资源账本","",
            "| 阶段 | 研究墙钟小时 | 接纳原生 FULL | 日志中实际完成 FULL | 已知 Job CPU 小时 |",
            "| --- | ---: | ---: | ---: | ---: |"])
        for key,label in (("before","重启前"),("after","恢复后"),("total","累计")):
            entry=ledger[key]
            lines.append(f"| {label} | {entry['study_wall_s']/3600:.3f} | {entry['accepted_native_full']} | "
                         f"{entry['physical_logged_native_full']} | {entry['known_job_cpu_s']/3600:.2f} |")
        lines.extend(["",f"停机间隔 {ledger['restart_pause_s']/3600:.2f} 小时从研究墙钟扣除。墙钟计到主实验作业结束。"
            "表内原生标签覆盖训练追加及开发和独立确认。自然开局另以配对局数报告。"
            "第三轮中断前的 Job 退出收据及 CPU 工时缺失，累计 CPU 是有收据窗口的下界。"
            f"恢复清单接纳 {ledger['restored_menus']} 个完整菜单、{ledger['restored_FULL']:,} 场 FULL，"
            "提供逐分片指纹、逐菜单收据、冻结条件键复核和重启后进程检查。"
            " [资源账本](../experiments/m1-rep-23-rank-1/resource-ledger.json)",""])
    inventory(lines,status)
    evaluation(lines)
    natural(lines,status)
    DOC.write_text("\n".join(lines).rstrip()+"\n",encoding="utf8")
    print(DOC,flush=True)


if __name__=="__main__":
    main()
