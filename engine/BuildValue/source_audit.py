"""Audit only training-world offers, coverage, growth stages and co-occurrence."""
from collections import Counter, defaultdict
from itertools import combinations
import re
from time import perf_counter

from bv_paths import OUT, open_pin, read, save, sha
from bv_features import fingerprint
from semantics import make_records


def families(x):
    cards=set()
    for c in x["deck"]:
        for trigger,guard,obj,effect,amount,timing,mode in make_records(0,c["kind"],c)[0]:
            if effect=="exhaust_other" or effect=="exhaust_self":
                cards.add("exhaust_producer")
            if trigger=="card_exhausted":
                cards.add("exhaust_response")
            if effect=="lose_hp":
                cards.add("hp_loss_producer")
            if trigger=="receive_damage":
                cards.add("hp_loss_response")
            if effect=="draw":
                cards.add("draw")
            if effect=="energy":
                cards.add("energy")
            if "strike_tagged" in guard:
                cards.add("strike_scaling")
            if effect=="set_cost":
                cards.add("cost_modifier")
    return cards


def audit():
    begin=perf_counter()
    plan=OUT/"plan-train.json.gz"
    source=read(plan)["rows"]
    offered=Counter()
    chosen=Counter()
    deck_cards=Counter()
    acquired=Counter()
    source_status=Counter()
    phases=Counter()
    wanted=Counter()
    cooccurrences=Counter()
    fingerprint_counts=Counter()
    for g in source:
        v=g["views"][0]
        public=v["public"]
        sig=fingerprint(public)
        fingerprint_counts[sig]+=1
        phase="initial" if public["floor"]==0 else "early" if public["floor"]<=5 else "middle" if public["floor"]<=10 else "late"
        phases[phase]+=1
        wanted[v["wanted"]]+=1
        source_status[g["source_status"]]+=1
        multiset=Counter(c["kind"] for c in public["deck"])
        deck_cards.update(multiset)
        acquired.update(set(multiset))
        tags=sorted(families(public))
        cooccurrences.update(tuple(k for k in pair) for pair in combinations(tags,2))
        world=read(open_pin(g["source"]))["world"]
        for row in world["rows"]:
            name=row["menu"][row["action"]]
            if not name.startswith("PickCardReward {") or not row["offers"]["cards"]:
                continue
            menu={x[0] for x in row["offers"]["cards"]}
            offered.update(menu)
            index=re.search(r"idx: Some\((\d+)\)",name)
            if index and int(index[1])<len(row["offers"]["cards"]):
                chosen[row["offers"]["cards"][int(index[1])][0]]+=1
    coverage={c:dict(offered=offered[c],selected=chosen[c],in_builds=acquired[c],card_instances=deck_cards[c],
                    take_given_offer=chosen[c]/offered[c] if offered[c] else None)
              for c in sorted(offered.keys()|deck_cards.keys())}
    save(OUT/"training-source-coverage.json",dict(plan=sha(plan),worlds=len(source),source_status=source_status,
          actual_stage=phases,requested_stage=wanted,distinct_fingerprints=len(fingerprint_counts),
          duplicates=sum(n-1 for n in fingerprint_counts.values()),
          mechanic_cooccurrence={"/".join(k):n for k,n in cooccurrences.items()},cards=coverage,wall=perf_counter()-begin))
    print("train source coverage",len(source),"worlds",len(fingerprint_counts),"fingerprints",len(coverage),"cards",flush=True)


if __name__=="__main__":
    audit()
