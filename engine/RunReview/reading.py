"""Resolve physical menu slots using only the public board that produced that menu."""
import re
from collections import Counter
from collect import REPO, read

LOC={k:read(REPO/"localization_zhs"/(k+".json")) for k in ("cards","potions","relics","monsters","encounters","events")}

def name(id,kind="cards"):
    if kind=="monsters" and id.startswith('MonsterId("'):
        id=id.removeprefix('MonsterId("').removesuffix('")')
    key=re.sub(r"(?<=[a-z0-9])(?=[A-Z])","_",id).upper()
    cn=LOC[kind].get(key+(".name" if kind=="monsters" else ".title"))
    if not cn and kind=="cards" and key.endswith("_CARD"):
        cn=LOC[kind].get(key[:-5]+".title")
    return f"{cn}（{id}）" if cn and cn!=id else id

def card(c):
    return name(c[0])+("+"+str(int(c[1])) if c[1] else "")

def deck(cards):
    counts=Counter(card(c) for c in cards)
    return "、".join(k+(f" ×{v}" if v>1 else "") for k,v in counts.items())

def number(action,key):
    m=re.search(r"\b"+key+r": (?:Some\()?(-?\d+)",action)
    return int(m[1]) if m else None

def stage_move(x,col):
    pos=dict(x["offers"]["map_moves"]).get(col)
    if pos is None:return f"列 {col}"
    node=x["map"][pos]
    return f"({node[0][0]},{node[0][1]}) {node[1]}"

def action(x,raw=None):
    a=raw or x["action"]
    k=a.split(" ")[0];i=number(a,"idx");o=x.get("offers",{});b=x.get("board",{})
    if k=="Move":return "走向 "+stage_move(x,number(a,"col"))
    if k=="PlayCard":
        c=b["hand"][number(a,"hand_idx")]
        t=number(a,"target")
        return card(c)+(f" → {name(b['enemies'][t]['kind'],'monsters')}[{t}]" if t is not None and t<len(b["enemies"]) else "")
    if k=="EndTurn":return "结束回合"
    if k in ("DrinkPotion","DiscardPotion","UsePotionOutOfCombat"):
        # Physical actions enumerate the dense potion vector. slots records stable belt positions.
        slot=number(a,"potion_slot")
        t=number(a,"target")
        return ("丢弃 " if k=="DiscardPotion" else "使用 ")+name(x["potions"][slot],"potions")+(f" → 目标 {t}" if t is not None else "")
    if k=="CombatResolveChoice":
        n=number(a,"option")
        return "选择 "+(str(b["choice"]["options"][n][0]) if n is not None else "跳过")
    if k=="PickCardReward":return "选择 "+(card(o["cards"][i]) if i is not None else "跳过")
    if k in ("TakeReward","SkipReward"):return ("领取 " if k=="TakeReward" else "跳过 ")+str(dict(o["rewards"])[i])
    if k=="RestOption":return "篝火 "+o["rest"][i]
    if k=="EventChoice":return str(o["event"])+" → "+str(o["options"][i][0])+" / "+str(o["options"][i][1])
    if k=="PickBossRelic":return "选择 "+name(o["boss_relics"][i],"relics")
    if k in ("UpgradeDeckCard","TransformDeckCard","RemoveDeckCard","ShopRemoveCard"):
        ix=number(a,"deck_idx") if k=="ShopRemoveCard" else i
        return {"UpgradeDeckCard":"升级 ","TransformDeckCard":"转化 ","RemoveDeckCard":"删除 ","ShopRemoveCard":"商店删除 "}[k]+card(x["deck"][ix])
    if k in ("ShopBuyCard","ShopBuyRelic","ShopBuyPotion"):
        key={"ShopBuyCard":"cards","ShopBuyRelic":"relics","ShopBuyPotion":"potions"}[k]
        item,price,*_=o["shop"][key][i]
        return "购买 "+(card([item["kind"],item["level"]]) if key=="cards" else name(item,key))+f"（{price} 金）"
    if k=="LeaveShop":return "离开商店"
    return a

def snap(x):
    return {k:x[k] for k in ("act","floor","hp","max","gold","deck","relics","potions","slots","route","run_inventory") if k in x}

def delta(x):
    writes=x.get("writes",[])
    loss=sum(max(0,b-a) for t,b,a,*_ in writes if t=="rep9d_hp")
    heal=sum(max(0,a-b) for t,b,a,*_ in writes if t=="rep9d_hp")
    # Positive enemy decreases are clamped to the observed target's actual HP.
    dmg=sum(max(0,b-max(0,a)) for t,b,a,*_ in writes if t not in ("player","rep9d_hp"))
    return dmg,loss,heal
