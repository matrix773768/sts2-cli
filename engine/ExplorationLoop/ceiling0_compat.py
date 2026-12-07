"""Audit the supplied vocabularies without remapping unknown IDs into inference."""
from collections import Counter, defaultdict
import re

from ceiling0_paths import DEPS, OUT, RAW, pin, read, save
from special_portfolio_data import get

KINDS=("card","relic","potion","monster","encounter","power","character","verb")


def root_ids(roots):
    seen=defaultdict(set)
    actions=Counter()
    for root in roots:
        s=root["observation"]
        b=s["board"]
        seen["encounter"].add(root["encounter"])
        for pile in (b["hand"],b["discard"],b["exhaust"],b["play"],b["top"],b["bottom"],s["deck"],
                     [card for card,_ in b["bag"]]):
            seen["card"].update(v["kind"] for v in pile)
        seen["relic"].update(n for n,_ in b["relics"])
        seen["potion"].update(b["potions"])
        seen["power"].update(n for n,_ in b["powers"])
        seen["character"].add("IRONCLAD")
        for enemy in b["enemies"]:
            seen["monster"].add(re.sub(r'MonsterId\("(.*)"\)',r"\1",enemy["kind"]))
            seen["power"].update(n for n,_ in enemy["powers"])
        for _,text,_ in s["menu"]:
            actions[re.split(r"[ {(]",text,1)[0]]+=1
    return {k:sorted(v) for k,v in seen.items()},actions


def identifier(name):
    return re.sub(r"[^a-z0-9]","",name.lower())


def match(entries,names,kind):
    by=defaultdict(list)
    for number,name in enumerate(entries):
        by[identifier(name)].append((number,name))
    found={}
    unresolved={}
    for name in names:
        key=identifier(name)
        candidates=by[key]
        if not candidates and kind=="card" and key.endswith("card"):
            candidates=by[key[:-4]]
        if not candidates and kind=="power":
            candidates=by[key+"power"]
        if len(candidates)==1:
            found[name]=candidates[0]
        else:
            unresolved[name]=candidates
    return found,unresolved


def catalog_rows(catalog,kind,index):
    return catalog["categories"].get(kind,{}).get(str(index))


def mechanics(row):
    if isinstance(row,list):
        return [mechanics(r) for r in row]
    if isinstance(row,dict):
        return {k:v for k,v in row.items() if k not in {"text","name","description"}}
    return row


def run():
    roots=get(read(OUT/"roots.json")["public"])
    observed,actions=root_ids(roots)
    vocab=DEPS/"advisor-v1.7.4/vocab"
    old=vocab/"v01131"
    new=vocab
    vv=[read(d/"vocab.json") for d in (old,new)]
    cc=[read(d/"catalog.json") for d in (old,new)]
    fields={}
    labels={}
    for kind in KINDS:
        first,second=(x["categories"].get(kind,{}).get("entries",[]) for x in vv)
        lookup=[]
        for entries in (first,second):
            lookup.append(match(entries,observed.get(kind,[]),kind))
        a,b=(dict((x,i) for i,x in enumerate(v)) for v in (first,second))
        fields[kind]=dict(old=len(first),new=len(second),missing=sorted(a.keys()-b.keys()),added=sorted(b.keys()-a.keys()),
                          moved=sorted(x for x in a.keys()&b.keys() if a[x]!=b[x]))
        same_names=set(lookup[0][0])&set(lookup[1][0])
        changed=[]
        for name in sorted(same_names):
            l,r=(x[0][name][0] for x in lookup)
            u,v=catalog_rows(cc[0],kind,l),catalog_rows(cc[1],kind,r)
            if u!=v:
                changed.append(dict(name=name,old=u,new=v,metadata_only=mechanics(u)==mechanics(v)))
        labels[kind]=dict(native=len(observed.get(kind,[])),recognized=[len(q[0]) for q in lookup],
                          unresolved=[q[1] for q in lookup],changed=changed)
    data=dict(roots=len(roots),identity="lexical audit only; no IDs inferred for policy",official_0_113_1="v1.1",
              official_0_114_0="v2.2",unsupported_stock_flags=[25,26],options_required=["Calc5 Truth","Calc6 Truth"],
              names=labels,menu_action_kinds=actions,vocab_changes=fields)
    file=RAW/"compatibility.json"
    save(file,data)
    receipt=dict(roots=data["roots"],action_kinds=actions,unsupported_stock_flags=[25,26],
                 categories={k:dict(old=v["old"],new=v["new"],moved=len(v["moved"]),added=len(v["added"]),missing=len(v["missing"]))
                    for k,v in fields.items()},root_names={k:dict(native=v["native"],recognized=v["recognized"],
                    changed=len(v["changed"]),nontext_changes=sum(not r["metadata_only"] for r in v["changed"]),
                    unresolved=v["unresolved"]) for k,v in labels.items()},details=pin(file))
    save(OUT/"compatibility.json",receipt)
    print("Published vocab compatibility",receipt["root_names"],flush=True)


if __name__=="__main__":
    run()
