"""Compile a bounded vocabulary from the frozen REP-0 registry and syntax evidence."""
import collections
import functools
import gzip
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PREV = REPO / "experiments/m1-rep-0"
OUT = REPO / "experiments/m1-rep-1"
ROOT = REPO.parent / "fw5-build"
CORE = "crates/sts2-core/src/"
CARDS = "crates/sts2-content/src/cards/"
CE = CORE + "card_effects.rs"

def read(name):
    raw = (PREV / name).read_bytes()
    return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)

def save(path, value):
    path.write_bytes((json.dumps(value, sort_keys=True, separators=(",", ":"))+"\n").encode())

catalog = read("catalog.json")
rules = read("rules.json.gz")
sources = read("sources.json.gz")
examples = read("examples.json.gz")
assert len({d["source"] for d in (rules,sources,examples,catalog)}) == 1
for rel,digest in sources["files"].items():
    assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==digest, f"FW5 source drift: {rel}"
text = {}
def source(path):
    if path not in text:
        raw = (ROOT/path).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sources["files"][path],path
        text[path] = raw.decode("utf8")
    return text[path]

def line_of(path, fragment):
    s = source(path)
    return s[:s.index(fragment)].count("\n")+1

# A row describes a possible relation, never an instruction to execute.
columns = "op subject reads writes amount base upgraded detail from_zone to_zone event condition lifetime emits".split()
symbols = ["unknown"]
rows, evidence, owners = [], [], {}
def add(op, *, subject="player", reads="unknown", writes="unknown", amount=("unknown",0,0),
        detail="unknown", origin="unknown", dest="unknown", event="on_play", condition="on_invocation",
        lifetime="resolution", emits="unknown", site):
    kind, base, up = amount
    fields = [op,subject,reads,writes,kind,base,up,detail,origin,dest,event,condition,lifetime,("after_exhaust" if op=="Exhaust" else emits)]
    row = []
    for i,v in enumerate(fields):
        if i in (5,6):
            assert -32768 <= v < 32768
            row.append(v)
        else:
            if v not in symbols:
                symbols.append(v)
            row.append(symbols.index(v))
    rows.append(row)
    evidence.append(site)

READS = {"resolving_card_base_damage":"instance_damage","resolving_card_base_block":"instance_block",
         "resolving_card_uid":"instance_ref","resolving_card_inst":"instance_ref",
         "resolving_card_upgraded":"instance_upgrade","resolving_card_x_value":"modified_x"}
def read_kind(node):
    if not node.get("callee"):
        return None
    return linked_read(*node["callee"])
@functools.lru_cache(maxsize=None)
def linked_read(path,fn):
    if path == CE and fn in READS:
        return READS[fn]
    if path != CE and not (path.startswith(CARDS) and path.endswith("/helpers.rs")):
        return None
    # Only exact forwarding bodies from the definition linked by REP-0 qualify.
    m = re.search(r"\bfn "+re.escape(fn)+r"\(state: &CombatState\) -> [^{]+\{\s*(?:(?:sts2_core::)?card_effects::)?(resolving_card_\w+)\(state\)\s*\}",source(path))
    return READS.get(m[1]) if m else None

LITERAL = re.compile(r"-?\d{1,4}")
def parameter(expr, bindings, calls):
    if expr in bindings:
        return bindings[expr]
    if LITERAL.fullmatch(expr):
        return ("literal",int(expr),int(expr))
    if expr in calls:
        return (calls[expr],0,0)
    m = re.fullmatch(r"if (.+?) \{ (-?\d+) \} else \{ (-?\d+) \}",expr)
    if m and (calls.get(m[1])=="instance_upgrade" or bindings.get(m[1],(None,))[0]=="instance_upgrade"):
        return ("by_upgrade",int(m[3]),int(m[2]))
    return ("unknown",0,0)

def zone(expr):
    m = re.fullmatch(r"(?:.* :: )?PileKind :: (Hand|Draw|Discard|Exhaust|Play)",expr)
    return m[1].lower() if m else "unknown"

def lower_card(card, meta):
    handler = rules["rules"][card].get("handler",{})
    nodes = handler.get("nodes",[])
    path = handler.get("source",[CE])[0]
    calls, bindings = {}, {}
    names = collections.Counter(n["value"] for n in nodes if n["kind"]=="let")
    for n in nodes:
        fn = n["value"]
        args = n["args"]
        if n["kind"]=="let":
            if fn.isidentifier() and names[fn]==1 and args and not n["scope"]:
                bindings[fn]=parameter(args[0],bindings,calls)
            continue
        if n["kind"] not in ("call","method"):
            continue
        callee = n.get("callee",["",""])
        read_type = read_kind(n)
        cond = "guarded" if n["scope"] else "on_invocation"
        if n["scope"]==["if state . player . hand . is_empty ()"]:
            cond="hand_empty"
        if n["scope"]==["else state . player . hand . is_empty ()"]:
            cond="hand_not_empty"
        if "game_version" in handler["rust_body"] or re.search(r"\bv011\d\b",handler["rust_body"]):
            cond="version_guard_unresolved"
        kw = dict(site=[path,n["line"],fn],condition=cond)
        if read_type:
            calls[fn+" ("+" , ".join(args)+")"] = read_type
            add("read",subject="resolving_card",reads=read_type,detail=read_type,**kw)
            continue
        if callee == [CARDS+"preview.rs","resolving_preview"]:
            preview={"preview_body_slam":"player_block","preview_perfected_strike":"five_zone_strikes","preview_stack":"block_plus_discard"}.get(args[1],"unknown")
            calls[fn+" ("+" , ".join(args)+")"] = preview
            add("preview",reads=preview,subject="resolving_card",detail=preview,**kw)
            continue
        if callee[0]==CE and callee[1] in ("resolving_card_attack_hits","resolving_card_attack_hits_u32"):
            add("hit_count",subject="resolving_card",reads="hit_modifiers",amount=parameter(args[1],bindings,calls),**kw)
            continue
        op = n.get("operator")
        if callee==[CARDS+"ironclad/helpers.rs","self_hp_loss"]:
            op="HpLoss"
        if op in ("HpLoss","Energy","GainMaxHP","Damage","Block","Draw","ApplyPower"):
            target="player"
            arg=args[-1]
            if op=="Damage":
                target="enemy_ref" if "all_" not in callee[1] else "all_alive_enemies"
                arg=args[2] if target=="enemy_ref" else args[1]
            if op=="GainMaxHP":
                target="creature_ref"
            if op=="ApplyPower":
                target="player" if "to_player" in callee[1] else "enemy_ref" if "to_enemy" in callee[1] else "creature_ref"
            power=re.fullmatch(r"(?:.* :: )?PowerKind :: (\w+)",args[-2]) if op=="ApplyPower" else None
            val=parameter(arg,bindings,calls)
            add(op,subject=target,reads=val[0],writes={"HpLoss":"hp","Damage":"damage_pipeline","Block":"block","Draw":"hand",
                "Energy":"energy","GainMaxHP":"max_hp","ApplyPower":"power_stacks"}[op],amount=val,
                detail=("power/"+power[1]) if power else "unknown",origin="draw" if op=="Draw" else "unknown",
                dest="hand" if op=="Draw" else "unknown",**kw)
        elif op in ("CreateCard","MoveCard","Exhaust"):
            add(op,subject="card_ref",writes="location",dest=zone(args[2]) if op!="Exhaust" else "exhaust",**kw)
        elif op=="ModifyCard":
            free=callee[1]=="set_card_free_this_turn"
            add(op,subject="card_ref",writes="current_cost" if free else "instance_variable",
                amount=("literal",0,0) if free else parameter(args[-1],bindings,calls),lifetime="turn" if free else "combat_instance",**kw)
        elif op=="RandomChoice":
            add(op,subject="living_enemy_set",reads="live_targets",detail="distribution_only",**kw)
        elif op=="PlayerChoice":
            exhaust="ChoiceKind :: ExhaustFromHand" in args[1]
            add(op,subject="chosen_card",origin="hand" if exhaust else "unknown",dest="exhaust" if exhaust else "unknown",
                event="on_choice",writes="location" if exhaust else "unknown",**kw)
            if exhaust:
                add("Exhaust",subject="chosen_card",origin="hand",dest="exhaust",writes="location",event="on_choice",**kw)
            resume=re.search(r"PostChoiceEffect :: DrawCards \((\w+)\)",args[1])
            if resume:
                add("Draw",writes="hand",origin="draw",dest="hand",event="after_choice",amount=parameter(resume[1],bindings,calls),**kw)
        elif callee==[CORE+"cards.rs","pin_top"]:
            add("pin_top",subject="card_ref",writes="known_order",dest="known_top",**kw)
        elif fn=="request_card_choice" and args[:2]==["state","sts2_core :: ChoiceKind :: PutBack"]:
            add("MoveCard",subject="chosen_card",origin="discard",dest="known_top",writes="location",event="on_choice",condition="offered",site=kw["site"])
    forms=meta["forms"]
    if forms[0]:
        add("cost",subject="card_instance",reads="base_cost",writes="unknown",amount=("by_upgrade" if forms[1] else "literal",
            forms[0]["cost"],(forms[1] or forms[0])["cost"]),detail="engine_cost_code",event="catalog",lifetime="form",site=["catalog.json",0,card])
        if any(x and x["exhausts"] for x in forms):
            mask=("both_forms" if forms[0]["exhausts"] and (not forms[1] or forms[1]["exhausts"]) else
                  "base_only" if forms[0]["exhausts"] else "upgraded_only")
            add("Exhaust",subject="resolving_card",origin="play",dest="exhaust",writes="location",event="result_pile",
                condition=mask,detail="keyword_route",site=["catalog.json",0,card])
    if path==CARDS+"ironclad/headbutt.rs" and "state . player . draw . insert (0 , uid)" in handler["rust_body"]:
        add("MoveCard",subject="card_ref",origin="discard",dest="known_top",writes="location",condition="single_discard_combat_continues",
            site=[path,line_of(path,"state.player.draw.insert(0, uid);"),"single_discard"])
    add("partial",subject="card_instance",detail="unresolved_remainder",site=[path,handler.get("source",[None,0])[1],"remainder"])

for card, meta in sorted(catalog["cards"].items()):
    start=len(rows)
    if meta["active"]:
        lower_card(card,meta)
    owners[card]=[start,len(rows)-start]

# Shared listener relations are stored once per ability and referenced by power identity.
for power, op, event, cond, read_res, write_res, val, src, anchor in [
    ("DarkEmbrace","Draw","after_exhaust","non_ethereal","power_stacks","hand","stacks",CORE+"hooks.rs","state.draw_into_hand_card_effect(amount)"),
    ("FeelNoPain","Block","after_exhaust","unpowered_or_deferred","power_stacks","block","stacks",CORE+"hooks.rs","crate::card_effects::gain_block_player_unpowered(state, amount);"),
    ("Corruption","cost_override","modify_cost","owned_skill","card_type","current_cost","literal",CORE+"hooks.rs","Some(CardCostMod::Override(0))"),
    ("Corruption","Exhaust","result_pile","skill_active_at_play_start","power_presence","location","unknown",CORE+"combat_loop.rs","let corruption_active_pre_dispatch =")]:
    key="power/"+power
    start=owners.setdefault(key,[len(rows),0])
    if src.endswith("hooks.rs"):
        function=examples["entities"]["Power/"+power]["rule_context"]
        lines=source(src).splitlines()
        first,last=function["source"][1:]
        i=next(i for i in range(first-1,last) if anchor in lines[i])
        line=i+1
    else:
        line=line_of(src,anchor)
    add(op,reads=read_res,writes=write_res,amount=(val,0,0),subject="owned_skill" if power=="Corruption" else "player",
        origin={"Draw":"draw","Exhaust":"play"}.get(op,"unknown"),dest={"Draw":"hand","Exhaust":"exhaust"}.get(op,"unknown"),
        event=event,condition=cond,lifetime="while_power_active",site=[src,line,"listener"])
    start[1]+=1

OUT.mkdir(exist_ok=True)
asset=dict(schema="rep/common-1",source=catalog["source"],columns=columns,symbols=symbols,owners=owners,rows=rows)
save(OUT/"common.json",asset)
sites=collections.defaultdict(list)
helpers=collections.defaultdict(list)
for owner,(start,length) in owners.items():
    for i in range(start,start+length):
        row=rows[i]
        if symbols[row[0]] in ("read","preview"):
            helpers[evidence[i][2]].append((owner,tuple(evidence[i])))
        key=symbols[row[0]]
        if key in ("read","preview","ApplyPower"):
            key+="/"+symbols[row[7]]
        sites[key].append((owner,tuple(evidence[i])))
        if "/" in key:
            sites[key.split("/")[0]].append((owner,tuple(evidence[i])))
coverage={k:dict(entities=len({x for x,_ in v}),bindings=len(v),unique_sites=len({s for _,s in v}),
                 calls=len({s for _,s in v if s[0]!="catalog.json" and s[2] not in ("listener","remainder","single_discard")}))
          for k,v in sorted(sites.items())}
for fn,matches in sorted(helpers.items()):
    coverage["helper/"+fn]={"entities":len({x for x,_ in matches}),"bindings":len(matches),
        "unique_sites":len({s for _,s in matches}),"calls":len({s for _,s in matches})}
save(OUT/"coverage.json",coverage)
(OUT/"evidence.json.gz").write_bytes(gzip.compress(json.dumps(evidence,separators=(",",":")).encode(),mtime=0))
