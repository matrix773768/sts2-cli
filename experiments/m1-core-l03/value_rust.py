"""Frozen V2 distribution head and public Rust pre-draw projection."""
import importlib.util
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "m1-core-l02"))
from actors import CORE, PINS, upper, sha, torch
import semantic as historical
from value import expected, payoff

spec = importlib.util.spec_from_file_location("core_l03_semantic", CORE / "experiments/m1-core4/semantic.py")
archived = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archived)
semantic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(semantic)

# A0 move definitions in act1_weak.rs and act1_underdocks.rs. Historical
# species with a graph retain that graph. Keys are public rule identifiers.
def node(name, successor, damage=0, hits=0, effects=()):
    return dict(MoveId=name, next=successor, BaseDamage=damage, Repeats=hits,
                attacks=[dict(BaseDamage=damage, Repeats=hits)] if hits else [],
                effects=[dict(Op=op, Amount=n, power=p) for op,n,p in effects], targets=[])

def power(n, key, target=False):
    return ("ApplyPowerTarget" if target else "ApplyPowerSelf", n, key+"_POWER")

graphs = {
    "PUNCH_CONSTRUCT":[node("READY","FAST_PUNCH",effects=[("GainBlock",10,None)]),node("FAST_PUNCH","STRONG_PUNCH",5,2,[power(1,"FRAIL",True)]),node("STRONG_PUNCH","READY",14,1)],
    "SEWER_CLAM":[node("JET","PRESSURIZE",10,1),node("PRESSURIZE","JET",effects=[power(4,"STRENGTH")])],
    "CORPSE_SLUG":[node("WHIP_SLAP","GLOMP",3,2),node("GLOMP","GOOP",8,1),node("GOOP","WHIP_SLAP",effects=[power(2,"FRAIL",True)])],
    "SEAPUNK":[node("SEA_KICK","SPINNING_KICK",11,1), node("SPINNING_KICK","BUBBLE_BURP",2,4),
               node("BUBBLE_BURP","SEA_KICK",effects=[power(1,"STRENGTH"),("GainBlock",7,None)])],
    "NIBBIT":[node("BUTT","SLICE",12,1),node("SLICE","HISS",6,1,[("GainBlock",5,None)]),
              node("HISS","BUTT",effects=[power(2,"STRENGTH")])],
    "TOADPOLE":[node("SPIKEN","SPIKE_SPIT",effects=[power(2,"THORNS")]),
                node("SPIKE_SPIT","WHIRL",3,3,[power(-2,"THORNS")]),node("WHIRL","SPIKEN",7,1)],
    "CALCIFIED_CULTIST":[node("INCANTATION","DARK_STRIKE",effects=[power(2,"RITUAL")]),node("DARK_STRIKE","DARK_STRIKE",9,1)],
    "SLUDGE_SPINNER":[node("OIL_SPRAY","RAND",8,1,[power(1,"WEAK",True)]),
                     node("SLAM","RAND",11,1),node("RAGE","RAND",6,1,[power(3,"STRENGTH")]),
                     node("RAND",None)|dict(targets=["OIL_SPRAY","SLAM","RAGE"])],
}
rules = historical.static_rules()
# Use the rule names above for the audited species, even when a historical
# table uses another node spelling. The two archived graph names below match.
semantic.static_rules = lambda: rules | {"graphs": rules["graphs"] | graphs}

def move(e, slot, count, turn):
    k=e["kind"].split('"')[1]
    if k=="CorpseSlug":
        return {"MultiAttack":"WHIP_SLAP","Attack":"GLOMP","Debuff":"GOOP","Stun":"STUNNED"}.get(e["intent"],"UNKNOWN")
    if k=="SewerClam":return ["JET","PRESSURIZE"][(turn-1)%2]
    if k=="PunchConstruct":return ["READY","FAST_PUNCH","STRONG_PUNCH"][(turn-1)%3]
    if k=="SludgeSpinner":
        intents=e["visible_intents"]
        if not intents: raise ValueError("spinner intent")
        return "RAGE" if "Buff" in intents else "OIL_SPRAY" if "Debuff" in intents else "SLAM"
    cycle = {"Seapunk":["SEA_KICK","SPINNING_KICK","BUBBLE_BURP"],
             "Nibbit":["BUTT","SLICE","HISS"], "FuzzyWurmCrawler":["FIRST_ACID_GOOP","INHALE","ACID_GOOP"],
             "Toadpole":["SPIKEN","SPIKE_SPIT","WHIRL"]}.get(k)
    if cycle:
        offset=(1+slot if k=="Nibbit" and count==2 else 2*slot if k=="Toadpole" else 0)
        return cycle[(turn-1+offset)%len(cycle)]
    if k=="ShrinkerBeetle":return "SHRINKER_MOVE" if turn==1 else ["CHOMP_MOVE","STOMP_MOVE"][turn%2]
    if k=="CalcifiedCultist":return "INCANTATION" if turn==1 else "DARK_STRIKE"
    raise ValueError("enemy move")

def layers(f):
    if f & ~15: raise ValueError("cost flags")
    return dict(absolute=bool(f&1), reduce_only=bool(f&2), clears_when_turn_ends=bool(f&4),
                clears_when_card_is_played=bool(f&8), expires="Combat" if not f&12 else "")

def project_c(b, boundary, state, ids, previous):
    draw,side=boundary
    if b["terminal"] is not None or b["choice"] or b["play"]:raise ValueError("C phase")
    token=lambda c: ids[c["kind"]]+"#"+str(c["level"])
    powers=lambda a:[dict(id=upper(k)+"_POWER",amount=n) for k,n in a]
    c={k:b[k] for k in ("hp","max_hp","turn","round","block","energy","stars","gold")}
    bag=Counter()
    for card,n in b["bag"]:bag[token(card)]+=n
    c.update(deck=[dict(id=ids[k],upgrade=u) for k,u,_,_ in state["deck"]],
             relics=[dict(id=upper(k),counter=n) for k,n in b["relics"]],potions=b["potions"],
             belief=dict(counts=dict(bag),top=list(map(token,b["top"])),bottom=list(map(token,b["bottom"]))),
             enemies=[],enemy_models=[],powers=powers(b["powers"]),card_state={})
    c["draw_count"]=sum(bag.values())+len(b["top"])+len(b["bottom"])
    pending=["hand_draw","draw_hooks","after_player_start"]+([] if side else ["side_start"])+["deaths_orbs_autoplay"]
    c["setup"]=dict(stage="before_initial_draw",draw=draw,side_started=side,pending=pending,
                    will_shuffle=bool(b["discard"]) and c["draw_count"]<min(draw,10-len(b["hand"])))
    for zone in ("hand","discard","exhaust"):
        cards=b[zone] if zone=="hand" else sorted(b[zone],key=token)
        c[zone]=list(map(token,cards))
        c["card_state"][zone]=[]
        for card in cards:
            variables=dict(Damage=card["damage"],Block=card["block"])
            # Static templates carry other stable magic values. Non-catalog dynamic
            # counters require an explicit mapping before evaluation.
            if card["variables"]:raise ValueError("unmapped dynamic variable")
            c["card_state"][zone].append(dict(type=token(card),cost=card["cost"],vars=variables,
                cost_layers=dict(energy=[layers(flags)|dict(amount=n) for n,flags in card["cost_modifiers"]])))
    for i,e in enumerate(b["enemies"]):
        species=upper(e["kind"].split('"')[1])
        hist=list(previous[i])
        key=None
        if e["hp"]>0:
            key=move(e,i,len(b["enemies"]),b["round"])
            hist.append(key)
        windows={}
        if species=="SLUDGE_SPINNER":
            windows["RAND"]=[dict(target=n,allowed_by_history=n!=key,repeat="CannotRepeat",max_times=1)
                             for n in ("SLAM","RAGE","OIL_SPRAY")]
        hit=e["attack"]
        c["enemies"].append(dict(species=species,hp=e["hp"],max_hp=e["max_hp"],block=e["block"],
            move=key,attack_hits=[] if hit is None else [hit[0]]*hit[1],powers=powers(e["powers"]),
            phase=dict(committed_moves=hist,registers={},repeat_windows=windows)))
    return c

class FrozenValue:
    def __init__(self):
        path=HERE.parent/"m1-core5a/evidence/v2.pt"
        if sha(path)!=PINS["v2"]:raise ValueError("weight identity")
        self.net=semantic.Value().eval()
        self.net.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
        torch.set_num_threads(1)

    @torch.inference_mode()
    def forward(self, states, opening, history=False):
        encoder=archived if history else semantic
        tensors=encoder.pack([encoder.encode(c) for c in states])
        logits=self.net(*tensors)
        probs=logits.softmax(-1)
        values=expected(probs,torch.tensor(opening["hp"]),torch.tensor([c["hp"] for c in states]),torch.tensor(opening["max_hp"]))
        return tensors,logits,probs,values

