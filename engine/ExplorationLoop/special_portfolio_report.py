"""Render the matched comparison and seal its external evidence."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from math import sqrt
from time import time

import numpy as np

from loop_archive import job_stats, refs_in
from scale_portfolio_stats import Design
from special_portfolio_paths import DOSES, ENCOUNTERS, HERE, JB, OUT, RAW, REPO, checked, cutoff, pin, read, save

ARMS = ("General", "Specialist-12")
CONTRACT = "m1-rep-15-portfolio-4a-contract.md"
RESULT = "m1-rep-15-portfolio-4a-results.md"


def get(name):
    p = OUT / (name+".json")
    return read(p) if p.is_file() else {}


def gain(p):
    v = p.get("gain",p)
    if isinstance(v,dict):
        m,ci = v.get("mean"),v.get("ci95")
    else:
        m,ci = v,p.get("ci95")
    if m is None:
        return "—"
    return f"{m:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else f"{m:+.3f}"


def training(p, coverage):
    stats=p["training"]
    def pooled(k,n):
        return sqrt(sum(stats[e][k]**2*n(e) for e in ENCOUNTERS)/sum(n(e) for e in ENCOUNTERS))
    return (pooled("C_RMSE",lambda e:stats[e]["C_count"]),
            pooled("CC_RMSE",lambda e:coverage[e]["groups"]),
            pooled("N_RMSE",lambda e:stats[e]["N_count"]))


def direct_menu(a,b):
    one = a["development"]["rows"]
    two = b["development"]["rows"]
    assert [r["id"] for r in one] == [r["id"] for r in two]
    values = np.asarray([r["targets"] for r in one],dtype=float)
    i = np.arange(len(one))
    basic, spec = (np.asarray([r["choice"] for r in side]) for side in (one,two))
    x,y = values[i,basic],values[i,spec]
    return dict(gain=Design(one).summary((y-x).mean(axis=1)),changed=int((basic!=spec).sum()),
                rescue=int(((y>0)&(x==0)).sum()), added=int(((y==0)&(x>0)).sum()))


def cell(p):
    if not p:
        return "—"
    return f"{p['loss']:.3f} / {gain(p)}"


def plot(fit,battle,coverage):
    from PIL import Image, ImageDraw
    import loop1_plot as p

    p.COLORS = {"General":"#2857ad","Specialist-12":"#117f69","Direct":"#a45426"}
    img = Image.new("RGB",(1540,455),p.BG)
    draw = ImageDraw.Draw(img)
    draw.text((49,24),"PORTFOLIO-4A matched value learning",fill=p.INK,font=p.TITLE)
    draw.text((49,62),"The same J-B-O96 labels, batches, and presentations in both arms.",fill=p.INK,font=p.BODY)
    for i,(name,color) in enumerate(p.COLORS.items()):
        x=1015+i*163
        draw.line((x,48,x+16,48),fill=color,width=3)
        draw.text((x+22,48),name,anchor="lm",fill=p.INK,font=p.BODY)
    tr={arm:[] for arm in ARMS}
    dv={arm:[(0,fit["baseline"]["summary"]["CC_RMSE"])] for arm in ARMS}
    for entry in fit["doses"]:
        d=int(entry)
        point=get(f"dose-{d:02}")
        for arm in ARMS:
            tr[arm].append((d,training(point[arm],coverage)[1]))
            dv[arm].append((d,point[arm]["development"]["summary"]["CC_RMSE"]))
    p.panel(draw,(86,129,497,369),[(arm,tr[arm],[],[]) for arm in ARMS],"Training C-pair error","Presentations per root","RMSE (HP)")
    p.panel(draw,(584,129,995,369),[(arm,dv[arm],[],[]) for arm in ARMS],"48 held-out C-pair roots","Presentations per root","RMSE (HP)")
    rows=sorted((int(d),q["Hard"]) for d,q in battle.get("direct",{}).get("screen",{}).items())
    if rows:
        series=[("Direct",[(d,q["gain"]) for d,q in rows],[q["ci95"][0] for _,q in rows],[q["ci95"][1] for _,q in rows])]
        p.panel(draw,(1087,129,1498,369),series,"Specialist minus General · Hard 256","Presentations per root","HP saved",zero=0.)
    path=OUT/"learning-curves.png"
    img.save(path)
    return path


def render(jobs, nassets):
    audit = get("data-audit")
    fit = get("fit-index")
    battle = get("battle-evaluation")
    wall = (time()-cutoff("start"))/60
    report = ["# REP-15-PORTFOLIO-4A · 十二遭遇独立专项价值学习", "",
              "General 与 Specialist-12 在相同的冻结 J-B-O96 标签和同一批次顺序上训练。专项组合按原生遭遇标识加载对应专家。普通战斗共用冻结 J-B。",
              "", "## 语料审计", ""]
    cover = audit.get("coverage",{})
    if cover:
        total = Counter()
        for c in cover.values():
            total.update({k:n for k,n in c.items() if isinstance(n,int)})
        report.extend([f"从 PORTFOLIO-3-NIGHT 的原归档重取 {total['groups']:,} 个匹配 G 根、"
                       f"{total['G_nonterminal_candidates']:,} 个非终局候选 C，共核对 {total['verified_G_trials']:,} 条原生证明。"
                       f"N 选中 {total['selected_N_tracks']:,} 条已核验条件轨迹，{total['N_tracks_with_C']:,} 条有合格 C。"
                       f"选键对应轨迹不可用 {total['selected_N_unavailable']:,} 次。CPU 审计及缓存 {audit['elapsed']/60:.1f} 分钟。",
                       "",
                       "| 原生遭遇 | 已审计独立入口 | G 根 | G 非终局 C | N 入口 / 轨迹 | N 唯一 C/入口合计 | N MC 标签 | N 平均终局 HP / 死亡标签 |",
                       "|---|---:|---:|---:|---:|---:|---:|---:|"])
        for e,c in cover.items():
            label=c.get("N_HP",{})
            report.append(f"| {e} | {c['worlds']} | {c['groups']} | {c['G_nonterminal_candidates']} | "
                          f"{c['natural_entries']} / {c['N_tracks_with_C']} | {c['N_distinct_C_per_entry']} | "
                          f"{c['N_C_MC_occurrences']} | {label.get('mean',0):.2f} / {label.get('zeros',0)} |")
        report.extend(["", f"去除同入口已被 G 监督的重复状态 {total['N_duplicate_of_G']:,} 条，"
                       f"去除同一轨迹重复状态 {total['N_repeat_in_trajectory']:,} 条。"
                       "不同轨迹间同一公开状态的单次真实 MC 标签仍保留，采样权重按入口分配。"
                       "未用轨迹、原生证明、32 键及标签分布见审计账本。"])
    else:
        report.append("当前没有通过完整审计的匹配缓存。")
    report.extend(["", "## 相同目标的拟合、选路与共享梯度", ""])
    if fit:
        b = fit["baseline"]["summary"]
        report.extend([f"固定 3A 开发集为 48 个来源互斥的根，按遭遇等权。冻结初始网络的 C RMSE 为 "
                       f"{b['C_RMSE']:.3f} HP，CC RMSE 为 {b['CC_RMSE']:.3f} HP。"
                       f"匹配学习及诊断用 {fit['device'].upper()} FP32，耗时 {fit['elapsed']/60:.2f} 分钟。",
                       "", "| 剂量 | 模型 | 训练 G/CC/N RMSE | 开发 C/CC RMSE | 近分方向 | 相对原 anchor 改选 | 固定菜单兑现减损 [95%] |",
                       "|---:|---|---:|---:|---:|---:|---:|"])
        comparisons=[]
        max_dev=0.
        flips=0
        for dose in fit["doses"]:
            p=get(f"dose-{int(dose):02}")
            for arm in ARMS:
                q=p[arm]["development"]
                m=q["summary"]
                tr=" / ".join(f"{v:.3f}" for v in training(p[arm],cover))
                report.append(f"| {dose} | {arm} | {tr} | {m['C_RMSE']:.3f} / {m['CC_RMSE']:.3f} | "
                              f"{m['near_sign']}/{m['near_n']} | {m['changed']} | {gain(m['held_gain'])} |")
                max_dev=max(max_dev,q["cpu_gpu"]["max_abs_hp"])
                flips+=q["cpu_gpu"]["selection_diff"]
            comparisons.append((dose,direct_menu(*(p[a] for a in ARMS))))
        report.extend(["", "| 剂量 | 专项相对共享改选根 | 专项直接复评减损 [95%] | 救回/新增 |",
                       "|---:|---:|---:|---:|"])
        for dose,m in comparisons:
            report.append(f"| {dose} | {m['changed']} | {gain(m['gain'])} | {m['rescue']}/{m['added']} |")
        point = get(f"dose-{int(fit['doses'][-1]):02}")
        updates=Counter()
        clipped=Counter()
        peak=Counter()
        g=n=0
        for arm in ARMS:
            for ep in point[arm]["curve"]:
                for e,c in ep["encounters"].items():
                    clipped[arm]+=c["clipped"]
                    peak[arm]=max(peak[arm],c["max_grad"])
                    if arm=="General":
                        updates[e]+=c["updates"]
                        g+=c["groups"]
                        n+=c["natural"]
        report.extend(["",f"两臂各执行 {sum(updates.values()):,} 次更新，G/N 呈现分别 {g:,}/{n:,} 次。"
                       f"单个专家各自完成 {min(updates.values())} 至 {max(updates.values())} 个更新。"
                       f"General 和 Specialist-12 的裁剪次数为 {clipped[ARMS[0]]}/{clipped[ARMS[1]]}，"
                       f"最大裁剪前梯度范数为 {peak[ARMS[0]]:.3f}/{peak[ARMS[1]]:.3f}。"
                       f"逐菜单 CPU 与训练设备评分最大差 {max_dev:.3g} HP，选路差 {flips} 次，实战采用 CPU。",
                       "", "| 遭遇 | 专家更新 | General 训练 CC | 专家训练 CC | General 开发 CC | 专家开发 CC |",
                       "|---|---:|---:|---:|---:|---:|"])
        for e in ENCOUNTERS:
            a,b=(point[k] for k in ARMS)
            vals=[a["training"][e]["CC_RMSE"],b["training"][e]["CC_RMSE"],
                  a["development"]["encounters"][e]["CC_RMSE"],b["development"]["encounters"][e]["CC_RMSE"]]
            report.append(f"| {e} | {updates[e]} | " + " | ".join(f"{v:.3f}" for v in vals)+" |")
        for dose,p in fit["interference"].items():
            report.extend(["",f"剂量 {dose} 的同坐标梯度中，{p['negative_pairs']}/{p['trials']} 对余弦为负，"
                           f"平均余弦 {p['mean_cosine']:+.3f}。单遭遇克隆更新使其他遭遇损失上升 "
                           f"{p['cross_harm']}/132 次。每组只有四个固定根，结果仅为训练干扰探针。"])
    else:
        report.append("尚无完整的匹配学习诊断。")
    report.extend(["", "## 原生开发实战", ""])
    if battle.get("screen"):
        report.extend(["| 剂量 | General 对 J-B | 专家对 J-B | 专家对 General |",
                       "|---:|---:|---:|---:|"])
        for d in DOSES:
            p=[battle["screen"].get(a,{}).get(str(d),{}).get("metrics",{}).get("Hard",{}) for a in ARMS]
            diff=battle["direct"]["screen"].get(str(d),{}).get("Hard",{})
            report.append(f"| {d} | {gain(p[0])} | {gain(p[1])} | {gain(diff)} |")
    points=battle.get("choice",{})
    full=battle.get("full",{})
    if points:
        report.extend(["", "冻结选点规则产生的 best/latest 为 " + "，".join(
            f"{a} {p['best']}/{p['latest']}" for a,p in points.items())+"，剂量 0 对应冻结 J-B。"])
    if full:
        report.extend(["", "| 检查点 | 样本 | Hard | Elite | Boss | 十二遭遇等权 | 胜率 | 死亡 | 救回/新增 | 药水/场 | 动作带改选 |",
                       "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for key,p in full.items():
            if not isinstance(p,dict):
                report.append(f"| {key} | 冻结基线 | — | — | — | — | — | — | — | — | — |")
                continue
            section=p.get("metrics",{})
            k=section.get("Hard",{})
            if not k:
                continue
            c=k["counts"]
            row=[cell(section.get(e,{})) for e in ("Hard","Elite","Boss","equal_encounter")]
            report.append(f"| {key}/{p['policy']['dose']} | {p['verified']}/{p['expected']} | " +" | ".join(row)+
                          f" | {100*k['win']:.2f}% | {c['dead']} | {c['rescue']}/{c['added']} | {k['potions']:.3f} | {c['changed']} |")
        report.extend(["", "战损栏为绝对值 / 相对冻结 J-B 的配对减损及来源世界聚类 95% 区间。Hard 按精英和 Boss 等权。"])
    both=battle.get("direct",{}).get("full",{})
    if both:
        report.extend(["", "| 指标 | General 损失 / 减损 | 专家损失 / 减损 | 专家对 General latest | 专家对 General best | latest 救回/新增 |",
                       "|---|---:|---:|---:|---:|---:|"])
        a,b=(full.get(f"{arm}-latest",{}) for arm in ARMS)
        for e in ("Hard","Elite","Boss","equal_encounter",*ENCOUNTERS):
            c=both.get("latest",{}).get(e,{})
            d=both.get("best",{}).get(e,{})
            k=c.get("counts")
            death=f"{k['rescue']}/{k['added']}" if k else "—"
            report.append(f"| {e} | {cell(a.get('metrics',{}).get(e,{}))} | {cell(b.get('metrics',{}).get(e,{}))} | {gain(c)} | {gain(d)} | {death} |")
        report.extend(["", "逐遭遇区间为探索性未调整区间，单个正点估计不能支持普遍专项化。"])
    extra=battle.get("extra",{})
    if extra:
        report.extend(["", f"预留新入口追加验证配额为每遭遇 {audit['extra_quota']} 场。"])
        for key,p in extra.items():
            q=p.get("metrics",{}).get("Hard",{})
            report.append(f"- {key} 独立核验 {p['verified']}/{p['expected']}，Hard 对冻结 J-B 减损 {gain(q)}。")
        q=battle.get("direct",{}).get("extra",{}).get("latest",{}).get("Hard",{})
        report.append(f"- 新入口专项对共享直接减损 {gain(q)} HP/场。")
    report.extend(["", "## 部署成本、异常与回收", ""])
    native=get("native-initial-parity")
    if native:
        report.append(f"初始化通过 {len(native)} 种遭遇的原生评分、合法菜单、动作带和独立重放逐项对照。")
    restore=get("resume-check")
    if restore:
        report.append(f"CPU 已恢复 {sum(map(len,restore['arms'].values()))} 个末点优化器，恢复权重与各自部署权重逐值一致。")
    if full:
        weights=[]
        for arm in ARMS:
            row=full.get(f"{arm}-latest",{})
            if isinstance(row,dict) and row.get("policy"):
                refs=row["policy"]["weights"]
                weights.append(f"{arm} {sum(r['bytes'] for r in refs.values())/2**20:.2f} MiB")
        if weights:
            report.extend(["", "末点 CPU 部署权重的外置文件总量为 " + "，".join(weights)+"。"
                           "战斗中只使用一份模型。每个工作器按需读取并缓存部署张量，后续权重切换计入实测成本。", ""])
        report.extend(["| 检查点 | 场/秒 | 前向 ms/场 | 实际权重切换/均值 ms | 首读次数/均值 ms | 部署/查询 | 延迟终局/机会 | 最长连续延迟 / 动作带 |",
                       "|---|---:|---:|---:|---:|---:|---:|---:|"])
        for key,z in full.items():
            if not isinstance(z,dict):
                continue
            c=z["timing"]
            d=z.get("metrics",{}).get("Hard",{}).get("counts",{})
            count=max(1,z["verified"])
            switching=c.get("weight_switches",0)
            cold=c.get("checkpoint_loads",0)
            report.append(f"| {key} | {z['verified']/max(z['elapsed'],0.001):.2f} | {c.get('c_forward_ns',0)/1e6/count:.3f} | "
                          f"{switching} / {c.get('weight_switch_ns',0)/1e6/max(switching,1):.3f} | "
                          f"{cold} / {c.get('checkpoint_load_ns',0)/1e6/max(cold,1):.3f} | {d.get('deploy',0)}/{d.get('queries',0)} | "
                          f"{z['deferrals']}/{z['opportunities']} | {z['maximum_streak']} / {z['max_actions']} |")
    stopped=battle.get("stopped",{})
    if stopped:
        report.append("停止的研究臂与原生失败证据见账本。专项失败按原专家版本保留。")
    elif full:
        report.append("完整复核中没有未决、原生重放失败或触发连续拒绝确定终局停止线的记录。")
    if any(j["module"]=="special_portfolio_fit" and j["exit"]!=0 for j in jobs.values()):
        report.extend(["", "首次训练试跑在 N 诊断尾批计数检查中停止，修正后从同一冻结初始化和采样带重跑了两个训练臂。首次收据仍随档案保留。"])
    report.extend(["", "## 研究判断", ""])
    if fit and both.get("latest"):
        latest=both["latest"]
        h=latest["Hard"]
        expert=full["Specialist-12-latest"]["metrics"]["Hard"]
        good=(h["ci95"][0]>0 and expert["ci95"][0]>0 and expert["counts"]["added"]<=expert["counts"]["rescue"])
        end=int(fit["doses"][-1])
        p=get(f"dose-{end:02}")
        train_a,train_b=(training(p[a],cover)[1] for a in ARMS)
        dev_a,dev_b=(p[a]["development"]["summary"]["CC_RMSE"] for a in ARMS)
        report.append(f"末点训练 CC RMSE 从共享 {train_a:.3f} 到专项 {train_b:.3f} HP。"
                      f"隔离 48 根由 {dev_a:.3f} 到 {dev_b:.3f} HP，真实 Hard 直接减损为 {gain(h)} HP/场。")
        extra_direct=battle.get("direct",{}).get("extra",{}).get("latest",{})
        favored=[e for e in ENCOUNTERS if latest[e]["gain"]>0 and extra_direct.get(e,{}).get("gain",0)>0]
        if favored:
            report.append("两个面板上专项对共享均为正点估计的遭遇为 " + "、".join(favored)+"。"
                          "追加面板每遭遇样本少，这些方向只作复核线索。")
            strongest=max(ENCOUNTERS,key=lambda e:latest[e]["gain"])
            if extra_direct[strongest]["gain"]<0:
                report.append(f"主面板点估计最高的 {strongest} 为 {gain(latest[strongest])} HP/场，"
                              f"新入口复核为 {gain(extra_direct[strongest])} HP/场，方向反转。")
        report.append("两项真实能力比较同时通过，建议在独立来源锁定下一阶段专项闭环合同。" if good else
                      "现有证据不足以支持十二专家独立闭环。正式部署继续使用冻结 J-B-O96。优先复核训练和隔离菜单之间的差距，以及有候选分歧的遭遇覆盖。")
    else:
        report.append("当前证据范围以完成的核验账本为准。")
    report.extend(["",f"累计 {wall:.2f} 分钟，归档 {nassets:,} 项外置指纹。"
                   f"Windows Job 工作器已回收 {len(jobs)} 组。",
                   "", "[合同](m1-rep-15-portfolio-4a-contract.md) · "
                   "[数据审计](../experiments/m1-rep-15-portfolio-4a/data-audit.json) · "
                   "[实战账本](../experiments/m1-rep-15-portfolio-4a/battle-evaluation.json) · "
                   "[恢复索引](../experiments/m1-rep-15-portfolio-4a/README.md) · "
                   "[归档](../experiments/m1-rep-15-portfolio-4a/archive.json)"])
    if fit:
        report.extend(["", "[学习及实战筛选曲线](../experiments/m1-rep-15-portfolio-4a/learning-curves.png)"])
    path=REPO/"docs"/RESULT
    path.write_bytes(("\n".join(report)+"\n").encode())
    return path


def sha(p):
    data=p.read_bytes()
    return sha256(data.replace(b"\r\n",b"\n") if p.suffix in (".md",".py",".json") else data).hexdigest()


def archive():
    jobs={f.name:read(f) for f in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(j["active_after"]==0 for j in jobs.values())
    ledger=[p for p in OUT.glob("*.json") if p.name not in ("archive.json","assets.json")]
    refs=refs_in(read(p) for p in ledger)
    for p in sorted(RAW.glob("*.log")):
        f=pin(p)
        refs[f["path"]]=f
    def verify(r):
        try:
            checked(r)
        except (OSError,ValueError) as e:
            return dict(ref=r,error=str(e))
        return None
    files=[refs[k] for k in sorted(refs)]
    errors=[]
    tested=0
    with ThreadPoolExecutor(8) as pool:
        for i in range(0,len(files),128):
            if time()+35>=cutoff("deadline"):
                break
            for e in pool.map(verify,files[i:i+128]):
                tested+=1
                if e:
                    errors.append(e)
    fit=get("fit-index")
    artifacts=[]
    if fit and fit["doses"]:
        artifacts.append(plot(fit,get("battle-evaluation"),get("data-audit")["coverage"]))
    result=render(jobs,tested-len(errors))
    manifest=OUT/"assets.json"
    save(manifest,dict(files=files,verified=tested-len(errors),unverified=len(files)-tested,errors=errors))
    save(OUT/"archive.json",dict(finished=datetime.now().astimezone().isoformat(), elapsed=time()-cutoff("start"),
         assets=len(files), rehashed=tested-len(errors), remaining=len(files)-tested, errors=errors, active=0,
         code={p.name:sha(p) for p in HERE.glob("special_portfolio_*.py")}, manifest=sha(manifest),
         docs={p.name:sha(p) for p in (REPO/"docs"/CONTRACT,result)},
         ledgers={p.name:sha(p) for p in ledger+artifacts+[OUT/"README.md"]},
         jobs={name:dict(sha256=sha(OUT/"jobs"/name),**job_stats(r)) for name,r in jobs.items()}))
    print("4A sealed",tested-len(errors),"/",len(files),"assets",len(jobs),"drained Jobs",flush=True)
    assert not errors


if __name__ == "__main__":
    archive()
