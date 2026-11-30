"""Link frozen registry tables to syntax evidence and compile a small static payload."""
from pathlib import Path
import collections
import gzip
import hashlib
import json
import re
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
WORLD = REPO.parent
ROOT = WORLD / "fw5-build"
OUT = REPO / "experiments/m1-rep-0"
CORE = "crates/sts2-core/src/"
CARDS = "crates/sts2-content/src/cards/"
CE = CORE + "card_effects.rs"
PIN = "7d6d9e97d5a21e307c4afcd0b2d3eca1c4fecbbb"
INFRA = "e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61"
SAMPLE = """StrikeIronclad DefendIronclad Bash PommelStrike BodySlam PerfectedStrike Feed
BurningPact Armaments CorruptionCard DarkEmbraceCard FeelNoPainCard Whirlwind Anger
BattleTrance Headbutt Offering Rampage AscendersBane SwordBoomerang TrueGrit KiChant""".split()

def load(path):
    return json.loads(path.read_bytes())

def save(name, obj):
    payload = (json.dumps(obj, sort_keys=True, indent=None if name.endswith(".gz") else 2) + "\n").encode()
    if name.endswith(".gz"):
        payload = gzip.compress(payload, mtime=0)
    (OUT / name).write_bytes(payload)

def provenance():
    tree = load(WORLD / "infra3a-tools/tree.json")
    assert tree["sha"] == PIN and not tree["truncated"]
    upstream = {n["path"]:n["sha"] for n in tree["tree"] if n["type"] == "blob"}
    files = {}
    counts = collections.Counter()
    differences = {}
    tree_rows = subprocess.check_output(["git","ls-tree","-r",INFRA,"engine/SpireEngine"],cwd=REPO).decode().splitlines()
    infra = {line.split("\t")[1].removeprefix("engine/SpireEngine/"):line.split()[2] for line in tree_rows}
    for path in sorted([*ROOT.glob("crates/**/*.rs"), *ROOT.glob("spire-engine/src/**/*"), *ROOT.glob("crates/*/Cargo.toml"), ROOT/"Cargo.toml", ROOT/"Cargo.lock", ROOT/"spire-engine/Cargo.toml"]):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        rel = path.relative_to(ROOT).as_posix()
        files[rel] = hashlib.sha256(raw).hexdigest()
        expected = upstream.get("sts2-rs/"+rel) if not rel.startswith("spire-engine/") else infra.get(rel.removeprefix("spire-engine/"))
        norm = raw.replace(b"\r\n", b"\n")
        blob = lambda b: hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        status = "match" if expected in (blob(raw),blob(norm)) else "modified" if expected else "local"
        counts[status] += 1
        if status != "match":
            differences[rel] = status
    digest = hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    save("sources.json.gz",dict(schema="rep/0.1",source=digest,files=files,upstream=PIN,infra=INFRA,counts=counts,differences=differences))
    return digest

syntax = load(WORLD/"rep0-probe-build/syntax.json")
source = provenance()
catalog = load(OUT/"catalog.json")
catalog["source"] = source
save("catalog.json",catalog)
cards = catalog["cards"]
handlers = {}
def bind(file,entries):
    for raw,fn,line in entries:
        card = raw.split(" :: ")[-1]
        parts = fn.replace("r#","").split(" :: ")
        path = file if len(parts)==1 else str(Path(file).parent.joinpath(*parts[:-1])).replace("\\","/")+".rs"
        handlers[card] = (path,parts[-1],file,line)

registry = syntax[CARDS+"dispatch.rs"]["functions"]["install_default_registry"]
bind(CE,syntax[CE]["functions"]["install_default_registry"]["bindings"])
for n in registry["nodes"]:
    if n["kind"]=="call" and n["value"].endswith(" :: install_pool"):
        pool = CARDS+n["value"].split(" :: ")[1]+"/mod.rs"
        for op in syntax[pool]["functions"]["install_pool"]["nodes"]:
            if op["value"]=="card_effects :: register_many":
                bind(pool,syntax[pool]["tables"][op["args"][0]])

# Frozen installer iterates a constant CardId array and tests a pure match table.
# Reject unfamiliar control shapes so changing the predicate cannot silently bind cards.
def link_guarded_power_table(pool, data):
    for op in data["functions"]["install_pool"]["nodes"]:
        if op["value"] != "card_effects :: register" or op["args"][0] != "id":
            continue
        iterator, predicate = op["scope"]
        array = re.fullmatch(r"id in (\w+)",iterator)
        gate = re.fullmatch(r"if (\w+) :: (\w+) \(id\) \. is_some \(\)",predicate)
        target = re.fullmatch(r"(\w+) :: (\w+) as PlayCardFn",op["args"][1])
        if not (array and gate and target):
            continue
        members=set(data["arrays"].get(array[1],[]))
        prefix=pool.rsplit("/",1)[0]+"/"
        helper=syntax[prefix+gate[1]+".rs"]["functions"][gate[2]]
        arms=[n for n in helper["nodes"] if n["kind"]=="arm"]
        if not arms or arms[-1]["args"]!=["return None"] or arms[-1]["value"]!="_":
            continue
        if not any(n["value"]=="Some" and n["args"][0].startswith("match id {") for n in helper["nodes"]):
            continue
        for arm in arms[:-1]:
            ident=re.fullmatch(r"C :: (\w+)",arm["value"])
            if ident and "CardId :: "+ident[1] in members and arm["args"][0].startswith("(P :: "):
                handlers[ident[1]]=(prefix+target[1]+".rs",target[2],pool,op["line"])
for p,data in syntax.items():
    if "install_pool" in data["functions"] and data["arrays"]:
        link_guarded_power_table(p,data)


def resolve(path, symbol):
    """Restricted Rust path resolution. Ambiguous external/glob symbols stay opaque."""
    module = path.rsplit("/",1)[0]
    parts = symbol.split(" :: ")
    name = parts[-1]
    def exists(p):
        return name in syntax.get(p,{}).get("functions",{})
    if len(parts)==1 and exists(path):
        return path
    if parts[:-1] in (["sts2_core","card_effects"],["sts2_core","cards"]):
        p = CORE+parts[1]+".rs"
        return p if exists(p) else None
    if "super :: prelude :: *" not in syntax[path]["imports"]:
        return None
    imports = syntax.get(module+"/prelude.rs",{}).get("imports",[])
    if len(parts)==1:
        candidates = set()
        for group in imports:
            if group.startswith("sts2_core :: card_effects ::") and re.search(r"\b"+re.escape(name)+r"\b",group) and exists(CE):
                candidates.add(CE)
            if group.startswith("super :: ") and group.endswith(" :: *"):
                p = module+"/"+group.split(" :: ")[1]+".rs"
                if exists(p):
                    candidates.add(p)
            if group == "crate :: cards :: preview :: "+name:
                candidates.add(CARDS+"preview.rs")
        if len(candidates)==1:
            return candidates.pop()
    elif parts[:-1]==["card_effects"] and any("sts2_core :: card_effects :: { self" in i for i in imports) and exists(CE):
        return CE
    return None

ops = {}
for op,names in {
    "Damage":"deal_damage_player_to_enemy deal_damage_player_to_enemy_full deal_damage_to_all_alive_enemies",
    "Block":"gain_block_player gain_block_player_unpowered",
    "ApplyPower":"apply_power_to_enemy apply_power_to_creature",
    "ModifyCard":"set_card_var set_card_free_this_turn","Exhaust":"exhaust_card_uid",
    "MoveCard":"move_card_to_pile","CreateCard":"spawn_card_into_pile spawn_card_into_draw_pile_random",
    "RandomChoice":"pick_random_alive_enemy"
}.items():
    for name in names.split():
        assert name in syntax[CE]["functions"]
        ops[(CE,name)] = op
ops[(CARDS+"ironclad/helpers.rs","deal_damage_all_enemies")]="Damage"
ops[(CORE+"cards.rs","draw_via_state")] = "Draw"
for pool in ("ironclad","silent","regent","defect","necrobinder"):
    helper=CARDS+pool+"/helpers.rs"
    assert any(n["value"].endswith("card_effects :: apply_power_to_creature") for n in syntax[helper]["functions"]["apply_power_to_player"]["nodes"])
    ops[(helper,"apply_power_to_player")]="ApplyPower"
methods = dict(get_random_enemy="RandomChoice",open_hand_choice="PlayerChoice",gain_energy="Energy",creature_gain_max_hp="GainMaxHP")
counts = collections.Counter()
unmapped = collections.defaultdict(set)
rules, examples, table = {}, {}, {}
def function(path, fn):
    return syntax.get(path,{}).get("functions",{}).get(fn)

def analyze(path,fn):
    f = function(path,fn)
    nodes = []
    for n in f["nodes"]:
        n = n.copy()
        if n["kind"]=="call":
            target = resolve(path,n["value"])
            name = n["value"].split(" :: ")[-1]
            if target:
                n["callee"] = [target,name]
                if (target,name) in ops:
                    n["operator"] = ops[target,name]
        if n["kind"]=="method" and n["args"][0]=="state" and re.search(r"state : & (mut )?CombatState\b",f["signature"]) and n["value"] in methods:
            n["operator"]=methods[n["value"]]
            n["callee"]=[CORE+"lib.rs", "CombatState::"+n["value"]]
        if n["kind"] in ("call","method") and "operator" not in n:
            n["diagnostic"] = "callee body requires analysis" if "callee" in n else "unresolved path, method, or constructor"
        nodes.append(n)
    return {"source":[path,f["line"],f["end"]],"function":fn,"rust_body":f["body"],"nodes":nodes}

def stable_id(name):
    return int.from_bytes(hashlib.sha256(("card/"+name).encode()).digest()[:4],"little")
opcodes=sorted(set(ops.values())|set(methods.values()))
for name,card in cards.items():
    h = handlers.get(name)
    row = dict(entity=name,kind="Card",event="PlayCard",phase="on_play",priority=None)
    known = h and function(*h[:2]) and card["registered"]
    if known:
        row.update(registration=h[2:],handler=analyze(*h[:2]))
        counts["attributed"] += 1
        if card["active"]: counts["active_attributed"]+=1
    else:
        row["opaque"] = dict(reason="no static table-to-body proof" if card["registered"] else "no runtime registration",reads=None,writes=None,scope="on_play",source=CARDS+"dispatch.rs")
    nodes = row.get("handler",{}).get("nodes",[])
    mask = 0
    for n in nodes:
        if n["kind"] in ("call","method"):
            counts["call_sites"]+=1
            if "callee" in n: counts["linked_sites"]+=1
            if "operator" in n:
                counts["mapped_sites"]+=1
                mask |= 1<<opcodes.index(n["operator"])
            else: unmapped[n["value"]].add(name)
        if n["kind"] in ("if","for","match"):counts["scoped_control"]+=1
        if n["kind"]=="control":counts["other_control"]+=1
    counts["cards_with_direct_operator"]+=bool(mask)
    rules[name]=row
    sid=stable_id(name)
    table[name]=[sid,mask,int(not known or any("diagnostic" in n for n in nodes)),card["keywords"] if card["keywords"] is not None else -1]
    if name in SAMPLE:
        examples[name]=row.copy()
        callees={tuple(n["callee"]) for n in nodes if "callee" in n and "operator" not in n}
        # resolving_preview takes a function pointer as its second argument.
        for n in nodes:
            if n.get("callee")==[CARDS+"preview.rs","resolving_preview"] and function(h[0],n["args"][1]):
                callees.add((h[0],n["args"][1]))
        examples[name]["dependencies"]=[analyze(p,f) for p,f in sorted(callees) if function(p,f)]
assert len({v[0] for v in table.values()})==len(table)
assert set(SAMPLE)==examples.keys()
callbacks={}
for path,data in syntax.items():
    if "/relic_effects/" not in path: continue
    for n in data["functions"].get("install",{}).get("nodes",[]):
        if n["kind"]!="call" or not n["args"] or not n["args"][0].startswith("RelicId :: "): continue
        owner=n["args"][0].split()[-1]
        handler=n["args"][-1].split(" as ")[0]
        callbacks.setdefault(owner,[]).append(dict(channel=n["value"],function=handler,source=[path,n["line"]]))
        if owner in ("BurningBlood","StrikeDummy","Kunai") and function(path,handler):
            examples.setdefault(owner,{"kind":"Relic","rules":[]})["rules"].append(dict(event=n["value"],handler=analyze(path,handler)))
# Existing public D1.1 graph. Keep the population law and private sample worlds out of the encoder.
d11=REPO/"experiments/m1-core-d11/evidence/catalog.gz"
enemy=json.loads(gzip.decompress(d11.read_bytes()))["entries"]["KNOWLEDGE_DEMON_BOSS"]["graphs"][0]
examples["KnowledgeDemon"]={"kind":"Monster","states":enemy,"source_asset_sha256":hashlib.sha256(d11.read_bytes()).hexdigest()}
for power in ["FeelNoPain","DarkEmbrace","Corruption"]:
    fn="modify_card_cost" if power=="Corruption" else "dispatch_after_card_exhausted"
    examples["Power/"+power]={"kind":"Power","rule_context":analyze(CORE+"hooks.rs",fn),"selector":"PowerKind::"+power}
for owner,variant in [("BurningPact","DrawCards"),("KiChant","KiChantPick")]:
    dispatch=analyze(CORE+"lib.rs","apply_post_choice_effect")
    arm=[n for n in dispatch["nodes"] if any("PostChoiceEffect :: "+variant in s for s in n["scope"])]
    assert arm
    examples[owner]["resume"]={"source":dispatch["source"],"nodes":arm,"trigger":"PostChoiceEffect::"+variant}
    dep=(CORE+"lib.rs","resolve_exhaust_from_hand") if owner=="BurningPact" else (CORE+"fool.rs","ki_chant_pick")
    examples[owner]["dependencies"].append(analyze(*dep))
def asset(name,**kwargs):
    save(name,dict(schema="rep/0.1",source=source,version="0.113.0",**kwargs))
asset("rules.json.gz",rules=rules,callbacks=callbacks)
asset("examples.json.gz",entities=examples)
from ir import lower
entities=lower(cards,rules,examples,opcodes)
asset("mechanisms.json.gz",entities=entities)
for name,payload in table.items():
    effects=entities["Card/"+name]["rules"][0]["effects"]
    payload[1]=sum(1<<i for i,op in enumerate(opcodes) if any(e["op"]==op for e in effects))
    payload[2]=int(any(e["op"]=="OpaqueEffect" for e in effects))
asset("static.json",operators=opcodes,cards=table)
active=[name for name,c in cards.items() if c["active"]]
active_nodes=[n for name in active for n in rules[name].get("handler",{}).get("nodes",[])]
sites=[n for n in active_nodes if n["kind"] in ("method","call")]
asset("coverage.json",active_metrics=dict(call_sites=len(sites), operator_sites=sum("operator" in n for n in sites),
    linked_sites=sum("callee" in n for n in sites),scoped_controls=sum(n["kind"] in ("if","for","match") for n in active_nodes),
    opaque_controls=sum(n["kind"]=="control" for n in active_nodes),cards_with_operator=sum(bool(table[k][1]) for k in active),
    legal_upgrades=sum(bool(cards[k]["forms"][1]) for k in active),base_forms=sum(bool(cards[k]["forms"][0]) for k in active)),
    universe=len(cards),active=sum(c["active"] for c in cards.values()),
      registered=sum(c["registered"] for c in cards.values()),active_registered=sum(c["active"] and c["registered"] for c in cards.values()),
      forms=dict(collections.Counter("base_and_legal_upgrade" if c["forms"][1] else "base_only" if c["forms"][0] else "missing" for c in cards.values())),
      reach=dict(collections.Counter(c["reach"] for c in cards.values())),counts=counts,
      missing_handlers=[k for k,v in rules.items() if "opaque" in v], callback_owners=len(callbacks),
      unresolved_by_affected_cards=sorted(((k,len(v)) for k,v in unmapped.items()),key=lambda t:(-t[1],t[0])))
