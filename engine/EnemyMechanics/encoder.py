"""v0.113.0 D-entry. Names resolve references only, never become learned features."""
from collections import Counter
import functools
import re
import numpy as np

# Annotations checked against the frozen Rust callbacks. Unknown callbacks are
# explicitly masked. Numeric thresholds and target roles are semantic fields.
POWER={
 "Ritual":("turn_end","self","strength"),"Thorns":("attacked","player","damage"),
 "Skittish":("unblocked_card_hit_once_per_turn","self","block"),
 "Reattach":("death_with_living_linked_ally","self","revive"),
 "SteamEruption":("death","self","revive"),"Artifact":("debuff_received","self","prevent"),
 "Plating":("turn_end","self","block"),"Strength":("attack","self","damage"),
 "PossessStrength":("death","player","restore_stat"),"PossessSpeed":("death","player","restore_stat")}
MOVES={("KnowledgeDemon","CURSE_CHECK"):("counter_lt","self","branch",3),
       ("KnowledgeDemon","PONDER"):("on_move","self","heal",30),
       ("KnowledgeDemon","CURSE_OF_KNOWLEDGE"):("on_move","player","curse_choice",1),
       ("Myte","TOXIC_MOVE"):("on_move","player_hand","add_status",2),
       ("Ovicopter","LAY_EGGS_MOVE"):("on_move","open_ally_slots","summon",3)}
FIELDS="move random condition attack hits block heal buff debuff strength growth weaken vulnerable summon status stun sleep escape deathblow unknown_payload once edge_count cannot_repeat once_only max_times cooldown weight_min weight_max counter owner global threshold add_status curse_choice follow_missing".split()
def template(species,nodes):
    table={}
    for key,source in nodes.items():
        row=source.copy()
        if (species,key) in MOVES:row["callback"]=MOVES[species,key]
        row["callback_coverage"]="audited_component" if "callback" in row else "unknown"
        table[key]=row
    return table

def node_values(node):
    f=Counter({node["type"]:1});edges=[]
    if node["type"]=="move":
        f["once"]=int(node["once"]);edges=[node["next"]] if node["next"] else []
        f["follow_missing"]=not edges
        for intent in node["intents"]:
            typ=intent.split(" ")[0];nums={k:int(v) for k,v in re.findall(r"(damage|hits|block|amount): (-?\d+)",intent)}
            if typ in ("Attack","MultiAttack","DeathBlow"):
                f["attack"]+=nums.get("damage",0);f["hits"]+=nums.get("hits",1)
            if typ in ("Defend","Buff","Debuff"):
                f[{"Defend":"block","Buff":"buff","Debuff":"debuff"}[typ]]+=nums.get("block",nums.get("amount",0))
                f["unknown_payload"]+=not any(nums.values())
                for kind,label in [("Strength","strength"),("Ritual","growth"),("Weak","weaken"),("Vulnerable","vulnerable")]:
                    if "kind: "+kind+"," in intent:f[label]+=nums.get("amount",0)
            f[{"StatusCard":"status","DebuffStrong":"debuff","Unknown":"unknown_payload"}.get(typ,typ.lower())]+=int(typ not in ("Attack","MultiAttack","Defend","Buff","Debuff"))
    else:
        branches=node["branches"];edges=[b["to"] for b in branches]
        if node["type"]=="random":
            weights=[b["weight"] for b in branches];f["weight_min"]=min(weights);f["weight_max"]=max(weights)
            for b in branches:
                f["cannot_repeat"]+=b["repeat"]=="CannotRepeat";f["once_only"]+=b["repeat"]=="UseOnlyOnce"
                f["max_times"]=max(f["max_times"],b["max"]);f["cooldown"]=max(f["cooldown"],b["cooldown"])
        else:
            for b in branches:f[b["predicate"]]+=1
            f["unknown_payload"]=int("callback" not in node)
    if "callback" in node:
        trigger,target,effect,amount=node["callback"]
        f["threshold" if effect=="branch" else effect]+=amount
    f["edge_count"]=len(edges)
    v=np.array([f[k] for k in FIELDS],float)
    return np.sign(v)*np.log1p(abs(v)),edges

def propagate(nodes):
    # Each path follows the actual edge endpoints. Envelopes describe possible
    # successors, including history-constrained ones; they are not probabilities.
    names=sorted(nodes);ix={k:i for i,k in enumerate(names)}
    pairs=[node_values(nodes[k]) for k in names]
    x=np.stack([v for v,_ in pairs]);lo=x;hi=x
    channels=[x];edges=[[ix[t] for t in ts] for _,ts in pairs]
    for hop in range(3):
        lo=np.stack([lo[js].min(0) if js else np.zeros(x.shape[1]) for js in edges])
        hi=np.stack([hi[js].max(0) if js else np.zeros(x.shape[1]) for js in edges])
        channels.extend([lo,hi])
    # Couple each destination to its own base weight, repeat constraint or
    # predicate priority. Conditional edges have no probability imputation.
    edge_rows=[]
    for k,js in zip(names,edges):
        row=nodes[k];u=np.zeros((3,x.shape[1]))
        for j,(b,t) in enumerate(zip(row.get("branches",[]),js)):
            if row["type"]=="random":
                u[0]+=b["weight"]*x[t]
                u[1]+=(b["repeat"]!="CanRepeatForever")*x[t]
                u[2]+=(b["cooldown"]+b["max"])*x[t]
            else:
                u[0]+=x[t]/(j+1)
                u[1]+=(b["predicate"]=="counter")*x[t]
                u[2]+=(b["predicate"]=="owner")*x[t]
        edge_rows.append(u.ravel())
    channels.append(np.stack(edge_rows))
    z=np.concatenate(channels,axis=1)
    # Retain associations between source and destination payloads in the pool.
    pooled=np.concatenate((z.mean(0),x.max(0),(x*channels[2]).mean(0)))
    return {k:np.r_[z[i],pooled] for i,k in enumerate(names)}

PASSIVE_TYPES=sorted(set(POWER.values()))
@functools.lru_cache(maxsize=None)
def projection(n):
    return np.random.default_rng(701).choice([-1.,1.],(n,64))/np.sqrt(n)

def encode(entry):
    tables={}
    lineups=[]
    for world in entry["worlds"]:
        entities=[]
        for slot,e in enumerate(world):
            k=e["species"],e["graph"]
            if k not in tables:tables[k]=propagate(template(k[0],entry["graphs"][k[1]]))
            node=tables[k][e["opening"]]
            passive=np.zeros(len(PASSIVE_TYPES)+1)
            for kind,n in e["powers"]:
                key=POWER.get(kind);passive[PASSIVE_TYPES.index(key) if key else -1]+=np.sign(n)*np.log1p(abs(n))
            entities.append(np.r_[np.log1p(e["hp"]),np.log1p(e["block"]),e["counter"],passive,node])
        z=np.stack(entities)
        # Preserve joint spawn/phase variation and slot-conditioned contributions.
        order=np.arange(1,len(z)+1)[:,None]
        lineups.append(np.r_[len(z),z.sum(0),z.max(0),(order*z).mean(0)])
    a=np.stack(lineups);v=np.r_[a.mean(0),a.std(0)]
    return np.r_[np.log1p(a[:,0]).mean(),np.log1p([sum(e["hp"] for e in w) for w in entry["worlds"]]).mean(),
                 a[:,1].mean(),v@projection(len(v))].astype(np.float32)
