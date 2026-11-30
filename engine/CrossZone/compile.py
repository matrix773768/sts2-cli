"""Compile directed mechanism ports for each frozen form. Zone ports are bound per frame."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = REPO / "experiments/m1-rep-3b"
BASE = REPO / "experiments/m1-rep-3a/mechanisms.json"

def compile_relations():
    table = json.loads(BASE.read_bytes())
    forms = {}
    names = {"access/hand", "access/discard", "access/exhaust", "access/play",
             "access/top", "access/next_top", "access/bottom", "access/bag", "acquire/deck",
             "availability/current","availability/potential"}
    for owner, pair in table["owners"].items():
        forms[owner] = []
        for sparse, masks in pair:
            fields = {table["vocab"][i]:v for i,v in sparse}
            send, receive = set(), set()
            for bit, resource in enumerate(table["resources"]):
                key = "resource/" + resource
                if masks[0] & (1 << bit): receive.add(key)
                if masks[1] & (1 << bit): send.add(key)
                if masks[4] and masks[1] & (1 << bit): send.add("modifier/"+resource)
                if masks[1] & (1 << bit): receive.add("modifier/"+resource)
            if fields.get("operand/cost",0)>0: receive.add("resource/energy")
            for bit,event in enumerate(table["events"]):
                key = "event/"+event
                if masks[2] & (1 << bit): receive.add(key)
                if masks[3] & (1 << bit): send.add(key)
            if "possible/Draw" in fields:
                receive.update(("access/next_top","access/top","access/bag","access/bottom","arrival/top"))
                send.add("arrival/hand")
            for label in fields:
                parts=label.split("/")
                if "from_zone" in parts and not label.startswith("Exhaust/self"):
                    z=parts[-1]
                    if z in ("discard","exhaust","hand","play"): receive.add("access/"+z)
                if "to_zone" in parts:
                    z={"known_top":"top"}.get(parts[-1],parts[-1])
                    send.add("arrival/"+z)
                    if z=="hand":
                        receive.add("acquire/deck")
                        send.add("availability/potential")
            applies = sorted(k.removeprefix("ApplyPower/detail/power/") for k in fields if k.startswith("ApplyPower/detail/power/"))
            enemy = any(k.startswith("ApplyPower/subject/enemy") for k in fields)
            for power in applies: send.add("apply/"+power)
            if owner.startswith("power/"): receive.add("apply/"+owner[6:])
            names.update(send | receive)
            forms[owner].append(dict(send=sorted(send),receive=sorted(receive),applies=applies,enemy=enemy))
    # A card granting a power carries its conditional ports while it is still a card.
    # Actual public power rows use a separate ownership scope at binding time.
    for owner, pair in forms.items():
        if owner.startswith("power/"): continue
        for form in pair:
            for power in form["applies"]:
                found=forms.get("power/"+power)
                if found:
                    for side in ("send","receive"):
                        inherited={("potential/"+k if side=="receive" and k.startswith("event/") else k) for k in found[0][side]}
                        form[side]=sorted(set(form[side])|inherited)
                        names.update(inherited)
    for pair in forms.values():
        for f in pair:
            f["send"]=sorted(set(f["send"])|{"potential/"+k for k in f["send"] if "potential/"+k in names})
    names=sorted(names)
    for pair in forms.values():
        for f in pair:
            for side in ("send","receive"): f[side]=[names.index(k) for k in f[side]]
            del f["applies"]
    data=dict(schema="rep/cross-zone-1",base=hashlib.sha256(BASE.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
              names=names,forms=forms)
    OUT.mkdir(exist_ok=True)
    path=OUT/"relations.json"
    path.write_bytes((json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode())
    return path
if __name__=="__main__": compile_relations()
