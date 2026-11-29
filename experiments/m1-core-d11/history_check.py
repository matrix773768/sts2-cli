"""Cross-version checks using canonicalized move names only for audit matching."""
import re
from collections import Counter
from common import *
def main():
    current=read(E/"catalog.gz")["entries"]
    historical=read(HERE.parent/"m1-core2/catalog.json.gz")["graphs"]
    def canonical(x):return x.upper().removesuffix("_MOVE") if x else None
    records=[];seen=set();counts=Counter()
    for enc,entry in current.items():
        for w in entry["worlds"]:
            for e in w:
                pair=enc,e["graph"],e["species"]
                if pair in seen:continue
                seen.add(pair);old=historical.get(previous.name(e["species"]),[])
                old={canonical(x["MoveId"]):x for x in old}
                for key,node in entry["graphs"][e["graph"]].items():
                    h=old.get(canonical(key))
                    if not h:
                        counts["unmatched_node"]+=1;continue
                    if node["type"]!="move":
                        counts["branch_name_match_only"]+=1;continue
                    att=next((s for s in node["intents"] if "damage:" in s),"")
                    num=lambda s,k,base:int(re.search(k+r": (-?\d+)",s)[1]) if re.search(k+r": (-?\d+)",s) else base
                    new=[num(att,"damage",0),num(att,"hits",int(bool(att))),canonical(node["next"])]
                    ref=[h.get("BaseDamage"),h.get("Repeats"),canonical(h.get("next"))]
                    same=new==ref;counts["agree" if same else "different"]+=1
                    records.append(dict(encounter=enc,species=e["species"],move=key,rust=new,historical=ref))
    save(E/"history-check.gz",dict(fields=["base_damage","hits","next"],counts=counts,rows=records))
if __name__=="__main__":main()
