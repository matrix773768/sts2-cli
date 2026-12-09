"""Readable projections of archived public facts for human review."""
from collections import Counter
import json
import os
from pathlib import Path
import re

from review_job import ASSET, HERE, REPO, pin, read, sha

GAME = ASSET/"engine-builds/rep12a1-v1/simulation/crates"
CARDS = GAME/"sts2-content/src/cards"
ENEMY_SOURCE = GAME/"sts2-content/src/monsters/act2_hive.rs"
ACT_ROOMS = {"Weak":"弱怪", "Normal":"普通", "Monster":"普通战斗", "Elite":"精英", "Boss":"Boss",
             "RestSite":"营火", "Shop":"商店", "Treasure":"宝箱", "Event":"事件", "Ancient":"Ancient",
             "Unknown":"未知", "Special":"特殊"}
PHASE = {"MapChoice":"地图", "CardReward":"卡牌奖励", "Rewards":"战后奖励", "RestSite":"营火",
         "Shop":"商店", "Event":"事件", "BossRelic":"Boss 奖励", "Treasure":"宝箱", "DeckSelection":"牌组选择"}
NATIVE_SUMMARIES = {
    "ArrowStab":"攻击单个敌人。有箭且手牌有空位时，可从弃牌堆选一张 Shoot 牌入手。",
    "AshenStrike":"攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。",
    "BodySlam":"以当前格挡为基础伤害攻击单个敌人。",
    "Breakthrough":"先失去 1 HP，再伤害所有敌人。",
    "Bully":"攻击单个敌人。按目标每层易伤追加 2 点伤害，升级后追加 3 点。",
    "CalcifyCard":"自身获得 4 层 Calcify，升级后 6 层。该能力给自己的 Osty 攻击加伤。",
    "Cinder":"攻击单个敌人，再随机消耗手中一张牌。",
    "ColossusCard":"获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。",
    "Conflagration":"伤害所有敌人 4 次，升级后 5 次。",
    "CosmicIndifference":"获得格挡，从弃牌堆选一张牌放到抽牌堆顶。",
    "DrumOfBattleCard":"抽 2 张牌。此牌被消耗时获得 2 能量，升级后获得 3 能量。",
    "ExpectAFight":"获得 15 格挡，升级后 20。手中非 X 费攻击费用降低 1，持续到其被打出。",
    "Fear":"攻击并对目标施加 1 层易伤，升级后施加 2 层。",
    "Feed":"攻击单个敌人。触发致命时增加 3 点最大 HP，升级后增加 4 点。",
    "ForgottenRitual":"本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。",
    "Invoke":"下一回合获得 2 点召唤和 2 能量，升级后两者各为 3。",
    "NotYet":"恢复 10 HP，升级后恢复 13 HP。",
    "PerfectedStrike":"攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。",
    "Pyre":"增加 1 点最大能量，升级后增加 2 点。",
    "Rummage":"抽 3 张牌，升级后抽 4 张，再加入一张 Sadness 到手牌。",
    "RuptureCard":"在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。",
    "SetupStrikeCard":"攻击并在本回合获得 3 力量，升级后为 4。",
    "Severance":"攻击单个敌人，并向手牌、弃牌堆、抽牌堆各加入一张 Soul，抽牌堆位置随机。",
    "Stoke":"消耗手牌，随后按消耗张数生成该职业的牌。升级后生成牌升级。",
    "Taunt":"获得格挡，对目标施加 1 层易伤，升级后施加 2 层。",
    "Thrash":"攻击目标两次。随机消耗手中另一张攻击，并把该攻击的折算伤害并入本张牌的后续伤害。",
    "Unrelenting":"攻击单个敌人，使下一张攻击免费。",
    "WahHammer":"单体攻击，伤害按当前卡面结算。",
    "Wisp":"获得 1 能量。",
}
FOOL_HANDLERS = {"ArrowStab":("arrows","play_arrow_stab"), "Rummage":("basic","play_rummage"),
                 "WahHammer":("basic","play_single_attack")}


def snake(value):
    once = re.sub(r"([A-Z]+)([A-Z][a-z])",r"\1_\2",value)
    return re.sub(r"([a-z\d])([A-Z])",r"\1_\2",once).upper()


def clean(value):
    return str(value).replace("|","\\|").replace("\r","").replace("\n"," ")


def md_table(headers, rows):
    return "\n".join(["| "+" | ".join(headers)+" |", "| "+" | ".join("---" for _ in headers)+" |",
                      *("| "+" | ".join(clean(c) for c in r)+" |" for r in rows)])


def mdjoin(items, separator="、"):
    return separator.join(str(x) for x in items) or "无"


def path_link(path, parent):
    return Path(os.path.relpath(path,parent)).as_posix()


def fields(value):
    return mdjoin(f"{k}={v}" for k,v in value)


def monster_id(value):
    return value.removeprefix('MonsterId("').removesuffix('")')


def as_short(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"))


def action_index(action):
    match=re.search(r"\b(?:idx|deck_idx|hand_idx|potion_slot|slot|col): (?:Some\()?(\d+)",action)
    return int(match[1]) if match else None


def legal(row):
    return [(i,a) for i,a in enumerate(row["menu"]) if i!=row["mask"]]


class Names:
    """Chinese titles are a lookup aid. Mechanics come from the frozen native engine."""
    def __init__(self):
        folder=REPO/"localization_zhs"
        self.lang={k: read(folder/f"{k}.json") for k in ("cards","monsters","encounters","relics","potions","powers")}
        self.core=GAME/"sts2-core/src/card_ids_generated.rs"
        self.game_ids=dict(re.findall(r'Self::(\w+)\s*=>\s*"([A-Z][A-Z0-9_]+)"',self.core.read_text("utf8")))
        self.handlers={}
        paths=[*sorted(p for p in CARDS.glob("*/*.rs") if p.stem not in {"test","tests","mod"}),
               CARDS/"status_specs_generated.rs",CARDS/"ironclad_basic.rs"]
        for path in paths:
            code=path.read_text("utf8")
            for match in re.finditer(r"CardSpec\s*\{\s*id:\s*CardId::(\w+)\s*,",code):
                name = match[1]
                self.handlers.setdefault(name,(path,code,code.count("\n",0,match.start())+1))

    def name(self, category, ident, field="title", with_id=False):
        key=snake(ident)
        raw=self.lang[category]
        candidates=[key]
        if category=="cards":
            candidates=[self.game_ids.get(ident,key),key]
            candidates += [s.removesuffix("_CARD").removesuffix("_POWER") for s in candidates]
        label=next((raw[f"{x}.{field}"] for x in candidates if f"{x}.{field}" in raw),None)
        if category=="cards" and not label and ident in {"StrikeIronclad","DefendIronclad"}:
            label=raw.get("STRIKE.title" if ident=="StrikeIronclad" else "DEFEND.title")
        return (f"{label}（`{ident}`）" if with_id else label) if label else f"`{ident}`"

    def card(self, card, detailed=False, with_id=False):
        if isinstance(card,str):
            return self.name("cards",card,with_id=with_id)
        level=card["level"]
        name=self.name("cards",card["kind"],with_id=with_id)
        label=name+("+" if level==1 else f"+{level}" if level else "")
        more=[]
        if detailed:
            more.append(f"费 {card['cost']}" if card["cost"]>=0 else f"原生费用 {card['cost']}")
            if card["cost"]!=card["base_cost"]:
                more.append(f"基础费 {card['base_cost']}")
        if card["enchantments"]:
            more.append(f"附魔 {fields(card['enchantments'])}")
        if card["affliction"]!="None":
            more.append(f"诅咒修正 {card['affliction']}")
        if detailed:
            more += [f"伤害字段 {card['damage']}"] if card["damage"] else []
            more += [f"格挡字段 {card['block']}"] if card["block"] else []
            if card["variables"]:
                more.append(f"变量 {fields(card['variables'])}")
            if card["replay"]:
                more.append(f"重放 {card['replay']}")
            if card["cost_modifiers"]:
                more.append(f"费用修正 `{as_short(card['cost_modifiers'])}`")
            if card["keywords"]!="None":
                more.append(f"{card['keywords']}")
        return label+(f"〔{'，'.join(more)}〕" if more else "")

    def many(self, cards, detailed=False, with_id=False):
        counts=Counter(self.card(card,detailed,with_id) for card in cards)
        return mdjoin(f"{name} ×{n}" if n>1 else name for name,n in counts.items())

    def enemy(self, enemy):
        return self.name("monsters",monster_id(enemy),"name",True)

    def encounter(self, encounter):
        return self.name("encounters",encounter,with_id=True)

    def relic(self, name):
        return self.name("relics",name)

    def potion(self, name):
        return self.name("potions",name)

    def effect(self, kind):
        facts=self.handlers.get(kind)
        if facts is None:
            return None
        path,code,spec_line=facts
        if handler:=FOOL_HANDLERS.get(kind):
            path= CARDS/"fool"/(handler[0]+".rs")
            code=path.read_text("utf8")
            play=re.search(r"^pub\(crate\) fn "+handler[1]+r"\(",code,re.M)
            return path,code.count("\n",0,play.start())+1,NATIVE_SUMMARIES[kind]
        funcs=list(re.finditer(r"^pub(?:\(crate\))? fn (play_\w+)\(",code,re.M))
        if not funcs:
            return path,spec_line,None
        play=next((m for m in funcs if m[1] == "play_"+path.stem),funcs[0])
        block=re.search(r"((?:^///[^\n]*\n)+)(?:^#\[[^\n]*\]\n)*\Z",code[:play.start()],re.M)
        docs=re.findall(r"^///(?: ?)(.*)$",block[1],re.M) if block else []
        paragraph=[]
        for line in docs:
            if not line.strip() and paragraph:
                break
            if line.strip():
                paragraph.append(line.strip())
        brief=" ".join(paragraph)
        brief=re.split(r"\s*(?:Bead|Mirrors |Python parity|sts2-rl-agent)",brief,maxsplit=1)[0].rstrip()
        if len(brief)>310 or re.search(r"v0\.\d+|GH #|prior|stub",brief,re.I):
            brief=None
        if "V0_113_0" in code:
            brief=None
        return path,code.count("\n",0,play.start())+1,NATIVE_SUMMARIES.get(kind,brief)


def inventory(names, state):
    return (f"HP {state['hp']}/{state['max']}，金币 {state['gold']}，药水 "
            f"{mdjoin(f'{i}号 {names.potion(p)}' for i,p in zip(state['potion_slots'],state['potions'],strict=True))}，"
            f"{len(state['deck'])} 张牌 / {sum(c['level']>0 for c in state['deck'])} 张已升级，{len(state['relics'])} 件遗物")


def relics(names, state):
    return mdjoin(f"{names.relic(k)}〔计数 {n if n is not None else '—'}{'，当前停用' if not a else ''}〕"
                  for k,n,a in state["native_counters"])


def bag(names, board):
    return mdjoin(f"{names.card(c,True)} ×{n}" for c,n in board["bag"])


def enemies(names, board):
    if board is None:
        return "结算后无活动战场"
    return mdjoin(f"{i}号 {names.enemy(e['kind'])} {e['hp']}/{e['max_hp']} HP，格挡 {e['block']}，"
                  f"意图 {e['intent']}"+(f" {e['attack'][0]}×{e['attack'][1]}" if e["attack"] else "")+
                  (f"，{fields(e['powers'])}" if e["powers"] else "") for i,e in enumerate(board["enemies"]))


def board_view(names, board):
    return [f"HP {board['hp']}/{board['max_hp']}，格挡 {board['block']}，能量 {board['energy']}/{board['max_energy']}，"
            f"星数 {board['stars']}，阶段 `{board['phase']}`。",
            f"- 手牌槽位 · {mdjoin(f'{i}号 {names.card(c,True)}' for i,c in enumerate(board['hand']))}",
            f"- 已知顶 / 底 · {mdjoin(names.card(c,True) for c in board['top'])} / {mdjoin(names.card(c,True) for c in board['bottom'])}",
            f"- 未知抽牌多重集 · {bag(names,board)}",
            f"- 弃牌堆 · {names.many(board['discard'],True)}",
            f"- 消耗堆 · {names.many(board['exhaust'],True)}",
            f"- 正在打出 · {names.many(board['play'],True)}",
            f"- 玩家状态 / 遗物 · {fields(board['powers'])} / {fields(board['relics'])}",
            f"- 战场药水 · {mdjoin(f'{i}号 {names.potion(n)}' for i,n in zip(board['potion_slots'],board['potions'],strict=True))}",
            f"- 敌人 · {enemies(names,board)}",
            *(f"- {i}号可见意图组 `{as_short(e['visible_intents'])}`，最近意图 `{e['previous_intent']}`。"
              for i,e in enumerate(board["enemies"]) if e["visible_intents"] or e["previous_intent"]),
            *((f"- 当前公开选择屏 `{as_short(board['choice'])}`",) if board["choice"] else ())]


def compact_board(names, board):
    if board is None:
        return "已结算"
    if board.get("terminal") is True:
        return f"终局 {board['hp']} HP"
    return f"我方 {board['hp']} HP，格挡 {board['block']}，能量 {board['energy']} · {enemies(names,board)}"


def combat_action(names, action, board):
    head=action.split(" {")[0]
    if head=="PlayCard" and board is not None:
        idx=action_index(action)
        if idx is not None and idx<len(board["hand"]):
            card=names.card(board["hand"][idx],True)
            if target:=re.search(r"target: Some\((\d+)\)",action):
                return f"{card}（手牌 {idx}，目标 {target[1]}号）"
            return f"{card}（手牌 {idx}）"
    if head=="DrinkPotion" and board is not None:
        slot=action_index(action)
        pots=dict(zip(board["potion_slots"],board["potions"],strict=True))
        if slot in pots:
            return f"使用 {names.potion(pots[slot])} · `{action}`"
    if head=="EndTurn":
        return "结束回合 `EndTurn`"
    return f"`{action}`"
