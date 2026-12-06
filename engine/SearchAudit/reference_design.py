"""Freeze the supplemental reference-cost panel without consulting continuation outcomes."""
from collections import Counter, defaultdict
from time import time

from search_census import ROOMS, phy, rank, root
from search_study import OUT, open_pin, read, save, sha


def build():
    base=read(OUT/"roots.json")
    census=read(OUT/"census.json")
    slots=defaultdict(Counter)
    interesting=defaultdict(list)
    known={z["id"].rsplit(":",1)[0] for z in base["pilot"]+base["remainder"]}
    for src in census["files"]:
        for f in read(open_pin(src)):
            if "failure" in f:
                continue
            j, panel = f["job"], f["panel"]
            room = j["room"] if j["room"] in ROOMS else "Ordinary"
            encounter=phy(f)
            bs=[]
            for row in f["rows"]:
                is_B=not row["has_reference"] and row["count"]>0
                kind="B" if is_B else ("C" if not row["has_reference"] else
                                       ("A" if row["choice"] is not None else "reference_singleton"))
                groups=(panel,panel+"/"+room,panel+"/enc/"+j["enc"],panel+"/turn/"+str(row["turn"]))
                for k in groups:
                    slots[k].update(queries=1)
                    slots[k][kind]+=1
                    if is_B:
                        slots[k]["B_candidates"]+=row["count"]
                        slots[k]["B_hist/"+str(row["count"])]+=1
                        stop=row["stats"]["reference_stop"]
                        slots[k]["B_stop/"+stop]+=1
                        if row["reference_barrier"]:
                            b=row["reference_barrier"]
                            slots[k]["B_barrier/"+b["event"]+"/"+b["binding"]["kind"]]+=1
                        slots[k]["B_singleton" if row["count"]==1 else "B_reference_only_gate"]+=1
                if is_B: bs.append(row)
            if panel=="Hard" and room in ROOMS and bs and encounter not in known:
                r=min(bs,key=lambda row:rank("reference-query",encounter,row["step"]))
                interesting[room].append(root(f,r,"reference","D96_gate_only"))
    extra={}
    for room in ROOMS:
        pool=sorted(interesting[room],key=lambda x:rank("reference-entrance",x["id"]))
        extra[room]=pool[:32]
    sequence=[x for pack in zip(*(extra[room] for room in ROOMS),strict=True) for x in pack]
    assert len(sequence)==64 and len({x["id"] for x in sequence})==64
    payload=dict(change="Freeze an additional 64 D96 gate-only roots, half Elite and half Boss; keep every D96 candidate at every B root",
                 previous=sha(OUT/"roots.json"), freeze_epoch=time(), coverage=slots,
                 pilot=base["pilot"]+sequence[:8], reference_remainder=sequence[8:],
                 remainder=base["remainder"], targets=dict(representative=192,targeted=64,reference=64))
    save(OUT/"reference-design.json",payload)
    print("reference design",len(payload["pilot"]),len(payload["reference_remainder"]),len(payload["remainder"]))


if __name__ == "__main__":
    build()
