"""Human-facing public frames, combat tapes, and static card availability arithmetic."""
from collections import Counter
from itertools import groupby
from math import comb
import re

from review_paths import ARMS
from review_book import LOC, action as base_action, card as base_card, enemy, join, player, stacks, table, tr


def card(c):
    if c["kind"]=="ExpectAFight":
        return "跃跃欲试"+("+"+str(c["level"]) if c["level"] else "")
    return base_card(c)


def short(c):
    name=card(c)
    if c["enchantments"]:
        name+="（"+join(f"{e} {n}" for e,n in c["enchantments"])+"）"
    if c["affliction"]!="None":
        name+=f"（{c['affliction']}）"
    return name


def fee(c):
    if c["base_cost"]==-1 and c["card_type"] in ("Curse","Status"):
        return "不可打出"
    if c["cost"]<0:
        return "X" if c["base_cost"]<0 else str(c["cost"])
    return str(c["cost"])


def description(c):
    kind=c["kind"]
    key="EXPECT_A_FIGHT" if kind=="ExpectAFight" else re.sub(r"(?<=[a-z0-9])(?=[A-Z])","_",kind).upper()
    loc=LOC["cards"]
    value=next((loc[k+".description"] for k in (key,key.removesuffix("_CARD")) if k+".description" in loc),"")
    value=re.sub(r"\[/?[\w-]+\]","",value).replace("\n"," ")
    translated={"Damage":c["damage"] or "若干","Block":c["block"] or "若干",
                "VulnerablePower":2+c["level"] if kind=="Bash" else "若干"}
    # Keep the localized rule without guessing values absent from the native CardFact.
    value=re.sub(r"\{(\w+)(?::[^{}]*)?\}",lambda m:str(translated.get(m[1],"若干")),value).rstrip("。 ")
    specific={"ExpectAFight":"获得格挡，并随力量增加",
              "Bully":"造成伤害，随目标易伤层数增加",
              "PerfectedStrike":"造成伤害，随拥有的打击牌数增加",
              "Infection":"留在手牌时于回合结束造成伤害"}
    value=specific.get(kind,value)
    if "{" in value:
        value=""
    bits=[f"基础{k} {c[field]}" for field,k in (("damage","伤害"),("block","格挡"))
          if c[field] and f"{c[field]}点{k}" not in value]
    if c["replay"]:
        bits.append(f"重放 {c['replay']}")
    if c["base_cost"]>=0 and c["cost"]!=c["base_cost"]:
        bits.append(f"基础费 {c['base_cost']}")
    if c["cost_modifiers"]:
        bits.append(f"原生费用修正 {c['cost_modifiers']}")
    return "，".join(x for x in (value, "，".join(bits)) if x) or "公开牌面未记录额外效果"


def cards(cs,cost=False):
    return join(short(c)+(f"〔{fee(c)} 费〕" if cost and fee(c)!="不可打出" else
                          "〔不可打出〕" if cost else "") for c in cs)


def bag(b):
    names=Counter(short(c) for c,_ in b["bag"])
    return join(short(c)+(f"〔费用 {fee(c)}，修正 {c['cost_modifiers'] or '无'}〕" if names[short(c)]>1 else "")
                +f"×{n}" for c,n in b["bag"])


def potion_names(b):
    return join(f"{tr('potions',p)}〔槽{i}〕" for i,p in zip(b["potion_slots"],b["potions"],strict=True))


def action(b,a):
    if a.startswith("CombatResolveChoice"):
        match=re.search(r"option: Some\((\d+)\)",a)
        ch=b["choice"]
        if match is None:
            return "确认选择或跳过（"+a+"）"
        i=int(match[1])
        name,picked,instance,zone=ch["options"][i]
        label=short(instance) if instance else tr("cards",name)
        effect={"MakeFreeInHand":"令手牌免费","PutBack":"从弃牌堆放回牌顶"}.get(ch["kind"],ch["kind"])
        return f"{effect} → {label}〔选择槽{i}〕"
    try:
        result=base_action(b,a)
    except ValueError:
        return "原生动作 "+a
    if a.startswith("PlayCard"):
        i=int(re.search(r"hand_idx: (\d+)",a)[1])
        c=b["hand"][i]
        result=result.replace(base_card(c)+"〔手",short(c)+"〔手",1)
        if c["target"]=="Random":
            result=result.replace("（无指定目标）","（随机目标）")
    return result


def numbered(board,menu,index):
    return f"#{index} "+action(board,menu[index])


def hand_rows(b):
    return table(["手牌槽","卡牌","当前费用","公开牌面效果"],
                 [(i,short(c),fee(c),description(c)) for i,c in enumerate(b["hand"])])


def board_lines(b,*,hand_table=False,retained=None):
    out=[f"第 {b['round']} 轮，第 {b['turn']} 回合。"+player(b)+
         f"。金币 {b['gold']}，星星 {b['stars']}，遗物 {stacks('relics',b['relics'])}，药水 {potion_names(b)}。",""]
    out.extend(f"- {enemy(e,i)}"+("（HP 已归零，仍占原生槽位）" if e["hp"]<=0 else "")+"。"
               for i,e in enumerate(b["enemies"]))
    out+=["",f"已知牌顶（先抽在前）{cards(b['top'])}。已知牌底（到达底区时先抽在前）{cards(b['bottom'])}。"
          f"未知抽牌堆多重集 {bag(b)}。","",
          f"弃牌堆 {cards(b['discard'])}。消耗堆 {cards(b['exhaust'])}。打出区 {cards(b['play'])}。",""]
    if retained is not None:
        out += [f"上轮原生抽牌前 C 中保留的手牌为 {cards(retained)}。",""]
    if hand_table:
        out+=hand_rows(b)
    else:
        out += [f"当前手牌（按槽）{cards(b['hand'],cost=True)}。",""]
    if b["choice"]:
        ch=b["choice"]
        out += [f"待结算选择 {ch['kind']}，须选择 {ch['min']} 到 {ch['max']} 项。",""]
    return out


def entrance(data):
    e=data["entry"]
    q=e["job"]
    maximum,gold,relics,potions=e["before"]
    return (f"世界 {q['seed']}，第 {q['floor']} 层 · {tr('encounters',q['enc'])}（{q['enc']}）。"
            f"入口 HP {e['entry']}/{maximum}，金币 {gold}，遗物 {stacks('relics',relics)}，"
            f"药水 {join(tr('potions',p) for p in potions)}。"), cards(e["deck"])


def draw_example(b,limit):
    """Example without intervening moves, shuffle, or hand-limit disruption."""
    known=Counter(short(c) for c in b["top"][:limit])
    middle=Counter()
    for c,n in b["bag"]:
        middle[short(c)]+=n
    total=middle.total()
    draws=min(max(limit-len(b["top"]),0),total)
    known.update(short(c) for c in b["bottom"][:max(limit-len(b["top"])-draws,0)])
    minimum=known+Counter({name:max(0,n+draws-total) for name,n in middle.items()})
    uncertain=next(((a,n,c,m) for a,n in sorted(middle.items()) for c,m in sorted(middle.items())
                    if a<c and not minimum[a] and not minimum[c] and 1<draws<total),None)
    pair=None
    if uncertain:
        a,n,c,m=uncertain
        den=comb(total,draws)
        num=den-comb(total-n,draws)-comb(total-m,draws)+comb(total-n-m,draws)
        pair=(a,c,num,den)
    return minimum,min(limit,len(b["top"])+total+len(b["bottom"])),pair


def counted(counter):
    return join(f"{name}×{n}" for name,n in sorted(counter.items()) if n)


def draw_examples(b):
    details=[]
    for limit,title in ((5,"下一回合"),(10,"接下来两回合合计")):
        minimum,used,pair=draw_example(b,limit)
        s=f"- **{title}的条件下界**　按合计抽 {limit} 张，当前抽牌堆能提供其中 {used} 张。确定至少可得 {counted(minimum)}。"
        if used<limit:
            s+="剩余额度需进入洗牌或其他机制，未计入这个下界。"
        if pair:
            a,c,n,d=pair
            s+=f"示例组合「{a}＋{c}」在此次未知中段抽取都至少出现一张的条件概率为 {n}/{d}（{n/d:.1%}）。"
        details.append(s)
    return details


def static_draw_lines(b):
    status=[]
    for k,v in b["powers"]:
        if any(s in k.lower() for s in ("draw","keep","retain","stampede")):
            status.append(tr("powers",k)+(f" {v}" if v is not None else ""))
    condition=("若从当前公开抽牌堆开始，途中没有额外抽牌、牌区移动、重排或手牌上限截断，"
               "并将未知中段视为等可能无放回抽样，可作下面两个计数。")
    return ["**公开可得性。** "+condition,"",*draw_examples(b),"",
            "实际跨轮保证须在行动确定后重新核对。保留、回合开始抽牌修正、洗牌、造牌、将牌放回牌顶、禁止抽牌都可能改变计数。"
            +(f"当前可见相关能力为 {join(status)}。" if status else ""), ""]


def forecast(packet):
    if not isinstance(packet,dict) or "draw" not in packet:
        return "原生抽牌前探针没有公开口径，原因 "+str(packet.get("missing") if packet else "未发出探针")+"。"
    n,k=packet["bag"]
    d,j=packet["shuffle"]
    guaranteed=[]
    uncertain=[]
    for g in packet["groups"]:
        qtd=g["retained"]+g["top"]+g["bottom"]+max(0,g["middle"]+k-n)+max(0,g["discard"]+j-d)
        suffix=f"（其中已保留 {g['retained']}）" if g["retained"] else ""
        if qtd:
            guaranteed.append(f"{short(g['card'])}至少 {qtd} 张"+suffix)
        else:
            uncertain.append(f"{short(g['card'])} {g['prob']:.1%}")
    return (
        f"经原生下轮启动探针，基础请求抽 {packet['draw']} 张，已有保留 {packet['retained']} 张；"
        f"实际可分配顶区 {packet['guaranteed_top']}，未知中段 {k}/{n}，底区 {packet['guaranteed_bottom']}，"
        f"弃牌洗入 {j}/{d}。报告类型 {len(packet['groups'])}/{packet['available_types']}。"
        f"在该口径下确定可得 {join(guaranteed)}，其余已报告单牌至少一张的条件概率 {join(uncertain)}。"
        +("启动还有未解析的分支 "+str(packet["missing"])+"。" if packet.get("missing") else "")
    ).replace("；","，")


def delta(before,after,ids=None):
    changes=[]
    for key,name in (("hp","HP"),("max_hp","上限HP"),("block","格挡"),("energy","能量"),("stars","星星"),("gold","金币")):
        if before[key]!=after[key]:
            changes.append(f"{name} {before[key]}→{after[key]}")
    if before["powers"]!=after["powers"]:
        changes.append("玩家能力 "+stacks("powers",before["powers"])+" → "+stacks("powers",after["powers"]))
    if before["relics"]!=after["relics"]:
        changes.append("玩家遗物 "+stacks("relics",before["relics"])+" → "+stacks("relics",after["relics"]))
    if ids and ids[0] is not None and ids[1] is not None and ids[0]!=ids[1]:
        changes.append("敌方实体阵容变为 "+join(enemy(e,i) for i,e in enumerate(after["enemies"])))
    else:
        for i,(a,b) in enumerate(zip(before["enemies"],after["enemies"])):
            if a!=b:
                changes.append(enemy(b,i)+f"（此前 HP {a['hp']}，格挡 {a['block']}）")
        if len(before["enemies"])!=len(after["enemies"]):
            changes.append("敌方阵容变为 "+join(enemy(e,i) for i,e in enumerate(after["enemies"])))
    if before["potions"]!=after["potions"] or before["potion_slots"]!=after["potion_slots"]:
        changes.append("药水 "+potion_names(before)+" → "+potion_names(after))
    labels=(("hand","手牌"),("discard","弃牌"),("exhaust","消耗"),("play","打出区"),
            ("top","已知顶"),("bottom","已知底"),("bag","未知抽牌"))
    for key,name in labels:
        x,y=before[key],after[key]
        if x==y:
            continue
        if key in ("top","bottom"):
            changes.append(name+" "+cards(x)+" → "+cards(y))
            continue
        def multiset(zone):
            xs=Counter()
            if key=="bag":
                for c,n in zone:
                    xs[short(c)]+=n
            else:
                for c in zone:
                    name=short(c)
                    if key=="hand":
                        name+=f"〔{fee(c)}〕"
                    xs[name]+=1
            return xs
        a,b=multiset(x),multiset(y)
        for sign,count in (("＋",b-a),("－",a-b)):
            if count:
                changes.append(name+sign+counted(count))
        if x!=y and a==b:
            changes.append(name+"次序或原生实例属性变化")
    if before["choice"]!=after["choice"]:
        if after["choice"]:
            changes.append("需选择 "+str(after["choice"]["kind"]))
        elif before["choice"]:
            changes.append("选择结算")
    return "，".join(changes) or "所列公开属性无变化"


def final_step(b,f):
    outcome="获胜，战后可兑现治疗已计入" if f["win"] else "玩家死亡"
    return f"战斗结束，{outcome}。玩家 HP {b['hp']}→{f['hp']}（入口 {f['entry']}），全场耗药 {f['potions']}。"


def route(data,arm):
    side=data["full"][arm]
    w=side["run"]
    f=side["verified"]["fight"]
    rows=w["rows"]
    boundaries=dict(f["cs"])
    observed=w["future_history"]
    assert len(boundaries)==len(observed)
    packets=dict(zip(boundaries,observed,strict=True))
    out=[f"## {arm} 逐回合实录",""]
    for n,group in groupby(range(len(rows)),key=lambda i:rows[i]["board"]["round"]):
        steps=list(group)
        start=steps[0]
        b=rows[start]["board"]
        prev=boundaries.get(start-1)
        out += [f"### {arm} · 第 {n} 轮","",*board_lines(b,retained=prev["hand"] if prev else None)]
        trace=[]
        tails=[]
        for i in steps:
            row=rows[i]
            b=row["board"]
            nxt=rows[i+1] if i+1<len(rows) else None
            c=boundaries.get(i)
            if not nxt:
                change=final_step(b,f)
            elif c:
                change=delta(b,c)+"。到达抽牌前 C。"
            else:
                change=delta(b,nxt["board"],(row["enemy_ids"],nxt["enemy_ids"]))+"。"
            trace.append([i,f"#{row['native']} "+action(b,row["action"]),change])
            if c and nxt:
                tails += [f"**步 {i} 敌方结算后**　"+player(c)+"。"+join(enemy(e,j) for j,e in enumerate(c["enemies"]))+"。","",
                          f"实际留在手牌区 {cards(c['hand'])}。本 C 的已知顶 {cards(c['top'])}、已知底 {cards(c['bottom'])}、"
                          f"未知中段 {bag(c)}、弃牌 {cards(c['discard'])}、消耗 {cards(c['exhaust'])}。","",
                          "**事后查到的开轮变化**　"+delta(c,nxt["board"])+"。","",
                          "**只用公开信念的抽牌口径**　"+forecast(packets[i])+"",""]
        out+=table(["战斗步","实际动作","该动作和自动效果后的公开变化"],trace)
        out+=tails
    return out
