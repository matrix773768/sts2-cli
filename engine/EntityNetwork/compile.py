"""Compile possible/common effects by form. Never execute a rule or add branch amounts."""
import collections
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EXP = REPO / "experiments"
OUT = EXP / "m1-rep-3a"
ROOT = REPO.parent / "fw5-build/crates/sts2-core/src"

# (operation, reads, writes, event, guarded by, amount source, usual coefficient)
POWERS = {
    "Strength": ("modify_damage", "damage_pipeline", "damage_pipeline", "modify_damage", "owner_deals_powered", "stacks", None, "hooks.rs", 3824, 3830),
    "Dexterity": ("modify_block", "block", "block", "modify_block", "owner_gains_powered_solo", "stacks", None, "hooks.rs", 5010, 5024),
    "Vulnerable": ("modify_damage", "damage_pipeline", "damage_pipeline", "modify_damage", "target_powered_before_other_modifiers", "usual_multiplier", 1.5, "hooks.rs", 4148, 4206),
    "Weak": ("modify_damage", "damage_pipeline", "damage_pipeline", "modify_damage", "dealer_powered_without_krane_debilitate", "usual_multiplier", 0.75, "hooks.rs", 4269, 4296),
    "DemonForm": ("ApplyPower", "power_stacks", "power/Strength", "owner_turn_start", "owner_side", "stacks", None, "hooks.rs", 9647, 9680),
    "Rupture": ("ApplyPower", "hp", "power/Strength", "after_hp_loss", "positive_player_turn_possible_deferral", "stacks", None, "hooks.rs", 11590, 11636),
    "NoDraw": ("inhibit_draw", "power_presence", "hand", "before_draw", "card_effect_draw_only_positive_stacks", "veto", None, "cards.rs", 3936, 3947),
}
RESOURCES = ["damage_pipeline","block","hand","energy","hp","location","current_cost","power_stacks","known_order"]
EVENTS = ["after_exhaust","after_hp_loss","owner_turn_start","before_draw"]
# REP-1 operand names retain their full precision in the feature vocabulary.
# The smaller attention mask connects a public producer to a potential consumer.
READ_RESOURCES = {"player_block":("block",), "block_plus_discard":("block","location"),
                  "five_zone_strikes":("location",), "modified_x":("energy",)}
def read(p):
    return json.loads(p.read_bytes())
def save(p,d):
    p.write_bytes((json.dumps(d,ensure_ascii=False,separators=(",",":"),sort_keys=True)+"\n").encode())

def compile_table():
    OUT.mkdir(exist_ok=True)
    raw=(EXP/"m1-rep-1/common.json").read_bytes().replace(b"\r\n",b"\n")
    sha=hashlib.sha256(raw).hexdigest()
    assert sha==read(EXP/"m1-rep-1/verification.json")["common_sha256"]
    ir=json.loads(raw);symbols=ir["symbols"]
    compiled={}; evidence={}
    for owner in sorted(set(ir["owners"])|{"power/"+k for k in POWERS}):
        start,n=ir["owners"].get(owner,(0,0))
        base=[dict(zip(ir["columns"],(x if j in (5,6) else symbols[x] for j,x in enumerate(row)))) for row in ir["rows"][start:start+n]]
        states=[]
        for up in (False,True):
            fields={}; candidates=collections.defaultdict(set)
            reads=set();writes=set();listens=set();emits=set()
            for row in base:
                op=row["op"];condition=row["condition"];amt=row["amount"]
                if (up and condition=="base_only") or (not up and condition=="upgrade_only"):continue
                scopes={"resolving_card":"self","chosen_card":"other","owned_skill":"eligible_skill"}
                opkey=f"{op}/{scopes[row['subject']]}" if op=="Exhaust" else op
                fields["possible/"+opkey]=1
                for key in ("subject","reads","writes","amount","from_zone","to_zone","event","emits","condition","lifetime"):
                    if row[key]!="unknown":fields[f"{opkey}/{key}/{row[key]}"]=1
                if op in ("ApplyPower","preview","read") and row["detail"]!="unknown":fields[op+"/detail/"+row["detail"]]=1
                reads.add(row["reads"]);writes.add(row["writes"]);listens.add(row["event"]);emits.add(row["emits"])
                reads.update(READ_RESOURCES.get(row["reads"],()))
                if op=="HpLoss":emits.add("after_hp_loss")
                if op=="Draw":emits.add("before_draw")
                if amt in ("literal","by_upgrade"):candidates[opkey].add(row["upgraded" if up else "base"])
                elif op in ("Damage","Block","Draw","Energy","HpLoss","ApplyPower","hit_count"):candidates[opkey].add(None)
            for op,values in candidates.items():
                if len(values)==1 and None not in values:
                    fields["known_operand/"+op]=1
                    fields["operand/"+op]=next(iter(values))
                else:fields["unresolved_operand/"+op]=1
            if owner=="BurningPact":
                draws=[r for r in base if r["op"]=="Draw"]
                assert {(r["condition"],r["event"],r["base"],r["upgraded"]) for r in draws}=={("hand_empty","on_play",2,3),("hand_not_empty","after_choice",2,3)}
                assert fields["operand/Draw"]==2+int(up) and fields["operand/cost"]==1
                fields["usual_if_other_hand_card/exhaust_count"]=1
            if owner.removeprefix("power/") in POWERS and owner.startswith("power/"):
                name=owner[6:];op,rd,wr,ev,guard,source,coef,file,lo,hi=POWERS[name]
                lines=(ROOT/file).read_text(encoding="utf8").splitlines()[lo-1:hi]
                assert "PowerKind::"+name in "\n".join(lines)
                evidence[name]=dict(file="crates/sts2-core/src/"+file,lines=[lo,hi],event=ev,guard=guard,operation=op,reads=rd,writes=wr,source=source,coefficient=coef,
                    excerpt_sha256=hashlib.sha256("\n".join(lines).encode()).hexdigest())
                for key in (f"possible/{op}",f"{op}/reads/{rd}",f"{op}/writes/{wr}",f"{op}/event/{ev}",f"{op}/condition/{guard}",f"{op}/amount/{source}","possible/partial"):fields[key]=1
                if coef is not None:fields["usual_coefficient/"+op]=coef
                reads.add(rd);writes.add(wr);listens.add(ev)
            if owner.startswith("power/"):fields["power_listener"]=1
            def mask(names,items):return sum(1<<i for i,v in enumerate(names) if v in items)
            states.append([fields,[mask(RESOURCES,reads),mask(RESOURCES,writes),mask(EVENTS,listens),mask(EVENTS,emits),int(owner.startswith("power/") and any(k.startswith("possible/modify_") for k in fields))]])
        compiled[owner]=states
    vocab=sorted({key for pair in compiled.values() for fields,_ in pair for key in fields})
    index={v:i for i,v in enumerate(vocab)}
    table={k:[[[[index[n],v] for n,v in sorted(f.items())],mask] for f,mask in pair] for k,pair in compiled.items()}
    for form in (0,1):
        masks=lambda name:table[name][form][1]
        assert masks("BodySlam")[0]&masks("Impervious")[1]
        assert masks("PerfectedStrike")[0]&masks("Headbutt")[1]
        for listener in ("FeelNoPain","DarkEmbrace"):
            assert masks("BurningPact")[3]&masks("power/"+listener)[2]
    save(OUT/"mechanisms.json",dict(version="rep/network-mechanisms-1",source=sha,vocab=vocab,owners=table,resources=RESOURCES,events=EVENTS))
    save(OUT/"power-evidence.json",evidence)
if __name__=="__main__":
    compile_table()
