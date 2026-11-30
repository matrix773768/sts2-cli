"""Lower evidence to partial rules. Every rule carries an opaque remainder."""
import re

def expression(value, dependencies=None):
    if dependencies is None:
        fields=re.findall(r"\b(?:state|card|ctx|power)\b(?: \. [A-Za-z_]\w*)+",value)
        dependencies=sorted(set(fields)) or None
    return {"language":"rust", "text":value, "dependencies":dependencies}

def rule(owner, event, phase, evidence, signature=None):
    nodes=evidence.get("nodes",[])
    span=evidence["source"]
    reads=sorted({n["value"] for n in nodes if n["kind"]=="field"})
    writes=sorted({n["value"] for n in nodes if n["kind"]=="write"})
    effects=[]
    for node in nodes:
        if node["kind"] not in ("call","method","write","if","for","match","control"):
            continue
        op=node.get("operator")
        if not op:
            op={"if":"Condition","for":"Loop","match":"Match","write":"Assign"}.get(node["kind"],"OpaqueEffect")
        site=[span[0],node["line"],node["end"]]
        args=node["args"]
        effect=dict(op=op,source=site,order=len(effects),guards=[expression(s) for s in node["scope"]],
                    callee=node.get("callee"),operand=expression(node["value"]),arguments=[expression(s) for s in args])
        callee=node.get("callee") or ["",""]
        if op=="Damage":
            effect["target"]=expression("alive enemies" if "all_" in callee[1] else args[1])
        elif op=="GainMaxHP":
            effect["target"]=expression(args[1])
        elif op=="ApplyPower":
            effect["target"]=expression("player" if callee[1]=="apply_power_to_player" else args[1])
        elif op in ("Draw","Energy","Block","PlayerChoice"):
            effect["target"]=expression("player")
        if op=="OpaqueEffect":
            effect["unresolved"]={"reason":node.get("diagnostic","control transfer or macro needs lowering"),
                "known_reads":reads if nodes else None,"known_writes":writes if nodes else None,"impact":"enclosing handler; transitive access unknown"}
        effects.append(effect)
    effects.append({"op":"OpaqueEffect","order":len(effects),"source":span,"guards":[],
        "unresolved":{"reason":"partial lowering: early exits, indirect effects, aliases, and hook scheduling require resolution",
                      "known_reads":reads if nodes else None,"known_writes":writes if nodes else None,"impact":"whole rule"}})
    return {"owner":owner,"event":{"kind":event,"parameters":signature},"phase":phase,"priority":None,"effects":effects,"body_expression":expression(evidence["rust_body"]) if "rust_body" in evidence else None}

def lower(cards, rules, examples, opcodes):
    entities={}
    for key,row in rules.items():
        f=row.get("handler",{"source":[row.get("opaque",{}).get("source"),None,None]})
        entities["Card/"+key]={"kind":"Card","rules":[rule("Card/"+key,"PlayCard","on_play",f,["state","optional target"])],
                              "variables":[]}
    for key in ("BurningPact","KiChant"):
        owner="Card/"+key
        resume=examples[key]["resume"]
        entities[owner]["rules"].append(rule(owner,resume["trigger"],"resume",resume,["state","post choice parameter"]))
    for key,row in examples.items():
        if row.get("kind")=="Relic":
            owner="Relic/"+key
            rs=[]
            for r in row["rules"]:
                phase="modify_additive" if r["event"]=="register_modify_damage_additive" else "event_response"
                rs.append(rule(owner,r["event"].removeprefix("register_"),phase,r["handler"]))
            entities[owner]={"kind":"Relic","rules":rs,"variables":[]}
    entities["Relic/Kunai"]["variables"]=[{"owner":"Relic/Kunai","field":"counter","lifetime":"relic instance","resets":["before player turn","after combat"]}]
    for key in ("Power/Corruption","Power/DarkEmbrace","Power/FeelNoPain"):
        r=examples[key]
        event="ModifyCardCost" if key.endswith("Corruption") else "AfterCardExhausted"
        # Keep the common dispatch body as evidence. Other power arms are outside this owner's rule.
        src=r["rule_context"]["source"]
        effects=[n for n in r["rule_context"]["nodes"] if any(r["selector"].replace("::"," :: ") in g for g in n["scope"])]
        entities[key]={"kind":"Power","rules":[rule(key,event,"modifier" if event=="ModifyCardCost" else "event_response",dict(source=src,nodes=effects))],"variables":[]}
    key="Monster/KnowledgeDemon"
    entities[key]={"kind":"Monster","states":examples["KnowledgeDemon"]["states"],"variables":[],
                  "rules":[rule(key,"SelectMove","enemy_ai",{"source":["experiments/m1-core-d11/evidence/catalog.gz",None,None]})]}
    return entities
