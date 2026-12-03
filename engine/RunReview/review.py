"""Render all 623 physical decisions as named choices, chronological turns and resource changes."""
from collections import Counter
from itertools import groupby
from collect import *
from reading import action, card, deck, delta, name, snap, stage_move

def compact_offer(o):
    o={k:v for k,v in o.items() if v not in (None,[],{})}
    if o.get("shop"):
        shop=dict(o["shop"])
        shop["cards"]=[([c["kind"],c["level"]] if c else None,price,sale) for c,price,sale in shop["cards"]]
        o["shop"]=shop
    return o

def items(xs):return "、".join(xs) if xs else "空"

def gear(s):
    text=[f"HP {s['hp']}/{s['max']}，金币 {s['gold']}，牌组 {len(s['deck'])} 张。",
            "牌组："+deck(s["deck"])+"。",
            "遗物："+items([name(k,"relics")+(f" [{v}]" if v is not None else "") for k,v in s["relics"]])+"。",
            "药水："+items([f"槽 {slot} "+name(k,"potions") for slot,k in zip(s["slots"],s["potions"],strict=True)])+"。"]
    if "run_inventory" in s:
        inv=s["run_inventory"]
        text.append("局外携带的药水："+items([f"槽 {slot} "+name(k,"potions") for slot,k in zip(inv["slots"],inv["potions"],strict=True)])+"。")
    return text

def resource_changes(x,y):
    changes=[]
    for field,label,func in (("deck","牌组",card),("relics","遗物",lambda a:name(a[0],"relics")),("potions","药水",lambda a:name(a,"potions"))):
        a=Counter(func(v) for v in x[field]);b=Counter(func(v) for v in y[field])
        for mark,d in (("+",b-a),("−",a-b)):
            if d:changes.append(label+mark+"、".join(k+(f" ×{n}" if n>1 else "") for k,n in d.items()))
    return changes

def effect(x,next_x):
    _,loss,heal=delta(x)
    dmg=Counter()
    for t,b,a,_,_,_ in x["writes"]:
        if t not in ("rep9d_hp","player") and b>a:dmg[t]+=b-max(0,a)
    parts=[f"{t} −{n} HP" for t,n in dmg.items()]
    if loss:parts.append(f"玩家 −{loss} HP")
    if heal:parts.append(f"治疗 +{heal}")
    b=x["board"];after=x["after"]
    if after["phase"]=="Combat":
        for key,label in (("block","格挡"),("energy","能量")):
            if b[key]!=after[key]:parts.append(f"{label} {b[key]}→{after[key]}")
        if b["powers"]!=after["powers"]:
            old=dict(b["powers"]);new=dict(after["powers"])
            parts.extend(f"{k} {old.get(k,0)}→{new.get(k,0)}" for k in dict.fromkeys([*old,*new]) if old.get(k)!=new.get(k))
        if next_x and "board" in next_x and x["action"]!="EndTurn":
            prev=Counter(card(c) for c in b["hand"]);nxt=Counter(card(c) for c in next_x["board"]["hand"])
            parts.extend("入手 "+k+(f" ×{n}" if n>1 else "") for k,n in (nxt-prev).items())
        if next_x and "board" in next_x:
            later=next_x["board"]["enemies"]
            for i,e in enumerate(later):
                prev=b["enemies"][i] if i<len(b["enemies"]) else None
                title=f"{name(e['kind'],'monsters')}[{i}]"
                if prev is None or prev["kind"]!=e["kind"]:
                    parts.append(f"敌方槽 {i} 出现 {title}（{e['hp']} HP）")
                    continue
                if prev["hp"]<e["hp"]:parts.append(f"{title} HP {prev['hp']}→{e['hp']}")
                if prev["block"]!=e["block"]:parts.append(f"{title} 格挡 {prev['block']}→{e['block']}")
                old,new=dict(prev["powers"]),dict(e["powers"])
                parts.extend(f"{title} {k} {old.get(k,0)}→{new.get(k,0)}" for k in dict.fromkeys([*old,*new]) if old.get(k)!=new.get(k))
    else:parts.append(f"转入 {after['phase']}，HP {after['hp']}")
    return "，".join(parts) or "公开 HP、格挡及能量无变化"

def main():
    row=zipped(LOG/"donor-observed.json.gz");d=row["detail"]
    term=read(LOG/"terminal-inventory.json")
    terminal=dict(act=term["act"],floor=term["floor"],hp=term["hp"],max=term["max_hp"],gold=term["gold"],
        deck=[[c["kind"],c["level"]] for c in term["deck"]],relics=term["relics"],potions=term["potions"],
        slots=term["potion_slots"],route=term["route"])
    unopened={p["step"]:p for p in read(OUT/"unopened-card-packs.json")}
    settled={g["floor"]:g for g in row["settled"]}
    intro=["# REP-10A.1　U4096 首胜逐层复盘","",
        "这是训练供体世界 `4015134112` 的一次自然 A10 NoSL 开局。冻结 U4096 与 REP-5 用预定 Actor 随机种子 4015134112、温度 1.5 完成 623 个合法动作。原生指纹 `518f672ec4cd394d`，四个 Boss 全部击破，终局 Victory，剩余 22 HP。","",
        "按原生动作顺序阅读。地图坐标为（列，幕内行），楼层为全局层数。手牌括号内是当时费用，牌名后的 +1 表示升级。每回合列出首次玩家决策前的敌方意图与手牌，动作后列出实际 HP 写入和公开状态变化。敌方扣血按剩余 HP 封顶；玩家治疗与累计损血分列。回合中每次决策完整手牌、能量与意图可在该战斗的 JSON 中核对。","",
        "第 4 层花 85 金购入究极打击（UltimateStrike）。第 7 层异蛙寄生虫战从 81 HP 降至 18，第 10 层精英战从 50 降至 17。第 8、11 层的休息接在这两战之后。到第 15 层，休息先将 HP 从 55 提至 90，下一次地图移动及 Boss 入场结算后达到 107/107。","",
        "第二幕第 28 层精英战从 98 HP 降到 31，第 29 层商店删除一张防御。第三幕第 45 层拆卸（Dismantle）结束试验体战，第 46 层由究极打击击破永世沙漏。战斗入口记录同时保留局外携带和实战药水栏，后者包含战斗生成的药水形状的石头（PotionShapedRock）。","",
        "[逐层资源账本](../experiments/m1-rep-10a1/floors.json) · [三幕地图与连边](../experiments/m1-rep-10a1/maps.json) · [四个 Boss 入口与幕末构筑](../experiments/m1-rep-10a1/builds.json) · [逐卡原生属性与附魔](../experiments/m1-rep-10a1/build-card-details.json) · [全部局外菜单与选择](../experiments/m1-rep-10a1/outside-actions.json)",""]
    md=[];floors=[];builds={};outside=[];maps={};covered=[]
    for (act,fl),grp in groupby(d,key=lambda x:(x["act"],x["floor"])):
        g=list(grp);start=g[0];last=g[-1];post=snap(d[last["i"]+1]) if last["i"]+1<len(d) else terminal
        # A Move belongs to the departing floor. Its arrival can trigger HP changes.
        room_end=snap(last) if last["action"].startswith("Move") else post
        f=dict(act=act,floor=fl,coordinate=(start["route"] or [None])[-1],first_step=start["i"],last_step=last["i"],
                entry=snap(start),room_end=room_end,after_last_action=post)
        floors.append(f)
        if not md or start["i"]==next(x["i"] for x in d if x["act"]==act):md.extend([f"## 第 {act} 幕",""])
        md.extend([f"### 第 {fl} 层"+(" · 幕入口" if not start["route"] else "")+"","",
                   f"所在坐标 {f['coordinate'] or '起点'}。本层处理前后 HP {start['hp']}/{start['max']} → {room_end['hp']}/{room_end['max']}，金币 {start['gold']} → {room_end['gold']}。",""])
        battle=[x for x in g if "board" in x]
        if battle:
            s=settled[fl];en=battle[0];fb=dict(encounter=s["enc"],room=s["room"],boss=s["boss"],entry=snap(en),settled=s,turns=[])
            sums=[sum(delta(x)[i] for x in battle) for i in range(3)]
            assert s["hp"]-s["entry"]==sums[2]-sums[1]
            f["combat"]=dict(enc=s["enc"],hp_in=s["entry"],hp_out=s["hp"],loss=sums[1],heal=sums[2],drinks=s["potions"],rounds=battle[-1]["board"]["round"])
            md.extend([f"**{name(s['enc'],'encounters')}**（{s['room']}），入场 {s['entry']} HP，结算 {s['hp']} HP。累计扣血 {sums[1]}，治疗 {sums[2]}，消耗药水 {s['potions']} 瓶，共 {f['combat']['rounds']} 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/{fl:02}.json)",""])
            if s["boss"]:
                builds["boss"+str(s["boss"])]=snap(en)
                md.extend(["**Boss 入口构筑**","",*["- "+v for v in gear(snap(en))],""])
            for turn,steps in groupby(battle,key=lambda x:x["board"]["round"]):
                steps=list(steps);b=steps[0]["board"]
                ints="；".join(f"{name(e['kind'],'monsters')} {e['hp']}/{e['max_hp']} HP，{e['intent'] or '无'}"+(f" {e['attack'][0]}×{e['attack'][1]}" if e["attack"] else "") for e in b["enemies"] if e["hp"]>0)
                md.extend([f"**回合 {turn}**　能量 {b['energy']}，格挡 {b['block']}。手牌："+"、".join(f"{card(c)}（{c[2]}）" for c in b["hand"])+"。",f"敌方：{ints}。",""])
                t=dict(round=turn,steps=[]);fb["turns"].append(t)
                for x in steps:
                    i=x["i"];desc=action(x);effects=effect(x,d[i+1] if i+1<len(d) else None)
                    md.append(f"- `{i+1}` {desc}。{effects}。")
                    post_board=d[i+1].get("board") if i+1<len(d) and d[i+1]["enc"]==x["enc"] else None
                    t["steps"].append(dict(step=i+1,physical=x["native"],action=x["action"],readable=desc,actual=effects,
                        hp=x["hp"],board=x["board"],writes=x["writes"],after=x["after"],
                        hand_after=post_board["hand"] if post_board else None,
                        enemies_after=post_board["enemies"] if post_board else None))
                    covered.append(i)
                md.append("")
            pretty(OUT/"fights"/f"{fl:02}.json",fb)
        order=[]
        for x in g:
            if "board" in x:continue
            i=x["i"];o=x.get("offers",{});desc=action(x);y=d[i+1] if i+1<len(d) else terminal
            info=[];a=x["action"]
            if o.get("map_moves"):
                versions=maps.setdefault(str(act),[])
                if not versions or versions[-1]["nodes"]!=x["map"]:
                    versions.append(dict(first_step=i+1,nodes=x["map"]))
                info.append("可达 "+" / ".join(stage_move(x,c) for c,_ in o["map_moves"]))
            if o.get("cards"):info.append("候选 "+items([card(c) for c in o["cards"]])+" / 跳过")
            if i in unopened:info.append("原局未打开；另行从同一物理历史领取后显示 "+items([card(c) for c in unopened[i]["cards"]]))
            if o.get("options"):info.append("选项 "+" / ".join(str(v[0]) for v in o["options"]))
            if o.get("boss_relics"):info.append("候选 "+items([name(k,"relics") for k in o["boss_relics"]]))
            if o.get("rest"):info.append("选项 "+" / ".join(o["rest"]))
            if x["hp"]!=y["hp"] or x["max"]!=y["max"]:info.append(f"HP {x['hp']}/{x['max']}→{y['hp']}/{y['max']}")
            if x["gold"]!=y["gold"]:info.append(f"金币 {x['gold']}→{y['gold']}")
            info.extend(resource_changes(x,y))
            order.append(f"- `{i+1}` {desc}"+("。"+"；".join(info) if info else "")+"。")
            outside.append(dict(step=i+1,act=act,floor=fl,phase=x["phase"],physical=x["native"],action=a,readable=desc,
                 full_menu=x["menu"],offers=compact_offer(o),effects=info))
            covered.append(i)
        if order:md.extend(["**局外行动**","",*order,""])
        if last["i"]==len(d)-1 or post["act"]!=act:
            builds["act"+str(act)+"_end"]=post
            md.extend([f"**第 {act} 幕结束时的构筑**","",*["- "+v for v in gear(post)],""])
    assert sorted(covered)==list(range(623)) and len(settled)==23 and len(builds)==7
    pretty(OUT/"floors.json",floors);pretty(OUT/"builds.json",builds)
    pretty(OUT/"outside-actions.json",outside);pretty(OUT/"maps.json",maps)
    (REPO/"docs/m1-rep-10a1-first-clear-review.md").write_text("\n".join(intro+md),encoding="utf8")

if __name__=="__main__":main()
