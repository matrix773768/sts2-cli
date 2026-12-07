"""Render paired 5B evidence and seal the completed run."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from time import time

from loop_archive import job_stats,refs_in
from verify_portfolio_paths import ARMS, ENCOUNTERS, HERE, JB, OUT, R0, R1, RAW, REPO, checked, cutoff, pin, read, save
from verify_portfolio_stats import run_stats

RESULT="m1-rep-15-portfolio-5b-results.md"
CONTRACT="m1-rep-15-portfolio-5b-contract.md"


def get(name):
    p=OUT/(name+".json")
    return read(p) if p.is_file() else {}


def interval(p):
    if not p:
        return "—"
    x=p["mean"]
    ci=p.get("ci95")
    return f"{x:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else f"{x:+.3f}"


def fmt_ns(metrics,key,median=False):
    if key not in metrics:
        return "—"
    a=metrics[key]
    return f"{a['p50']/1e6:.3f}/{a['p95']/1e6:.3f}" if median else f"{a['sum']/1e9:.3f}"


def forest(panel):
    from PIL import Image,ImageDraw
    import loop1_plot as p

    selected=list(panel["contrasts"].items())
    image=Image.new("RGB",(1150,120+len(selected)*56),p.BG)
    d=ImageDraw.Draw(image)
    d.text((51,20),"PORTFOLIO-5B native battle comparisons",font=p.TITLE,fill=p.INK)
    d.text((51,60),f"{panel['n']:,} common entries. Equal encounter weights. World-clustered 95% intervals.",font=p.BODY,fill=p.INK)
    low=min(0.,*(x["gain"]["ci95"][0] for _,x in selected))-.12
    high=max(0.,*(x["gain"]["ci95"][1] for _,x in selected))+.12
    left,right,top,bottom=493,926,103,87+len(selected)*56
    pix=lambda v:left+(right-left)*(v-low)/(high-low)
    d.line((pix(0.),top-10,pix(0.),bottom),fill="#697787",width=1)
    for j,(name,value) in enumerate(selected):
        y=110+56*j
        result=value["gain"]
        m=result["mean"]
        a,b=result["ci95"]
        d.line((36,y+20,1113,y+20),fill=p.GRID)
        d.text((47,y),name,font=p.BODY,fill=p.INK,anchor="lm")
        color="#137f6b" if name.startswith(R0) else "#2857ad"
        d.line((pix(a),y,pix(b),y),fill=color,width=3)
        for x in (a,b):
            d.line((pix(x),y-4,pix(x),y+4),fill=color,width=2)
        d.ellipse((pix(m)-4,y-4,pix(m)+4,y+4),fill=color)
        d.text((949,y),f"{m:+.3f} [{a:+.3f}, {b:+.3f}]",font=p.BODY,fill=p.INK,anchor="lm")
    d.text((pix(0),bottom+10),"0",font=p.BODY,fill=p.INK,anchor="ma")
    d.text((right,bottom+10),"HP saved per battle",font=p.BODY,fill=p.INK,anchor="ra")
    dest=OUT/"paired-effects.png"
    image.save(dest)
    return dest


def render(a,book,jobs,assets):
    source=get("entrance-plan")
    proof=get("engineering-probe")
    lock=get("policy-lock")
    groups=a.get("panels",{})
    main=groups.get("Equal12",{})
    lines=["# REP-15-PORTFOLIO-5B · 独立原生战斗验证", "",
           "五条策略使用同一物理入口、独立原生执行及独立重放。R0 和 R1 先锁定所有公开入口选择，再启动主评测。",
           "", "## 覆盖、去重与结果", ""]
    if source:
        lines.append(f"从 {source['worlds']:,} 个隔离自然来源世界冻结 {source['count']:,} 个 Hard 入口，"
                     f"目标 {source['target']:,}。每个来源世界至多一次。已记录 {a.get('routed',0):,} 个公开入口路由。")
    if proof:
        lines.append(f"五位教师在 {proof['entrances']} 个已打开见证上完成 {proof['native_exact']} 次同动作与独立重放。"
                     f"两个路由各复现 5A 的 84 个封存选择，单入口 FP32 最大分数差 {lock['max_cpu_single_delta_hp']:.3g} HP。")
    exclusions=get("opening-exclusions")
    if exclusions:
        count=sum(r["choice"]["kind"]=="AddGeneratedToHand" and r["hand"]==0 for r in exclusions)
        lines.append(f"{len(exclusions)} 个入口单列，其中 {count} 个在初手揭晓前停在 AddGeneratedToHand。"
                     "原生选项及阶段已保留，冻结路由的入口准入按 5A 维持。")
    if main:
        discarded=a["quality"]["quality"]
        reasons={"no verified public routing":"未通过公开入口准入","battle not dispatched":"战斗未下发",
                 "incomplete native battle proof":"独立原生核验不完整"}
        lines.extend(["", f"共同配对完成 **{a['complete']:,} 场套**。{a['logical']:,} 个逻辑策略结果共需 "
                      f"{a['unique_complete']:,} 次唯一执行，节约 {a['logical']-a['unique_complete']:,} 次"
                      f"（{100*(1-a['unique_complete']/a['logical']):.1f}%）。"
                      f"本轮所有已执行物理战斗合计 {a['unique']:,} 次，独立重放通过 {a['verified']:,} 次。",
                      "缺口 " + ("、".join(f"{reasons[k]} {v}" for k,v in discarded.items()) if discarded else "为零")+"。",
                      "", "| 策略 | 绝对净战损 HP/场 | 对 J-B 减损 [95%] | 胜率 | 死亡 | 救回/新增 | 药水/场 |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        for name,m in main["policies"].items():
            z=main["contrasts"].get(f"{name} vs {JB}")
            flips=f"{z['rescue']}/{z['added']}" if z else "0/0"
            g=interval(z["gain"]) if z else "+0.000"
            lines.append(f"| {name} | {m['loss']:.3f} | {g} | {100*m['win']:.2f}% | {m['dead']} | {flips} | {m['potions']:.3f} |")
        lines.extend(["", "| 直接配对 | 减损 [95%] | 救回/新增 | +/−/持平 | 逐场差 P5/P50/P95 HP | 药水差 [95%] |",
                      "|---|---:|---:|---:|---:|---:|"])
        for name,q in main["contrasts"].items():
            quant="/".join(f"{q['quantiles'][i]:+.0f}" for i in (1,3,5))
            freq=f"{100*q['positive_rate']:.1f}%/{100*q['negative_rate']:.1f}%/{100*q['equal_rate']:.1f}%"
            lines.append(f"| {name} | {interval(q['gain'])} | {q['rescue']}/{q['added']} | {freq} | {quant} | {interval(q['potions'])} |")
        lines.extend(["", "| 分组 | 入口 | J-B 绝对净战损 | B 减损 [95%] | N1 减损 [95%] | R0 减损 [95%] | R1 减损 [95%] |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        for name in ("Hard","Elite","Boss",*ENCOUNTERS):
            if name not in groups:
                continue
            g=groups[name]
            row=[interval(g["contrasts"][f"{k} vs {JB}"]["gain"]) for k in ARMS[1:]]
            lines.append(f"| {name} | {g['n']} | {g['policies'][JB]['loss']:.3f} | " + " | ".join(row)+" |")
        lines.extend(["", "主口径十二遭遇等权，历史 Hard 按精英和 Boss 等权。逐遭遇使用探索性未校正区间。", "",
                      "| 路由 | 教师选择次数 |", "|---|---|"])
        for k in (R0,R1):
            distribution=" / ".join(f"{name} {v}" for name,v in sorted(main["policies"][k]["picks"].items()))
            lines.append(f"| {k} | {distribution} |")
    else:
        lines.append("尚未取得完整配对估计。")
    lines.extend(["", "## 终止性与成本", ""])
    if a.get("quality"):
        q=a["quality"]
        r=q["proof"]
        lines.append("物理结算状态合计 " + "、".join(f"{k} {v:,}" for k,v in sorted(r.items()))+"。")
        if q["failures"]:
            lines.append(f"独立原生或执行异常 {len(q['failures'])} 次，证据逐条保存。")
        lines.extend(["", "| 唯一物理教师 | 已核验 | 推迟/确定胜利机会 | 推迟后 HP 更高/更低/持平 | 最长连续推迟/无 HP 变化 C/动作 | 部署/查询 |",
                      "|---|---:|---:|---:|---:|---:|"])
        for name,t in sorted(q["terminal"].items()):
            effect="/".join(str(t.get("delayed_HP_"+k,0)) for k in ("up","down","equal"))
            lines.append(f"| {name} | {t['settled']:,} | {t['deferrals']}/{t['opportunities']} | {effect} | "
                         f"{t['max_streak']}/{t['max_no_hp']}/{t['max_actions']} | {t['deploy']}/{t['queries']} |")
        lines.extend(["", "延迟指标与当前确定胜利候选的可兑现 HP 比较，同一战斗可贡献多次机会。",
                      "", "| 入口阶段 | 公开恢复 P50/P95 ms | 特征 P50/P95 ms | 前向及选择 P50/P95 ms |",
                      "|---|---:|---:|---:|"])
        for k,z in q["route"].items():
            lines.append(f"| {k} | {fmt_ns(z,'open_ns',True)} | {fmt_ns(z,'feature_ns',True)} | {fmt_ns(z,'route_ns',True)} |")
        lines.extend(["", "| 教师 | 首载次数/均值 ms | 已驻留切换次数/均值 ms | 原生累计 worker 秒 |",
                      "|---|---:|---:|---:|"])
        for name,c in sorted(q["teacher_cost"].items()):
            first=int(c["weight_first_loads"]["sum"])
            switches=int(c["resident_switches"]["sum"])
            resident=max(1,switches)
            lines.append(f"| {name} | {first}/{c['weight_load_ns']['sum']/max(first,1)/1e6:.3f} | "
                         f"{switches}/{c['resident_switch_ns']['sum']/resident/1e6:.3f} | {c['play_s']['sum']:.2f} |")
    if book:
        battle_s=book["battle_elapsed"]
        lines.extend(["",f"整机实验墙钟为公开选择 {book['route_elapsed']:.2f} 秒、除重战斗加独立重放 {battle_s:.2f} 秒。"
                       f"后者按实际核验物理战斗计为 {a.get('verified',0)/max(.001,battle_s):.2f} 场/秒，"
                       f"工作器为 {book['workers']} 个。"])
    if a.get("benchmark"):
        lines.extend(["", "| 单策略实跑 | 正序/反序场/秒 | 核对场次 | 重复指纹异常 |",
                      "|---|---:|---:|---:|"])
        for name,qs in a["benchmark"].items():
            speeds="/".join(f"{m['rate']:.2f}" if not m["faults"] else "核验失败" for m in qs)
            lines.append(f"| {name} | {speeds} | {sum(x['count'] for x in qs)} | {sum(len(x['faults']) for x in qs)} |")
        lines.extend(["", "单策略实跑从物理前缀开始计时。路由包含入口恢复、一次推理和实际原生战斗。共享实验的除重节省单独计算。"])
        if book.get("warm_barrier"):
            lines.append(f"主测速开始前已逐一核对 {book['warm_barrier']['workers']} 个工作器的五教师预热回执。"
                         "未逐一确认预热的初次测速作为工程记录单独归档。")
    broken=[n for n,r in jobs.items() if r["exit"]]
    if broken:
        lines.extend(["", "首次工程探针发现旧参考二进制不返回公开审计字段。随后使用等语义的研究二进制采集公开状态，"
                       "旧参考二进制继续承担独立部署测速并核对结果。首次退出收据保留。"])
    if a.get("gates"):
        g=a["gates"]
        names={"hp":"主口径减损","no_added_death":"死亡护栏","potions":"耗药护栏","cost":"部署成本护栏","full_coverage":"最低覆盖"}
        lines.extend(["", "## 研究判断", "", "R0 的预定护栏结果为 " + "，".join(f"{label}{'通过' if g[k] else '未通过'}" for k,label in names.items())+"。"])
        if g["slowdown"] is not None:
            lines.append(f"R0 相对 J-B 的同机单策略每场墙钟变化为 {100*g['slowdown']:+.2f}%。")
        lines.append("本轮证据支持后续完整第一幕验证。" if g["first_act_research"] else "本轮护栏组合未达到后续完整第一幕验证准入。")
        lines.append("两条固定教师直接对照均支持路由额外收益。" if g["routing_over_fixed"] else
                     "两条固定教师直接对照尚未共同确认路由增益。固定教师继续作为后续完整跑局对照。")
        lines.append("R1 保留为探索性对照，正式部署继续使用冻结 J-B-O96。")
    lines.extend(["",f"从启动到报告 {((time()-cutoff('start'))/60):.2f} 分钟。外置文件核验 {assets:,} 项，Windows Job 回收收据 {len(jobs)} 份，活动工作器为零。",
                  "", "[冻结合同](m1-rep-15-portfolio-5b-contract.md) · [入口与原生账本](../experiments/m1-rep-15-portfolio-5b/README.md) · "
                  "[完整配对与成本](../experiments/m1-rep-15-portfolio-5b/analysis.json)"])
    if main:
        lines.extend(["", "[配对效应图](../experiments/m1-rep-15-portfolio-5b/paired-effects.png)"])
    dst=REPO/"docs"/RESULT
    dst.write_bytes(("\n".join(lines)+"\n").encode())
    return dst


def sha(path):
    b=path.read_bytes()
    if path.suffix in (".md",".json",".py"):
        b=b.replace(b"\r\n",b"\n")
    return sha256(b).hexdigest()


def run():
    jobs={p.name:read(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(r["active_after"]==0 for r in jobs.values())
    index=get("battle-index")
    result=run_stats(index) if index else {}
    ledgers=[p for p in OUT.glob("*.json") if p.name not in ("archive.json","assets.json")]
    refs=refs_in(read(p) for p in ledgers)
    for p in RAW.glob("*.log"):
        v=pin(p)
        refs[v["path"]]=v
    chosen=[refs[k] for k in sorted(refs)]
    def verify(ref):
        try:
            checked(ref)
        except (OSError,ValueError) as err:
            return dict(ref=ref,error=str(err))
        return None
    rehashed=0
    failures=[]
    with ThreadPoolExecutor(10) as ex:
        for i in range(0,len(chosen),96):
            if time()+35>=cutoff("deadline"):
                break
            for fault in ex.map(verify,chosen[i:i+96]):
                if fault:
                    failures.append(fault)
                else:
                    rehashed+=1
    article=render(result,index,jobs,rehashed)
    plots=[]
    if result.get("panels"):
        plots.append(forest(result["panels"]["Equal12"]))
    f=OUT/"assets.json"
    save(f,dict(files=chosen,rehashed=rehashed,errors=failures,remaining=len(chosen)-rehashed-len(failures)))
    save(OUT/"archive.json",dict(finished=datetime.now().astimezone().isoformat(),elapsed=time()-cutoff("start"),assets=len(chosen),
        rehashed=rehashed,errors=failures,remaining=len(chosen)-rehashed-len(failures),active=0,manifest=sha(f),
        ledgers={p.name:sha(p) for p in ledgers+plots+[OUT/"README.md"]},
        code={p.name:sha(p) for p in HERE.glob("verify_portfolio_*.py")}, docs={p.name:sha(p) for p in (article,REPO/"docs"/CONTRACT)},
        jobs={k:dict(sha256=sha(OUT/"jobs"/k),**job_stats(v)) for k,v in jobs.items()}))
    print("5B sealed",rehashed,"/",len(chosen),"assets",len(jobs),"drained Jobs",flush=True)
    assert not failures


if __name__=="__main__":
    run()
