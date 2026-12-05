"""Export the blind decision scenes and the separate complete answer books."""
from review_paths import ARMS,NEW,OLD,OUT,read
from review_text import (action, board_lines, draw_examples, entrance, forecast,
                         join, numbered, route, static_draw_lines, table, tr)

REASONS={
    "first_divergence":"首次实际物理动作分歧",
    "commitment":"产生该分歧的先前承诺根",
    "reference_barrier":"实际回退中保留完整候选最多的参考屏障根",
    "later_value_difference":"分歧后两套分数反向间隔之和最大的实际部署根",
    "late_bound":"双方失败病例中低敌方 HP 的后继现场",
    "death_blow":"该实际路线首次面对公开临终反击",
    "shriek":"实际路线中触发尖叫阈值的回合开头",
}
def write(target,lines):
    target.write_bytes(("\n".join(lines).rstrip()+"\n").encode("utf-8"))


def opening(data):
    e,deck=entrance(data)
    return [e,"",f"冻结共同入口牌组（按保存顺序）{deck}。",""]


def public(data):
    title=tr("encounters",data["case"]["enc"])
    out=[f"# {title} · 公开决策题面","",
         "各题为同一场战斗中恢复的独立现场。动作编号和所有槽位从 0 起，只在本帧有效。"
         "公开意图是当前可见意图，后继意图只有真实进入相应回合时才展示。先记下想打的动作或完整路线，再翻到实录。","",*opening(data)]
    for s in data["scenes"]:
        b=s["board"]
        out += [f'<a id="{s["scene"].lower()}"></a>',f"## {s['scene']} · 战斗步 {s['step']}","",
                *board_lines(b,hand_table=True),*static_draw_lines(b),
                *table(["原生编号","当前动作及目标"],[(i,action(b,a)) for i,a in enumerate(s["menu"])])]
    out += ["[查看策略选择、候选评分和完整结局](replay.md) · [返回盲读目录](../README.md)"]
    return out


def path_text(rows):
    return " → ".join(f"#{r['native']} "+action(r["board"],r["action"]) for r in rows)


def end_text(b):
    if b.get("terminal"):
        return f"终局，{'胜' if b['hp'] else '死亡'}，{b['hp']} HP"
    lives=[f"敌{i} {e['hp']} HP / {e['block']} 格挡" for i,e in enumerate(b["enemies"]) if e["hp"]>0]
    return f"C 我方 {b['hp']} HP / {b['block']} 格挡，"+join(lives)


def scene(s):
    sid=s["scene"]
    b=s["board"]
    menu=s["menu"]
    m=s["search"]
    st=m["stats"]
    same_root=f"[该现场题面](public.md#{sid.lower()})"
    out=[f'<a id="{sid.lower()}"></a>',f"### {sid} · 战斗步 {s['step']}","",
         "选入理由为"+join(REASONS[r] for r in s["reasons"])+f"。{same_root}",""]
    for arm,a in s["actual"].items():
        label=numbered(b,menu,a["native"])
        if a["original_query"] and a["origin_chosen"] is not None:
            reason=f"本根承诺候选 {a['origin_chosen']}"
        elif a["original_query"]:
            reason="无完整参考或完整菜单不足，使用 U5313 实际动作"
        elif a["origin"] is not None:
            reason=f"执行第 {a['origin']} 步已承诺候选 {a['origin_chosen']} 的后续动作"
        else:
            reason="未记录到承诺来源"
        out += [f"- {arm} 实际执行 {label}。{reason}。"]
    if len(s["actual"])<2:
        out += ["- 另一策略未经过这个物理前缀。它在共同根的评分仍完整展示。"]
    if any(not a["original_query"] for a in s["actual"].values()):
        out += ["- 下方为从该物理前缀重新起搜的诊断菜单。实际部署以先前承诺为准。"]
    out += ["",f"**原生计数。** {st['steps']}/96 次搜索转移，"+
            ("达预算上限" if st["steps"]==96 else "未达预算上限")+
            f"，预算截断前沿 {st['budget_frontiers']}，合法 {st['legal']}、准入 {st['admitted']}、"
            f"实际尝试过的首动作 {st['root_tried']}，路线尝试 {st['attempts']}，完整候选 {m['count']}，"
            f"原生随机屏障 {st['chance']}（未知抽牌 {st['unknown_draw']}），无效 {st['invalid']}，"
            f"重复去除 {st['duplicates']}，有歧义而保留 {st['uncertain_kept']}。",""]
    ranks=[(i+1,numbered(b,menu,row["index"]),f"{row['logit']:.9f}",f"{row['prob']:.9f}")
           for i,row in enumerate(s["actor"])]
    out+=table(["U5313 动作序","公开动作","logit","原生概率"],ranks)
    scored={r["index"] for r in s["actor"]}
    extra=[numbered(b,menu,i) for i in range(len(menu)) if i not in scored]
    if extra:
        out+=["原生完整菜单中未给出 U5313 分值的动作有 "+join(extra)+"。",""]
    bound={tuple(t["path"]):t["steps"] for t in s["traces"]}
    if "scoring" in m:
        scoring=m["scoring"]
        values=scoring["values"]
        oi,ni=(scoring["choice"][arm] for arm in ARMS)
        reduce=lambda v:v[ni]-v[oi]
        out += [f"**同菜单评分。** 旧 C 首选候选 {oi}，J-B 首选候选 {ni}。以 J-B 首选减去旧 C 首选，"
                f"旧分差 {reduce(values[OLD]):+.9f} HP，J-B 分差 {reduce(values[NEW]):+.9f} HP。"
                +("有完整参考，这两项可进入部署。" if m["has_reference"] else
                  "缺少完整参考，两项只评分。实际回退为 "+numbered(b,menu,s["fresh_old"])+"。"),""]
    else:
        values=m["offline_small_menu"]
        if m["count"]:
            out += ["原生只找到一个完整候选，未发出 C 评分请求。表中分数为诊断补算。",""]
        else:
            out += ["原生未找到完整候选，未发出 C 评分请求。新起搜实际落到 "+numbered(b,menu,s["fresh_old"])+"。",""]
    options=m["options"]
    eligible=[i for i,o in enumerate(options) if not o["end"].get("terminal") or o["end"]["hp"]>0] or list(range(len(options)))
    rank={arm:{i:j for j,i in enumerate(sorted(eligible,key=values[arm].__getitem__,reverse=True),1)} for arm in ARMS}
    if options:
        out += table(["候选","U5313 完整参考？","完整路线","边界","旧 C（部署序）","J-B（部署序）"],
            [(i,"是" if o["reference"] else "否",path_text(bound[tuple(o["actions"])]),end_text(o["end"]),
              *(f"{values[a][i]:.9f}（{rank[a].get(i,'排除')}）" for a in ARMS)) for i,o in enumerate(options)])
    refs=[i for i,o in enumerate(options) if o["reference"]]
    if refs:
        out+=["U5313 完整参考为 "+join(f"候选 {i}" for i in refs)+"。",""]
    elif not any(x["reference"] for x in m["prefixes"]):
        out+=["原生没有返回完整 U5313 参考，也没有参考屏障路径。可核对上述预算和无效计数，具体截断位置未记录。",""]
    if m["prefixes"]:
        rows=[]
        for i,z in enumerate(m["prefixes"],1):
            t=bound[tuple(z["prefix"]+[z["reveal_action"]])]
            category="未知抽牌" if st["chance"]==st["unknown_draw"] else "非抽牌随机" if not st["unknown_draw"] else "本前缀未单独标注"
            rows.append([i,"是" if z["reference"] else "否",path_text(t[:-1]) or "空",path_text(t[-1:]),category])
        out += ["**原生未完成路线。** 末项动作需随机揭晓，恢复时仅记录执行前的公开绑定。达到预算上限的其他前沿只有计数。","",
                *table(["路线","阻断参考？","已完成准备","随机屏障动作","屏障分类"],rows)]
    elif st["budget_frontiers"]:
        out += ["本根未记录随机屏障。预算截断前沿只保留计数，冻结原生日志没有逐条动作带。",""]
    if options:
        out += ["<details><summary>展开全部候选的终点 C、公开可得性及终局</summary>",""]
        assert not s["futures"] or len(s["futures"])==len(options)
        for i,o in enumerate(options):
            end=o["end"]
            out += [f"#### {sid} · 候选 {i}",""]
            if end.get("terminal"):
                out += [end_text(end)+"。",""]
                continue
            out += board_lines(end,retained=end["hand"])
            if s["futures"]:
                out += [forecast(s["futures"][i]),""]
            out += ["**静态两轮情景。** 若当前牌堆未被动作、额外抽牌、洗牌或手牌限制干预，条件计数如下。","",
                    *draw_examples(end),""]
        out += ["</details>",""]
    return out


def result_row(data):
    f=[data["full"][arm]["verified"]["fight"] for arm in ARMS]
    return f, [[arm,"胜" if x["win"] else "负",x["hp"],x["entry"]-x["hp"],x["potions"]] for arm,x in zip(ARMS,f,strict=True)]


def replay(data):
    title=tr("encounters",data["case"]["enc"])
    full=data["full"]
    f,results=result_row(data)
    out=[f"# {title} · 策略答案与完整实录","",
         "[返回公开题面](public.md) · [返回目录](../README.md)","",*opening(data),
         "净战损为入口 HP 减最终结算 HP，胜利含实际兑现的治疗。候选分数采用冻结 CPU FP32 逐菜单路径，"
         "越高越优先。部署序先排除死亡候选（全为死亡时仍在原菜单内选），同分保留原菜单顺序。","",
         *table(["策略","胜负","结算 HP","绝对净战损 (HP)","耗药"],results),
         f"本场相对 O96 减损 {f[1]['hp']-f[0]['hp']:+d} HP。下方真实抽牌只用于事后复盘。","",
         "**读法。** 每轮从首个原生决策起，逐动作逐帧显示公开变化。结束回合先落到原生抽牌前 C，其后"
         "另列开轮可见的抽牌与触发效果。终结动作直接核对胜负、HP、药水结算，原生终场账本没有在战后转场前逐个保存已离场敌人的属性。","",
         "## 关键决策",""]
    if data["case"]["enc"]=="WATERFALL_GIANT_BOSS":
        out += ["瀑布巨兽的原生 HP 上限 999999999 标记临终阶段。读到这个数值时应一并查看眩晕、临终反击意图和我方可用格挡。",""]
    for s in data["scenes"]:
        out += scene(s)
    for arm in ARMS:
        out+=route(data,arm)
    out += ["## 冻结身份和独立原生核验","",
            "已核对同入口实体构筑、每步公开帧与完整菜单、实际动作带、C、结算、实际查询分数摘要。"
            "独立核验对每条实际动作带执行强制重放，不使用学习网络决策。候选逐条核对到完整 C 或终局。",""]
    out += table(["策略","动作数","C 数","独立原生指纹","原 12J HP / 评分摘要"],
           [(arm,len(full[arm]["verified"]["actions"]),len(full[arm]["verified"]["fight"]["cs"]),
             full[arm]["verified"]["independent_hash"],f"{full[arm]['verified']['fight']['hp']} / {full[arm]['verified']['scores']}")
            for arm in ARMS])
    for label in ("compact","actor","old","new","independent"):
        item=data["identity"][label]
        out += [f"- {label} · {item['path']} · SHA-256 {item['sha256']}"]
    path=data["entry"]["job"]["prefix"]
    out += ["",f"自然入口物理前缀共 {len(path)} 步，实际分歧前共同战斗前缀共 {data['case']['first']} 步。"
            "两者的完整序列、各同根恢复前缀、模型及原始分片索引均在随附账本中。","",
            "[完整原生账本（含结果）](witness.json.gz) · [病例选择和机制诊断](../diagnosis.md)"]
    return out


def index(cases):
    out=["# REP-12J-REVIEW · O96 战斗人工复盘","",
         "先读题面，可暂停独立判断。每个题面给出入口构筑、当前真实公开状态、合法动作和对卡牌可得性的条件计数。"
         "策略选择、同根评分、实际随机揭晓和整场结算在各题面末尾链接的答案中。",""]
    for data in sorted(cases,key=lambda d:d["case"]["key"]):
        case=data["case"]
        out += [f"- [{tr('encounters',case['enc'])} · 世界 {case['key'][0]}](case-{case['case']}/public.md)"]
    out += ["","[病例选择和机制诊断（含结局）](diagnosis.md)","",
            "复盘仅使用 12J 已开启的 Hard 独立确认账本。保留冻结 U5313、O96 的 96 转移预算和两个既有 CPU C 评估器。"
            "抽牌可得性依据公开牌序与多重集，真实新揭晓只出现在答案区。","",
            "原始恢复、生成入口和账本校验见[归档](archive.json)。"]
    return out


def main():
    from review_diagnosis import diagnosis
    plan=read(OUT/"selection.json")
    cases=[]
    for case in plan["cases"]:
        root=OUT/f"case-{case['case']}"
        data=read(root/"witness.json.gz")
        assert data["case"]==case
        write(root/"public.md",public(data))
        write(root/"replay.md",replay(data))
        cases.append(data)
    write(OUT/"diagnosis.md",diagnosis(cases))
    write(OUT/"README.md",index(cases))
    print("Rendered",len(cases),"cases",sum(len(d["scenes"]) for d in cases),"scenes",flush=True)


if __name__=="__main__":
    main()
