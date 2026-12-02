"""Describe public endpoint changes. Gross hit counts inside a native step are unobserved."""
from collections import Counter
import re
from rewards import progress

TARGET=re.compile(r"target: Some\((\d+)\)")
CARD=re.compile(r"hand_idx: (\d+)")
ZONES=("hand","discard","exhaust","play","top","bottom")
def kind(e):return e["kind"].split('"')[1]
def dif(a,b):
    return {k:b.get(k,0)-a.get(k,0) for k in a.keys()|b.keys() if b.get(k,0)!=a.get(k,0)}
def roster(board,ids):
    return {uid:(kind(e),e["hp"],e["max_hp"]) for uid,e in zip(ids,board["enemies"],strict=True)}

def project(board,ids,enc,first,cards,progress_fn=None):
    enemies=roster(board,ids)
    def name(idx):
        card=cards[idx]
        return card["kind"]+"+"+str(card["level"])
    inventory=Counter(name(i) for zone in ZONES for i in board[zone])
    for i,n in board["bag"]:inventory[name(i)]+=n
    return dict(board=board,enemy=enemies,progress=(progress_fn or progress)(enc,enemies.values(),first),
                powers=dict(board["powers"]),zones={k:len(board[k]) for k in ZONES},
                inventory=inventory,exhaust=Counter(name(i) for i in board["exhaust"]),
                belt=Counter(board["potions"]),bags=sum(n for c,n in board["bag"]))

def delta(a,b,step,ep,events):
    before=a["board"];after=b["board"]
    hits={};heals={};drops=[];kills=[];unknown=[];parts=[]
    for uid,(species,h,m) in a["enemy"].items():
        if uid not in b["enemy"]:
            unknown.append(uid);continue
        typ,h2,m2=b["enemy"][uid]
        if typ!=species:unknown.append(uid);continue
        if m!=m2:
            if species=="TestSubject" and m2 in (212,313):
                bars=[ep["first"],212,313]
                lo,hi=bars.index(m),bars.index(m2)
                if hi>lo:
                    hits[uid]=max(h,0)+sum(bars[lo+1:hi])+m2-max(0,min(h2,m2))
                    parts.append([species,m,m2])
                else:unknown.append(uid)
            elif species=="WaterfallGiant" and m2==999999999:
                hits[uid]=max(h,0);parts.append([species,m,m2])
            else:unknown.append(uid)
        elif m!=999999999:
            d=max(0,h)-max(0,h2)
            if d>0:hits[uid]=d
            if d<0:heals[uid]=-d
            if h>0>=h2:
                drops.append(uid)
                # Only count permanent objective units with a verified terminal bar.
                if species in ("Queen","TorchHeadAmalgam","Crusher","Rocket","KinPriest","Aeonglass","KnowledgeDemon","TheInsatiable") or (species=="TestSubject" and m==313):
                    kills.append(uid)
    match=TARGET.search(step["action"])
    target=step["enemy_ids"][int(match[1])] if match and int(match[1])<len(step["enemy_ids"]) else None
    hand_gain=Counter(after["hand"])-Counter(before["hand"])
    power=dif(a["powers"],b["powers"])
    action=step["action"]
    play=CARD.search(action)
    card=ep["cards"][before["hand"][int(play[1])]] if action.startswith("PlayCard") and play else None
    prep=(after["energy"]>before["energy"] or (card and card["card_type"]=="Power" and power)
          or (not action.startswith("EndTurn") and bool(hand_gain)))
    # Do not attribute natural draws after the boundary to the action that ended the prior turn.
    actual=Counter();hp_lost=0;incoming=0;blocked=0;unassigned=[]
    for uid,whose,old,new,absorbed,dealer,source,turn in events:
        # Clamp overkill and preserve self-paid HP separately from enemy-attributed hits.
        amount=max(0,max(old,0)-max(new,0))
        if whose=="player":
            hp_lost+=amount;blocked+=absorbed
            if dealer.startswith("enemy:"):incoming+=amount
        elif uid in a["enemy"] or uid in b["enemy"]:
            actual[uid]+=amount
        else:unassigned.append([uid,whose,amount])
    result=dict(hits=hits,heals=heals,drops=drops,kills=kills,unknown=unknown,parts=parts,target=target,
                actual=actual,player_loss=hp_lost,incoming=incoming,blocked=blocked,unassigned=unassigned,
                drink=int(action.startswith("DrinkPotion")),discard_potion=int(action.startswith("DiscardPotion")),
                card=card["kind"] if card else None,prep=bool(prep),block=after["block"]-before["block"],
                hp=after["hp"]-before["hp"],dmg=sum(hits.values()))

    if ep.get("ordinary_labels"):
        # Only post-selection native damage writes can witness a lethal hit.
        # A removed unit alone can have escaped or transformed.
        zero={uid for uid,species,old,new,*_ in events
              if species!="player" and old>0>=new
              and any(uid in n["enemy"] and n["enemy"][uid][0]==species for n in (a,b))}
        down={u for u in zero if u not in b["enemy"] or b["enemy"][u][1]<=0}
        live={u for u in a["enemy"].keys() & b["enemy"].keys()
              if a["enemy"][u][0]==b["enemy"][u][0] and b["enemy"][u][1]>0
              and (a["enemy"][u][1]<=0 or u in zero)}
        result.update(zero=zero,observed_down=down,returned_alive=live,
                      arrived=b["enemy"].keys()-a["enemy"].keys(),
                      departed=a["enemy"].keys()-b["enemy"].keys(),kills=[],dmg=sum(actual.values()))
    return result

def effect(a,b,changes,boundary,win):
    before=a["board"];after=b["board"];hits=Counter();heals=Counter();targets=[]
    actual=Counter()
    for c in changes:
        hits.update(c["hits"]);heals.update(c["heals"])
        actual.update(c["actual"])
        if c["target"] is not None:targets.append(c["target"])
    def ids(k):return sorted({uid for c in changes for uid in c[k]})
    power=dif(a["powers"],b["powers"])
    z=dict(damage=sum(actual.values()),target_damage={uid:actual[uid] for uid in dict.fromkeys(targets)},
           actual_hits=dict(actual),bar_damage=sum(hits.values()),unassigned_events=[e for c in changes for e in c["unassigned"]],
           player_hit_loss=sum(c["player_loss"] for c in changes),enemy_attributed_loss=sum(c["incoming"] for c in changes),
           absorbed=sum(c["blocked"] for c in changes),
           settlement_hit_loss=changes[-1]["player_loss"] if boundary in ("C","terminal") else None,
           settlement_enemy_loss=changes[-1]["incoming"] if boundary in ("C","terminal") else None,
           settlement_hp_delta=changes[-1]["hp"] if boundary in ("C","terminal") else None,
           hits=dict(hits),healing=dict(heals),unresolved_ids=ids("unknown"),dropped=ids("drops"),permanent_kills=ids("kills"),
           targeted_kills=sorted(set(targets)&set(ids("kills"))),phase_changes=[x for c in changes for x in c["parts"]],
           hp=after["hp"]-before["hp"],block=after["block"]-before["block"],energy=after["energy"]-before["energy"],
           stars=after["stars"]-before["stars"],gold=after["gold"]-before["gold"],powers=power,
           strength=power.get("Strength",0),zones=dif(a["zones"],b["zones"]),bag=b["bags"]-a["bags"],
           inventory=dif(a["inventory"],b["inventory"]),exhausted=dif(a["exhaust"],b["exhaust"]),
           potion_delta=dif(a["belt"],b["belt"]),
           drinks=sum(c["drink"] for c in changes),discard_potions=sum(c["discard_potion"] for c in changes),
           cards_played=dict(Counter(c["card"] for c in changes if c["card"])),progress0=a["progress"],progress1=b["progress"],
           resolution_hp=after["hp"] if boundary in ("C","terminal") else None,
           resolution_loss=max(0,before["hp"]-after["hp"]) if boundary in ("C","terminal") else None,
           victory=win if boundary=="terminal" else None)
    if "zero" in changes[0]:
        down=ids("observed_down")
        z.update(hp_zero_targets=ids("zero"),observed_down=down,
                 targeted_down=sorted(set(targets)&set(down)),returned_alive=ids("returned_alive"),
                 roster_arrivals=ids("arrived"),roster_departures=ids("departed"),
                 permanent_kills=None,targeted_kills=None,progress0=None,progress1=None)
    return z
