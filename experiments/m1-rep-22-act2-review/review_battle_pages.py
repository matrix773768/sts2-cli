"""Public decision prompts, step-by-step combat, and archived search readouts."""
from collections import defaultdict
from itertools import groupby

from review_build_pages import rewards_table
from review_capture import rank_candidates
from review_present import (as_short, board_view, combat_action, compact_board, enemies,
                            inventory, legal, md_table, mdjoin, relics)

MECHANICS = {
    "KAISER_CRAB_BOSS": "Crusher 与 Rocket 是两只独立的必杀单位。Crusher 的 Bug Sting 同时施加虚弱和脆弱，Guarded Strike 带格挡，Adapt 加力量。Rocket 使用自己的行动循环。",
    "KNOWLEDGE_DEMON_BOSS": "Ponder 恢复 30 HP。Curse of Knowledge 可打开诅咒选择，实际触发由行动与计数控制。",
    "THE_INSATIABLE_BOSS": "Liquify Ground 施加沙坑并生成 Frantic Escape。Salivate 增加力量。应按实际剩余 HP 判断进度。",
    "DECIMILLIPEDE_ELITE": "多节身体分别占据战场槽位。各节的血量、意图与可能的回归由原生状态记录。",
    "OVICOPTER_NORMAL": "Ovicopter 会处理战场中的 Tough Egg。蛋的生成、保护或孵化按实际槽位变化核对。",
    "TERROR_EEL_ELITE": "伤害首次越过半血可触发阶段反应。要结合该步的可见状态及实跑顺序判断何时触发。",
}


def blind_page(names,doc):
    case=doc["case"]
    run=doc["run"]
    faces={r["step"]:r["faces"] for r in doc["observed"].get("reward_faces",[])}
    first=next((row for row in run["rows"] if len([a for _,a in legal(row) if a.startswith("PickCardReward")])>=3),None)
    actions=doc["observed"]["actions"]
    combat=next((s for s in actions if len(legal(s["before"]))>=2),actions[0])
    start=combat["before"]
    out=[f"# {case['case']} · 决策题","",
         "每题只提供指定原生步骤的可见状态和合法选项。按顺序独立作答后，可打开对应结果页。","" ]
    if first is not None:
        s=first["ov_pre"]
        out.extend([f"## 卡牌奖励 · 步 {first['step']} · 第 {s['act']} 幕 F{s['floor']}","",inventory(names,s)+"。","",
                    f"**当前牌组** · {names.many(s['deck'],True,True)}","", f"**遗物** · {relics(names,s)}","",
                    rewards_table(names,first,faces.get(first["step"]),None,decision=True),"",
                    f"[查看该卡奖的结果](01-build.md#s{first['step']})","" ])
    out.extend([f"## 战斗 · 步 {combat['step']} · 第 {start['run']['act']} 幕 F{start['run']['floor']}","",
        f"公开遭遇为 {names.encounter(case['encounter'])}。", "",*board_view(names,start["board"]),"",
        f"**永久牌组** · {names.many(start['run']['deck'],True,True)}","",
        f"**遗物及计数** · {relics(names,start['run'])}","",
        md_table(("原生 ID","此刻合法动作"),[(i,combat_action(names,a,start["board"])) for i,a in legal(start)]),"",
        f"[查看该步战斗结果](02-combat.md#s{combat['step']}) · [查看搜索证据](03-search.md#s{combat['step']})","" ])
    return "\n".join(out)


def combat_page(names,doc):
    case=doc["case"]
    source=doc["observed"]
    fight=doc["run"]["settled"][-1]
    by_step=defaultdict(list)
    for step,board in fight["cs"]:
        by_step[step].append(board)
    first=source["actions"][0]["before"]
    run=first["run"]
    board=first["board"]
    route="胜利" if fight["win"] else "死亡"
    out=[f"# {case['case']} · 最终战斗结果","",f"第 {case['act']} 幕 F{case['floor']}，{names.encounter(case['encounter'])}。真实结算为{route}，入口 {fight['entry']} HP，终局 {fight['hp']} HP。","",
        "[决策题](00-decisions.md) · [构筑](01-build.md) · [搜索](03-search.md) · [原生证据](evidence.json)","",
        "## 入战","",f"**永久库存** · {inventory(names,run)}。","",f"**完整牌组** · {names.many(run['deck'],True,True)}","",
        f"**遗物及原生计数** · {relics(names,run)}","", MECHANICS.get(case["encounter"],"敌方实际机制以原生可见能力与意图为准。"),"" ]
    world_potions=list(zip(run["potion_slots"],run["potions"],strict=True))
    combat_potions=list(zip(board["potion_slots"],board["potions"],strict=True))
    if world_potions!=combat_potions or run["hp"]!=board["hp"]:
        out.extend([f"入战后面板 · HP {run['hp']} → {board['hp']}，药水 {as_short(world_potions)} → {as_short(combat_potions)}。","" ])
    out.extend(["战斗内牌区和资源以各时点的公开板面为准。结束回合后，先列归档中的 C 边界。下一回合的真实揭晓另列。",""])
    seen=set()
    for turn,items in groupby(source["actions"],key=lambda a:a["before"]["board"]["round"]):
        steps=list(items)
        out.extend([f"## 玩家第 {turn} 回合","",*board_view(names,steps[0]["before"]["board"]),"" ])
        for row in steps:
            i=row["step"]
            seen.add(i)
            pre,post=row["before"]["board"],row["after"]["board"]
            title=combat_action(names,row["action"],pre)
            out.extend([f'<a id="s{i}"></a>',f"### 步 {i} · {title}","",f"执行原生 `{row['native']}` / `{row['action']}`。","" ])
            if row["settled"]:
                out.extend([f"原生{route}结算，{fight['hp']} HP。",""])
            elif by_step.get(i):
                for n,c in enumerate(by_step[i],1):
                    out.extend([f"敌方结算后、下一次玩家回合触发前的公开 C 边界 {n}。","",*board_view(names,c),""])
            elif post is not None:
                out.extend([f"{compact_board(names,pre)} → {compact_board(names,post)}。",""])
                out.extend(f"- {title} · {text}" for title,text in (
                    ("执行后手牌",names.many(post["hand"],True) if pre["hand"]!=post["hand"] else ""),
                    ("消耗堆变化后",names.many(post["exhaust"],True) if pre["exhaust"]!=post["exhaust"] else ""),
                    ("玩家状态变化后",as_short(post["powers"]) if pre["powers"]!=post["powers"] else ""),
                    ("执行后公开选择",as_short(post["choice"]) if post["choice"] and pre["choice"]!=post["choice"] else "")) if text)
                out.append("")
            else:
                out.extend(["该步后离开活动战斗视图。",""])
    assert set(by_step)<=seen
    out.extend(["## 终局对账","",f"真实{route} · {fight['hp']} HP · 主动耗药 {fight['potions']}。",
         f"永久库存 · {inventory(names,source['end']['run'])}。",f"遗物及复活计数 · {relics(names,source['end']['run'])}。"])
    if source["death_roster"]:
        out.extend(["", "死亡结算的原生敌人余量 · "+mdjoin(f"{names.enemy(k)} {h}/{m} HP" for k,h,m in source["death_roster"])+"。"])
    return "\n".join(out)+"\n"


def sample_end(names,row):
    if row.get("first_c"):
        return compact_board(names,row["first_c"]["board"])
    if row.get("terminal"):
        return f"终局 {row['terminal']['hp']} HP"
    return row.get("failure",row["status"])


def native_path(actions):
    return " → ".join(f"`{a[2] if len(a)>2 else a[1]}`" for a in actions) or "无动作证据"


def quotes(names,b,c,q):
    out=[]
    if b:
        vals=(q or {}).get("scores") or []
        ref=vals[b["chosen"]] if len(vals)>b["chosen"] else None
        difference=ref-b["quote"] if ref is not None and b["quote"] is not None else None
        fmt=lambda x: f"{x:.6f}" if x is not None else "—"
        out.extend([f"**B 类 · 假想条件世界**。Actor 原生 `{b['actor']}`，确定性候选 #{b['chosen']}，动作 `{b['path']}`。确定性报价 {fmt(ref)}，K2 均值 {fmt(b['quote'])}，差 {fmt(difference)} HP。准入阈值严格大于 1 HP。实际{'改选' if b['applied'] else '沿用原路线'}。","",
            md_table(("条件键","短带动作","条件终点","报价","独立样本核验"),[(f"`{r['key']}`",native_path(r.get("actions",[])),
                sample_end(names,r),fmt(r.get("quote")),"通过" if r.get("verified") else "未纳入") for r in b["samples"]]),"" ])
    if c:
        alternatives={k:v for k,v in c["estimates"].items() if k!="F"}
        ref=c["estimates"].get("F")
        delta=max(alternatives.values())-ref if alternatives and ref is not None else None
        out.extend([f"**C 类 · 假想条件世界**。原 Actor 原生 `{c['actor']}`，实际原生 `{c['chosen']}`。机制 `{c['mechanism']}`。候选 K2 均值 `{as_short(c['estimates'])}`，最优备选减 F 为 {f'{delta:.6f}' if delta is not None else '—'} HP。阈值严格大于 1 HP，实际{'改选' if c['applied'] else '沿用原路线'}。","",
            md_table(("候选","条件短带","条件终点","报价","独立样本核验"),[(r["candidate"],native_path(r.get("actions",[])),
                sample_end(names,r),f"{r['quote']:.6f}" if r.get("quote") is not None else "—","通过" if r.get("verified") else "未纳入") for r in c["samples"]]),"" ])
    return out


def search_page(names,doc,display):
    case=doc["case"]
    chosen={r["step"]:r for r in doc["observed"]["actions"]}
    old={r["step"]:r for r in doc["search"]}
    actors={r["step"]:r for r in doc["actor"]}
    b,c=({r["step"]:r for r in doc[k]} for k in ("b_quotes","c_quotes"))
    proof={(r["step"],r["candidate"]):r for r in doc["candidate_paths"] if r["matched"]}
    out=[f"# {case['case']} · 搜索与实际执行","",f"自然 seed `{case['seed']}` · U5313 / O96 / B2-NBC。终战为 {names.encounter(case['encounter'])}。","",
        "候选评分是预期终局 HP。该值、实际兑现值及以下假想条件短带各有独立字段。完整搜索菜单、评分和 Actor 的原生 ID 与 logits 见机器证据。","",
        "[逐回合结果](02-combat.md) · [证据索引](evidence.json) · [指定原生步恢复命令](../README.md#恢复单个决策根)","" ]
    for step, action in chosen.items():
        current=action["before"]["board"]
        menu=action["before"]["menu"]
        q=old.get(step)
        a=actors.get(step)
        out.extend([f'<a id="s{step}"></a>',f"## 步 {step} · 第 {current['round']} 回合","",
                    f"**实际执行** · {combat_action(names,action['action'],current)} · 原生 `{action['native']}`。","" ])
        if a:
            pairs=sorted(zip(a["actions"],a["logits"],strict=True),key=lambda pair:(-pair[1],pair[0]))
            out.extend([f"**Actor 首选** · {combat_action(names,menu[a['actor_native']],current)} · 原生 `{a['actor_native']}`。","",
                        md_table(("Actor 排序前五动作","原生 ID","logit"),[(combat_action(names,menu[i],current),i,f"{v:.5f}") for i,v in pairs[:5]]),"" ])
        if q is None:
            out.extend(["该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。",""])
        else:
            stats=q["stats"]
            selection=q.get("chance_override",q.get("chosen"))
            text=f"确定性候选 #{selection}" if selection is not None else "沿 Actor 或条件准入执行"
            out.extend([f"O96 使用 {stats['steps']}/96 次转移，返回 {q['count']} 项。参考停止为 `{stats.get('reference_stop','—')}`。实际计划 · {text}。","" ])
            ranked=[]
            for i in rank_candidates(q):
                option=q["options"][i]
                path=display.get((step,i))
                if path:
                    binding=" → ".join(combat_action(names,t["action"],t["public"]) for t in path)
                elif (step,i) in proof:
                    binding=" → ".join(f"`{a}`" for a in proof[step,i]["proof"]["actions"])
                else:
                    binding=f"原生索引 `{option['actions']}`"
                ranked.append((f"#{i}",binding,compact_board(names,option["end"]),f"{q['scores'][i]:.6f}",
                               "✓" if (step,i) in proof else "历史候选"))
            if ranked:
                out.extend([md_table(("候选","完整行动路径（假想）","C 或终局","旧 C 评分","短带独立重放"),ranked),"" ])
            elif q["count"]:
                out.extend(["本根保留了候选物理索引，但原始日志没有这个菜单的 C 分数。",""])
            else:
                out.extend(["本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。",""])
        out.extend(quotes(names,b.get(step),c.get(step),q))
    earlier=[]
    for kind,items in (("B",b),("C",c)):
        for step,record in items.items():
            if step in chosen:
                continue
            earlier.append((step,kind,record["room"],record.get("quote",as_short(record.get("estimates"))),
                            "改选" if record["applied"] else "未改选"))
    if earlier:
        out.extend(["## 前序战斗随机报价索引","",
            "下表是较早的随机决策根。完整各条件短带及终点在 `b_quotes` / `c_quotes` 机器证据中。","",
            md_table(("原生步","类别","房型","均值","真实应用"),sorted(earlier)),"" ])
    return "\n".join(out)
