"""Render and seal the PORTFOLIO-5C native Act-I run."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from gzip import decompress
from hashlib import sha256
from time import time

import orjson

from act_portfolio_paths import ARMS, CLOCK, HERE, JB, OUT, RAW, REPO, TEACHER_B, checked, cutoff, pin, read, save
from act_portfolio_stats import analyze
from loop_archive import job_stats, refs_in

RESULT="m1-rep-15-portfolio-5c-results.md"
CONTRACT="m1-rep-15-portfolio-5c-contract.md"


def pct(value):
    return f"{100*value:.2f}%"


def interval(x):
    if not x:
        return "—"
    a,b=x["ci95"]
    return f"{100*x['mean']:+.2f} [{100*a:+.2f}, {100*b:+.2f}]"


def table(lines,head,rows):
    lines.extend(["","| "+" | ".join(head)+" |","|"+"|".join("---" for _ in head)+"|"])
    for row in rows:
        lines.append("| "+" | ".join(str(x) for x in row)+" |")


def combos(a,b):
    return sorted(set(a)|set(b),key=lambda k:(-(a.get(k,0)+b.get(k,0)),str(k)))


def dist(d,key,field="mean"):
    v=d.get(key,{})
    return f"{v[field]:.3f}" if field in v else "—"


def forest(report):
    from PIL import Image, ImageDraw
    from loop1_plot import BG, BODY, GRID, HEAD, INK, TITLE

    rows=[(name,report["paired"][key]) for name,key in [
        ("Act I clear rate","clear"),("Boss reach rate","reached"),("Boss defeat / all starts","boss_win"),
        ("Boss defeat / both reached","both_reached_kill")] if report["paired"][key]]
    img=Image.new("RGB",(1130,130+52*len(rows)),BG)
    d=ImageDraw.Draw(img)
    d.text((42,24),"Act I paired outcomes",font=TITLE,fill=INK)
    d.text((43,64),f"B-Hard minus A  |  {report['assigned']:,} assigned common worlds  |  95% paired intervals",font=BODY,fill=INK)
    lo=min(0.,*(r["ci95"][0] for _,r in rows))-.002
    hi=max(0.,*(r["ci95"][1] for _,r in rows))+.002
    def x(t):
        return 390+460*(t-lo)/(hi-lo)
    d.line((x(0),95,x(0),86+52*len(rows)),fill="#81909d",width=1)
    for index,(name,z) in enumerate(rows):
        y=112+index*52
        a,b=z["ci95"]
        m=z["mean"]
        d.text((44,y),f"{name}  (n={z['n']:,})",font=BODY,fill=INK,anchor="lm")
        d.line((44,y+24,1082,y+24),fill=GRID)
        color="#127466" if index==0 else "#41649a"
        d.line((x(a),y,x(b),y),fill=color,width=3)
        for point in (a,b):
            d.line((x(point),y-5,x(point),y+5),fill=color,width=2)
        d.ellipse((x(m)-4,y-4,x(m)+4,y+4),fill=color)
        d.text((875,y),interval(z),font=HEAD if index==0 else BODY,fill=INK,anchor="lm")
    d.text((850,100+52*len(rows)),"Percentage points",font=BODY,fill=INK,anchor="ra")
    img.save(OUT/"paired-effects.png")


def render(r,pilot,policy,job,isolated):
    a,b=(r["arms"][k] for k in ARMS)
    pairs=r["paired"]
    c=pairs["clear"]
    checks=r["checks"]
    n=r["assigned"]
    label="满足预设升级证据，交由后续研究决策" if checks["recommend_upgrade"] else "保留 B-Hard 为研究候选，当前证据未达到升级条件"
    lines=["# REP-15-PORTFOLIO-5C · 完整第一幕配对验证","",
           f"**{label}。** B-Hard 的第一幕通过率为 {pct(b['pass_rate'])}，A 为 {pct(a['pass_rate'])}。"
           f"同一开局配对差为 **{interval(c)} 个百分点**。A 未通过但 B-Hard 通过 {c['gained']:,} 局，"
           f"反向 {c['lost']:,} 局，结果相同 {c['tied']:,} 局。","",
           f"冻结 {r['planned']:,} 个正式世界，分配 {n:,} 个共同开局、{2*n:,} 次整幕尝试。"
           f"两臂均通过独立原生核验的开局 {r['verified_pairs']:,} 个，其中双方均有真实结算 {r['settled_pairs']:,} 个。"
           "先导验收独立于正式样本。"
           "通过率以全部已分配开局为分母。按来源世界对配对差重采样 32,768 次，给出双侧百分位 95% 区间。","",
           "![开局配对效果](../experiments/m1-rep-15-portfolio-5c/paired-effects.png)","",
           "## 整幕通过、抵达与死亡"]
    table(lines,("指标","A","B-Hard","B-Hard − A · 百分点 [95%]"),[
        ("第一幕通过",f"{a['pass_count']:,}/{n:,} · {pct(a['pass_rate'])}",
         f"{b['pass_count']:,}/{n:,} · {pct(b['pass_rate'])}",interval(c)),
        ("抵达 Boss",f"{a['reached']:,}/{n:,} · {pct(a['reached_rate'])}",
         f"{b['reached']:,}/{n:,} · {pct(b['reached_rate'])}",interval(pairs["reached"])),
        ("击破 Boss（全部开局）",f"{a['boss_win']:,}/{n:,}",f"{b['boss_win']:,}/{n:,}",interval(pairs["boss_win"])),
        ("条件击破（各自抵达者）",f"{a['boss_win']:,}/{a['reached']:,} · {pct(a['boss_conditional'])}",
         f"{b['boss_win']:,}/{b['reached']:,} · {pct(b['boss_conditional'])}","各自实际抵达者"),
        ("条件击破（双方均抵达）","—","—",interval(pairs["both_reached_kill"])),
        ("原生真实死亡",a["status"].get("Death",0),b["status"].get("Death",0),"—")])
    x=pairs["both_reached_kill"]
    if x:
        lines.extend(["",f"双方抵达 Boss 的共同开局 {x['n']:,} 个，其中有 {x['gained']} 个仅 B-Hard 击破、{x['lost']} 个仅 A 击破。"
                      "这里比较双方在共同开局下实际到达的战斗。"])
    reach_flip=pairs["reached"]
    lines.extend(["",f"仅 B-Hard 抵达 Boss 的开局有 {reach_flip['gained']} 个，仅 A 抵达的有 {reach_flip['lost']} 个。"
                  f"B-Hard 在各自抵达者中的条件击破率变化为 {100*(b['boss_conditional']-a['boss_conditional']):+.2f} 个百分点。",
                  f"两臂的死亡楼层中位数分别为 {dist(a,'death_floor','p50')} 和 {dist(b,'death_floor','p50')}。"])
    table(lines,("全部尝试状态","A","B-Hard"),[
        (k,a["status"].get(k,0),b["status"].get(k,0)) for k in sorted(set(a["status"])|set(b["status"])|
            {"Death","Boss1Clear","ReplayFailure","ReplayPending","EngineeringFailure","SearchContractFailure","Truncated","PolicyNavigationLoop","Unfinished"})])
    for incident in r["anomalies"]:
        x,y=(incident["arms"][k] for k in ARMS)
        seed=incident["seed"]
        if x["status"]==y["status"]=="Truncated":
            loc=[f"第 {z['floor']} 层 {z['path'][-1][1]}" if z["path"] else "未知遭遇" for z in (x,y)]
            lines.extend(["",f"- 世界 `{seed}` 的两臂分别在 {loc[0]} 和 {loc[1]} 触及 "
                          f"{x['steps']:,}/{y['steps']:,} 步上限。未决动作带通过独立重放。"])
            if not x["native"]["deferrals"] and not y["native"]["deferrals"]:
                lines[-1]+="这两次尝试的完整候选账本均未记录推迟明确胜利。"
        elif x["status"]==y["status"]=="EngineeringFailure":
            lines.extend(["",f"- 世界 `{seed}` 的两臂原生收集器均退出，无结算与完整动作带。"
                          "现存 stderr 尾段显示同一 CeremonialBeast 公开边界，断言开头已被截去，无法定位具体字段。"])
        else:
            lines.extend(["",f"- 世界 `{seed}`，A {x['status']}，B-Hard {y['status']}。"])
    table(lines,("Boss 遭遇","A 抵达/击破","B-Hard 抵达/击破"),[
        (k,*(f"{m['boss_groups'].get(k,{}).get('reached',0):,}/{m['boss_groups'].get(k,{}).get('clears',0):,}" for m in (a,b)))
        for k in sorted(set(a["boss_groups"])|set(b["boss_groups"]))])
    table(lines,("死亡楼层","A","B-Hard"),[
        (k,a["death_floors"].get(k,0),b["death_floors"].get(k,0)) for k in sorted(set(a["death_floors"])|
            set(b["death_floors"]),key=int)])
    d=r["diagnostic"]
    e,f=a["death_encounters"],b["death_encounters"]
    plus,minus=d["rescued_from"],d["lost_at"]
    table(lines,("死亡遭遇","A 死亡","B-Hard 死亡","A 死亡且 B-Hard 通过","B-Hard 死亡且 A 通过"),
          [(k,e.get(k,0),f.get(k,0),plus.get(k,0),minus.get(k,0)) for k in combos(e,f)])
    paths=d["path_coverage"]
    lines.extend(["","## 路线、房间战损与资源","",
                  f"共同核验开局中，战斗遭遇及楼层序列分歧 {paths.get('divergent_encounter_sequence',0):,} 局，"
                  f"相同序列 {paths.get('same_encounter_sequence',0):,} 局，完整物理动作带相同 "
                  f"{paths.get('same_complete_native_tape',0):,} 局。"
                  f"其中 {paths.get('different_while_both_continued',0):,} 局在双方仍有战斗时出现不同遭遇或楼层，"
                  f"{paths.get('one_path_ended',0):,} 局分歧来自一条战斗序列提前结束。后续房间统计描述各臂实际经历的战斗分布，"
                  "同一开局并不保证后续战斗来自同一入口。"])
    rooms=sorted(set(a["rooms"])|set(b["rooms"]))
    def room(m,k):
        q=m["rooms"].get(k)
        if not q:
            return ("0","—","0")
        return f"{q['battles']:,}",f"{q['loss']/q['battles']:.3f}",f"{q['potions']:,}"
    table(lines,("房间","A 战斗数","A 净战损 HP/场","A 耗药","B-Hard 战斗数","B-Hard 净战损 HP/场","B-Hard 耗药"),
          [(k,*room(a,k),*room(b,k)) for k in rooms])
    table(lines,("每局均值（已核验）","A","B-Hard"),[(label,dist(a,key),dist(b,key)) for key,label in
          [("loss","累计净战损 HP"),("gross_loss","各战正战损之和 HP"),("potions","实际耗药"),("combat_potions","战斗耗药"),
           ("outside_potions","局外耗药"),("boss_entry_hp","抵达 Boss 时 HP（各自抵达者）")]])
    table(lines,("通过时资源均值","A","B-Hard","双方通过的 B-Hard − A"),[
        (label,dist(a["clear_resources"],key),dist(b["clear_resources"],key),dist(d["common_clear_delta"],key))
        for key,label in [("hp","剩余 HP"),("max_hp","最大 HP"),("deck","牌组张数"),("upgraded","升级牌数"),
                          ("relics","遗物数"),("gold","金币"),("potions","持有药水")]])
    lines.extend(["","净战损按每场入口 HP 减实际结算 HP，保留真实胜利治疗。"
                  "掉血与药水由独立动作带核验，局外用药单列。通关资源来自同一原生结算的最终库存。","",
                  "## 原生验收与终止性","",
                  f"逐动作和评分验收覆盖 {pilot['battles']} 个战斗见证，包括 {pilot['pre_hand']} 个初手前原生选择。"
                  f"先导 {pilot['whole_attempts']} 次独立整幕尝试均通过原生重放，其中 {pilot['full_reference']} 局 A 与旧二进制完全复现。"
                  f"正式独立重放通过 {a['verified']+b['verified']:,} 次，重放错误 {a['proof_errors']+b['proof_errors']:,} 次。"])
    table(lines,("原生观测","A","B-Hard"),[(label,a["termination"].get(key,0),b["termination"].get(key,0))
         for key,label in [("queries","O96 查询"),("score_calls","C 评分请求"),("deployed","完整候选实际部署"),("transitions","搜索原生转移"),
                          ("invalid_searches","搜索非法计数"),("opportunities","已有明确胜利候选的可部署菜单"),
                          ("delays","有明确胜利候选时选非终局 C"),("delayed_worlds","发生终局推迟的局"),
                          ("max_consecutive","单战最长连续推迟"),("longest_delayed_fight","单战最多推迟菜单"),
                          ("longest_fight","最长战斗动作数"),("pending_open","初手前原生选择战斗"),
                          ("reward_projection_fallbacks","原有局外选牌投影回退")]])
    table(lines,("按入口指派的评价器","A","B-Hard"),[
        (k,a["teacher_fights"].get(k,0),b["teacher_fights"].get(k,0)) for k in (JB,TEACHER_B)])
    lines.extend(["",f"未知房间回退计数为 A {sum(a['unknown_rooms'].values())}、B-Hard {sum(b['unknown_rooms'].values())}。"
                  "终局推迟只统计原搜索允许实际部署的菜单，不能由该计数断言每次推迟都无收益。"
                  "首次工程先导将原有选牌投影回退计数放入失败断言。"
                  "核对冻结原生回退分支后修正了计数分类，并在原先导名单上重新通过核验。"])
    _,payload=checked(r["pairs"])
    severe=[]
    for record in orjson.loads(decompress(payload)):
        outcomes=[record["arms"][arm] for arm in ARMS]
        delays=[m.get("native",{}).get("max_consecutive",0) for m in outcomes]
        if max(delays)>=32:
            last=[m["path"][-1][1] if m.get("path") else "—" for m in outcomes]
            severe.append((record["seed"],*last,*delays,*(m["status"] for m in outcomes)))
    if severe:
        lines.extend(["","连续推迟明确胜利至少 32 次的见证（以开局配对）"])
        table(lines,("世界","A 最后一战","B-Hard 最后一战","A 连续次数","B-Hard 连续次数","A 结局","B-Hard 结局"),severe)
        lines.extend(["","同一开局的两条路线及最终结算由逐局账本给出。"])
    lines.extend(["","## 实际整幕成本",""])
    cost=r["cost"]
    if cost:
        lines.append(f"同机 {cost['complete_waves']} 个交错完整批次，每臂 {cost['matched_seeds']:,} 次，"
                     f"实跑每局墙钟变化 **{100*cost['slowdown']:+.2f}%**。部署墙钟含批次调度及写盘，独立重放另计。")
        columns=[]
        for k,m in zip(ARMS,(a,b),strict=True):
            q=cost["each_arm"][k]
            worker=m["worker_timing"]
            dispatch=worker.get("dispatch_ns",0)
            switches=worker.get("scorer_switches",0)
            calls=m["termination"]["score_calls"]
            columns.append((k,f"{q['wall_s']:.1f}",f"{q['s_per_run']:.4f}",f"{q['runs_per_s']:.3f}",
                f"{dist(m,'elapsed')}/{dist(m,'elapsed','p50')}/{dist(m,'elapsed','p95')}",
                f"{q['proof_s']:.1f}",switches,f"{worker.get('scorer_switch_ns',0)/max(1,switches)/1000:.2f}",
                f"{dispatch/1e9:.3f}",calls))
        table(lines,("研究臂","实跑墙钟 s","整机 s/局","整机局/s","工作器每局均值/P50/P95 s",
                     "重放墙钟 s","驻留权重切换次数","平均切换 μs","查表累计 s","评分请求数"),columns)
        lines.extend(["","驻留切换计入交错测量中留在工作器上的上一臂状态。A 自己的每场战斗均使用同一个评分器。"])
    warm=isolated["warm"]
    if warm:
        lines.append("")
        for name in (JB,TEACHER_B):
            this=[q["weight_load_ns"][name]/1e6 for q in warm]
            lines.append(f"- {name} 工作器冷装载均值 {sum(this)/len(this):.2f} ms，最慢 {max(this):.2f} ms。")
    lines.extend(["",f"正式 Windows Job 总墙钟 {job['elapsed']:.1f} s，累计 CPU {job['cpu_s']:.1f} s，"
                  f"进程组峰值内存 {job['peak_job_mb']:.0f} MiB，回收后存活 {job['active']} 个工作器。","",
                  "## 结论条件与复现",""])
    if job.get("whole_host_cpu_pct") is not None:
        lines.insert(-3,f"整机 CPU 平均利用率 {job['whole_host_cpu_pct']:.1f}%。"
                     f"GPU 峰值显存 {job.get('vram_peak_mb') or 0:.0f} MiB，由硬件采样记录。")
    checks_label=dict(positive_pass_ci="通过率配对区间下界为正",legal_and_replayed="原生合法及完整核验",
                      no_new_systemic="无新增系统性终止缺陷",cost="实跑每局墙钟增幅不超过 10%",coverage="至少 2,048 个完整共同开局")
    table(lines,("预设条件","结果"),[(v,"通过" if checks[k] else "未达到") for k,v in checks_label.items()])
    lines.extend(["","5B 的独立 Hard 同入口减损为 +0.345 HP/场，95% 区间 [+0.119,+0.574]。"
                  "历史全战斗替换的 355/512（B）和 365/512（J-B）属于另一评测和策略。"
                  "本轮同时核对 Boss 抵达、条件击破及死亡分布，用于定位单场优势在整幕何处保留或抵消。","",
                  "两臂使用冻结 U5313、O96、B-XL@32000 选牌策略和 REP-5 其余局外策略。"])
    table(lines,("资产","SHA-256"),[
        ("J-B-2048",policy["teachers"][JB]["weight"]["sha256"]),
        ("TEMP-2C-B-16384",policy["teachers"][TEACHER_B]["weight"]["sha256"]),
        ("U5313",policy["outside"]["combat"]["sha256"]),
        ("B-XL@32000",policy["outside"]["card_rewards"]["sha256"]),
        ("REP-5 局外",policy["outside"]["outside"]["sha256"]),
        ("5C 原生桥",policy["collector"]["sha256"]),
        ("独立原生重放",policy["full_proof"]["sha256"])])
    lines.extend(["",f"新正式名单与历史登记的 {isolated['ranges']} 个预留范围及 {isolated['explicit']} 个明确登记的旧世界相离。"
                  "未打开任何封存结果。分片、逐局索引、复现方式和原生证据见"
                  " [5C 实验目录](../experiments/m1-rep-15-portfolio-5c/README.md)。",""])
    (REPO/"docs"/RESULT).write_text("\n".join(lines),encoding="utf8",newline="\n")


def scoped_sha(path):
    b=path.read_bytes()
    if path.suffix in (".md",".py",".json"):
        b=b.replace(b"\r\n",b"\n")
    return sha256(b).hexdigest()


def close():
    if (OUT/"archive.json").exists():
        raise FileExistsError("PORTFOLIO-5C is already sealed")
    assert time()<cutoff("deadline")
    jobs={p.name:read(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    formal=[j for j in jobs.values() if j["module"]=="act_portfolio_run" and not j["args"]]
    assert formal and all(j["active_after"]==0 for j in jobs.values())
    r=analyze()
    book=read(OUT/"production.json")
    plan=read(OUT/"world-plan.json")
    pilot=read(OUT/"pilot.json")
    policy=read(OUT/"policy-lock.json")
    iso=read(OUT/"source-audit.json")
    assert iso["isolated"] and iso["formal"]==plan["target"]
    assert all(pilot[k] for k in ("passed","whole_attempts","battles","pre_hand"))
    assert r["assigned"]==sum(w["count"] for w in book["waves"])
    forest(r)
    stats={k:job_stats(v) for k,v in jobs.items()}
    warm=[read(checked(ref)[0]) for ref in book["warm"]]
    render(r,pilot,policy,job_stats(formal[-1]),dict(iso,warm=warm))
    ledgers=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in {"archive.json","assets.json"}]
    refs=refs_in([read(p) for p in ledgers if p.suffix==".json" and p.name!="source-audit.json"])
    for q in iso["registry"].values():
        assert sha256((REPO/q["path"]).read_bytes()).hexdigest()==q["sha256"]
    for p in sorted(RAW.rglob("*.log")):
        q=pin(p)
        assert refs.setdefault(q["path"],q)["sha256"]==q["sha256"]
    def verify(ref):
        if time()>=cutoff("deadline"):
            raise TimeoutError("Archive safety deadline")
        _,data=checked(ref)
        assert "size" not in ref or len(data)==ref["size"]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(verify,refs.values()))
    asset=OUT/"assets.json"
    save(asset,dict(files=[refs[k] for k in sorted(refs)]))
    ledgers.append(asset)
    watched=[*(REPO/"docs"/p for p in (RESULT,CONTRACT)),*ledgers,*sorted(HERE.glob("act_portfolio_*.py")),
             *(OUT/"jobs"/k for k in jobs)]
    saved=datetime.now().astimezone()
    receipt=dict(base=CLOCK["base"],sealed_at=saved.isoformat(),elapsed_seconds=saved.timestamp()-cutoff("start"),
        active_after=sum(j["active_after"] for j in jobs.values()),jobs=stats,
        formal=r["verified_pairs"],assigned=r["assigned"],asset_count=len(refs),asset_bytes=sum(
            ref.get("bytes",ref.get("size",0)) for ref in refs.values()),
        digest_policy="SHA-256; repository UTF-8 Markdown/Python/JSON normalized to LF; asset bytes are unchanged",
        tracked={p.relative_to(REPO).as_posix():scoped_sha(p) for p in watched})
    save(OUT/"archive.json",receipt)
    print("5C archive:",receipt["formal"],"verified pairs,",len(refs),"rehashed assets, Windows Job active 0",flush=True)


if __name__=="__main__":
    close()
