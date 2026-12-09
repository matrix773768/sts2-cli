"""Build, reward, and visible-route views of one natural tape."""
from collections import Counter, defaultdict

from review_present import ACT_ROOMS, PHASE, action_index, as_short, inventory, legal, md_table, mdjoin, relics


def delta_deck(names, before, after):
    left=Counter(names.card(c,True) for c in before)
    right=Counter(names.card(c,True) for c in after)
    return mdjoin([f"− {k} ×{n}" for k,n in (left-right).items()]+[f"+ {k} ×{n}" for k,n in (right-left).items()])


def delta(names, before, after):
    changes=[]
    for k, title in (("hp","HP"),("max","最大 HP"),("gold","金币")):
        if before[k]!=after[k]:
            changes.append(f"{title} {before[k]} → {after[k]}")
    if (before["potions"],before["potion_slots"]) != (after["potions"],after["potion_slots"]):
        changes.append("药水 "+mdjoin(names.potion(p) for p in before["potions"])+" → "+mdjoin(names.potion(p) for p in after["potions"]))
    if before["native_counters"]!=after["native_counters"]:
        b={k:(c,a) for k,c,a in before["native_counters"]}
        e={k:(c,a) for k,c,a in after["native_counters"]}
        for k in sorted(b.keys()|e.keys()):
            if b.get(k)!=e.get(k):
                changes.append(f"遗物 {names.relic(k)} {b.get(k,'无')} → {e.get(k,'无')}")
    if before["deck"]!=after["deck"]:
        change=delta_deck(names,before["deck"],after["deck"])
        changes.append(f"牌组 {change}" if change!="无" else "牌组实例属性改变，见原生索引")
    return " · ".join(changes) if changes else "公开库存相同"


def shop_rows(names, shop, menu):
    allowed={a for _,a in menu}
    table=[]
    for key,verb in (("cards","ShopBuyCard"),("relics","ShopBuyRelic"),("potions","ShopBuyPotion")):
        for i,item in enumerate(shop.get(key,[])):
            if item is None:
                continue
            name,price,*flags=item
            if not name:
                continue
            if key=="cards":
                label=names.card(name,True,True)
            else:
                label=names.name(key,name,with_id=True)
            action=f"{verb} {{ idx: {i} }}"
            table.append((f"{key}/{i}",label,price,"可买" if action in allowed else "当前不可买", "特价" if flags==[True] else ""))
    if "removal_cost" in shop:
        removal=sum(a.startswith("ShopRemoveCard") for a in allowed)
        table.append(("删牌","当前可删对象 "+str(removal),shop["removal_cost"],"可选" if removal else "当前不可用",
                      "已使用" if shop["removal_used"] else ""))
    return md_table(("槽位","商品","价格","当前合法","备注"),table)


def choice_label(names, row, action):
    kind=action.split(" {")[0]
    o=row["offers"]
    i=action_index(action)
    deck=row["ov_pre"]["deck"]
    if i is None:
        return "跳过奖励" if kind=="PickCardReward" else f"`{action}`"
    if kind in {"SmithCard","UpgradeDeckCard","EnchantDeckCard","RemoveDeckCard","ShopRemoveCard","TransformDeckCard"} and i<len(deck):
        return f"`{action}` · {names.card(deck[i],True)}"
    if kind=="RestOption" and i<len(o["rest"]):
        return f"`{action}` · {o['rest'][i]}"
    if kind=="EventChoice" and i<len(o["options"]):
        option=o["options"][i]
        return " · ".join(part for part in (f"`{action}`",option[0],option[1]) if part)
    if kind=="PickBossRelic" and i<len(o["boss_relics"]):
        return f"`{action}` · {names.relic(o['boss_relics'][i])}"
    if kind in ("SkipReward","TakeReward"):
        value=dict(o["rewards"]).get(i)
        return f"`{action}` · {value}" if value else f"`{action}`"
    if o["shop"] and kind in ("ShopBuyCard","ShopBuyRelic","ShopBuyPotion"):
        key={"ShopBuyCard":"cards","ShopBuyRelic":"relics","ShopBuyPotion":"potions"}[kind]
        offered=o["shop"][key]
        if i<len(offered) and offered[i]:
            c,price,*_ = offered[i]
            label=names.card(c,True) if key=="cards" else names.name(key,c)
            return f"`{action}` · {label} · {price} 金币"
    if o["grant"] and kind=="GrantDeckCard" and i<len(o["grant"]):
        return f"`{action}` · `{as_short(o['grant'][i])}`"
    return f"`{action}`"


def boss_names(names, maps):
    return [f"第 {act} 幕 · {names.encounter(value['encounter'])}，从原生步骤 {value['first_step']} 起可见。"
            for act,value in sorted(maps.items())]


def end_positions(doc):
    case, marks = doc["case"],doc["run"]["act2_milestones"]
    if marks["boss1"]:
        one=f"通过，F{marks['boss1']['state']['floor']}"
    else:
        one=f"死亡，F{case['floor']}"
    if case["act"]==2:
        two=f"{'通过' if case['win'] else '死亡'}，F{case['floor']}"
    else:
        two="未进入"
    return one,two


def timeline(names,doc):
    floors=defaultdict(lambda:{"states":[],"positions":[],"rooms":[],"fight":[]})
    run=doc["run"]
    events=[]
    for row in run["rows"]:
        before,after=row["ov_pre"],row["ov_post"]
        events.extend([(row["step"],0,before),(row["step"],2,after)])
        phase=before["phase"]
        if phase in ("Event","Shop","RestSite","Treasure","BossRelic"):
            slot=floors[before["act"],before["floor"]]
            title=PHASE[phase]
            if row["offers"]["event"]:
                title+=f" `{row['offers']['event']}`"
            if title not in slot["rooms"]:
                slot["rooms"].append(title)
    by_step={f["entry_step"]:f for f in run["settled"]}
    for entry in run["ov_fights"]:
        s=entry["entry"]
        fight=by_step[entry["step"]]
        slot=floors[s["act"],s["floor"]]
        slot["rooms"].append(ACT_ROOMS.get(entry["room"],entry["room"]))
        slot["fight"].append(f"{names.encounter(fight['enc'])} {'胜' if fight['win'] else '死'} {fight['entry']} → {fight['hp']} HP")
        events.append((entry["step"],1,s))
    events.append((doc["case"]["end_step"]+1,3,run["ov_end"]))
    for step,phase,state in sorted(events,key=lambda x:x[:2]):
        slot=floors[state["act"],state["floor"]]
        slot["states"].append(state)
        if state["pos"] not in slot["positions"]:
            slot["positions"].append(state["pos"])
    rows=[]
    for (act,floor),group in sorted(floors.items()):
        s,e=group["states"][0],group["states"][-1]
        pos=mdjoin(str(tuple(p)) for p in group["positions"] if p is not None)
        assets=lambda x: f"{x['hp']}/{x['max']} · {x['gold']} 金 · {mdjoin(names.potion(p) for p in x['potions'])}"
        counts=lambda x: f"{len(x['deck'])}/{sum(c['level']>0 for c in x['deck'])}/{len(x['relics'])}"
        rows.append((act,floor,pos,mdjoin(dict.fromkeys(group["rooms"])),mdjoin(group["fight"]),assets(s),assets(e),counts(s)+" → "+counts(e)))
    return md_table(("幕","层","地图坐标","已访房型","战斗结算","到层 HP·金币·药水","离层 HP·金币·药水","牌数/升级/遗物"),rows)


def snapshots(doc):
    run=doc["run"]
    marks=run["act2_milestones"]
    initial=run["rows"][0]["ov_pre"]
    boss1=next((f for f in run["ov_fights"] if f["room"]=="Boss" and f["entry"]["act"]==1),None)
    act2=[r["ov_pre"] for r in run["rows"] if r["ov_pre"]["act"]==2]
    middle=None
    if act2:
        first=marks["act2_ready"]["state"]["floor"]
        halfway=first+7
        middle=next((s for s in act2 if s["floor"]>=halfway),None)
    return [("初始构筑",initial), ("第一幕 Boss 前",boss1 and boss1["entry"]),
            ("第一幕 Boss 击杀结算后",marks["boss1"] and marks["boss1"]["state"]),
            ("第二幕合法入口",marks["act2_ready"] and marks["act2_ready"]["state"]),
            ("第二幕达到入口层 +7 后首个局外状态",middle),
            ("最终战斗入口永久构筑",doc["observed"]["actions"][0]["before"]["run"]),
            ("真实终止库存",run["ov_end"])]


def rewards_table(names,row,faces,score,decision=False):
    options=row["offers"]
    allowed={action_index(a): (i,a) for i,a in legal(row) if a.startswith("PickCardReward")}
    face_list=faces if faces is not None else [None]*len(options["cards"])
    values={} if score is None else dict(zip(score["ids"],score["probabilities"],strict=True))
    index=sorted(set(range(len(face_list)))|{v for v in allowed if v is not None})
    if None in allowed:
        index.append(None)
    data=[]
    for i in index:
        native,action=allowed.get(i,(None,""))
        if i is None:
            card,refs="跳过", "—"
        elif i<len(face_list) and face_list[i]:
            items=face_list[i]
            card=mdjoin(names.card(c,True,True) for c in items)
            links=[]
            for c in items:
                kind=c["kind"]
                source=names.effect(kind)
                text=source[2] if source and source[2] and len(source[2])<170 else ""
                link=f"[{names.name('cards',kind)}](../cards.md#card-{kind.lower()})"
                links.append(link+(" · "+text if text else ""))
            refs=mdjoin(links)
        else:
            kind,up=options["cards"][i]
            card=names.name("cards",kind,with_id=True)+( " +" if up else "")+" · 奖励实例数值待核对"
            refs=f"[原生卡效](../cards.md#card-{kind.lower()})"
        answer=f"{values[native]:.6f}" if native in values else "—"
        flag="合法" if native is not None else "出现，当前不可选"
        opened=[i if i is not None else "跳过",card,refs,flag]
        if not decision:
            opened.extend([answer,"实际选择" if native==row["action"] else "未选"])
        data.append(opened)
    header=["奖励槽","原生奖励卡面","机制索引","可选性"]
    if not decision:
        header.extend(["B-XL 读出","结果"])
    return md_table(header,data)


def reachable(nodes,index):
    visited=set()
    pending=[index]
    while pending:
        key=pending.pop()
        if key in visited or not 0<=key<len(nodes):
            continue
        visited.add(key)
        pending.extend(nodes[key][2])
    return Counter(nodes[n][1] for n in visited)


def map_rows(doc,recovered):
    printable=[]
    for row in doc["run"]["rows"]:
        decision=row.get("ov") or {}
        options=[o for o in decision.get("candidates",[]) if o["action"].startswith("Move")]
        if not options:
            continue
        state=row["ov_pre"]
        nodes=doc["run"]["maps"][row["pre"]["map"]]
        scores=recovered.get(row["step"],{})
        values=dict(zip(scores.get("actions",()),scores.get("logits",()),strict=True))
        desc=[]
        chosen=None
        for option in options:
            key=option["node"]
            pos,room,_=nodes[key]
            counts=reachable(nodes,key)
            ident=option["id"]
            label=f"{tuple(pos)} {ACT_ROOMS.get(room,room)}（精英 {counts['Elite']}、营火 {counts['RestSite']}、商店 {counts['Shop']}、未知 {counts['Unknown']}）"
            if ident in values:
                label+=f" · logit {values[ident]:.4f}"
            desc.append(label)
            if ident==row["action"]:
                chosen=str(tuple(pos))
        printable.append((row["step"],state["act"],state["floor"],state["pos"] or "幕入口"," / ".join(desc),chosen))
    return md_table(("原生步","幕","层","当前节点","公开合法下一节点及下游可达房型数","访问节点"),printable)


def build_page(names,doc):
    case=doc["case"]
    run=doc["run"]
    faces={r["step"]:r["faces"] for r in doc["observed"].get("reward_faces",[])}
    scores={r["step"]:r for r in doc["bxl"]}
    recovery={r["step"]:r for r in doc.get("outside_scores",[])}
    one,two=end_positions(doc)
    start=run["rows"][0]
    out=[f"# {case['case']} · 局外构筑结果", "",f"自然 seed `{case['seed']}` · 第一幕 {one} · 第二幕 {two} · Legacy-A2 / B2-NBC / FULL。","",
         "[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)","",
         f"**开局实际奖励** · {choice_label(names,start,start['menu'][start['action']])} · {delta(names,start['ov_pre'],start['ov_post'])}。 [开局完整菜单](#s0)","",
         "## 地图与逐层结算","",*boss_names(names,doc["observed"]["maps"]),"",timeline(names,doc),"",
         "## 构筑快照","", "下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。","" ]
    for label,state in snapshots(doc):
        out.extend([f"### {label}",""])
        if state is None:
            out.extend(["本局尚未到达该位置。",""])
            continue
        out.extend([f"第 {state['act']} 幕 F{state['floor']}，{inventory(names,state)}。","",
                    f"- **卡牌** · {names.many(state['deck'],True,True)}",
                    f"- **遗物及原生计数** · {relics(names,state)}",""])
    out.extend(["## 真实卡牌奖励","", "B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。","" ])
    for row in run["rows"]:
        step=row["step"]
        if not any(a.startswith("PickCardReward") for a in row["menu"]):
            continue
        s=row["ov_pre"]
        after=row["ov_post"]
        out.extend([f'<a id="s{step}"></a>',f"### 卡奖 · 步 {step} · 第 {s['act']} 幕 F{s['floor']}","",inventory(names,s)+"。","",
                    f"**选前牌组** · {names.many(s['deck'])}","",rewards_table(names,row,faces.get(step),scores.get(step)),"",
                    f"**实际结算** · {delta(names,s,after)}。",""])
        if score:=recovery.get(step):
            if step not in scores:
                logits=mdjoin(f"{i}号 {v:.4f}" for i,v in zip(score["actions"],score["logits"],strict=True))
                out.extend([f"**REP-5 回退 logits** · {logits}。",""])
    out.extend(["## 营火、商店、事件及其他局外菜单","",
        "各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。","" ])
    for row in run["rows"]:
        if any(a.startswith("Move") or a.startswith("PickCardReward") for _,a in legal(row)):
            continue
        step=row["step"]
        s,e=row["ov_pre"],row["ov_post"]
        label=PHASE.get(s["phase"],s["phase"])
        if row["offers"]["event"]:
            label+=f" `{row['offers']['event']}`"
        out.extend([f'<a id="s{step}"></a>',f"### 步 {step} · 第 {s['act']} 幕 F{s['floor']} · {label}","",
                    f"{inventory(names,s)}。","" ])
        if shop:=row["offers"]["shop"]:
            out.extend([shop_rows(names,shop,legal(row)),""])
        for key in ("grant","chest","relic","swap"):
            if row["offers"][key]:
                out.extend([f"- **当时公开的 {key}** · `{as_short(row['offers'][key])}`"])
        out.extend([f"- **可选** · {mdjoin(choice_label(names,row,a) for _,a in legal(row))}",
                    f"- **实际** · {choice_label(names,row,row['menu'][row['action']])}",
                    f"- **结算** · {delta(names,s,e)}",""])
    out.extend(["## 公开路线分叉","",
        "坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。","",map_rows(doc,recovery),""])
    return "\n".join(out)
