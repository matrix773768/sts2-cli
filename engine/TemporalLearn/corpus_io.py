"""Verified TEMP-2A joins. G aliases use original natural C identities."""
from collections import defaultdict
from zlib import crc32

from study_paths import INDEX, TWO_A, ROOMS, read, sha
from corpus import pinned

G,N=0,1
NATURAL,DEPLOYED,ALTERNATIVE,LATER=0,1,2,3


def encounter_code(name):
    return crc32(name.encode())


def row(board,deck,y,room,seed,offset,point,pool,role,enc):
    assert board["phase"]=="PlayerTurnStart" and board.get("terminal") is not True
    return board,deck,board["hp"]-y,(ROOMS.index(room),pool,seed,offset,point,role,encounter_code(enc),board["hp"],y)


def manifest():
    info=read(TWO_A/"archive.json")
    data=read(INDEX)
    assert sha(INDEX)==info["files"][INDEX.name] and info["state"]==data["identity"]
    assert sum(len(r["admit"]) for r in data["shards"])==65536
    cat=TWO_A/"legacy-catalog.json.gz"
    assert sha(cat)==data["legacy_catalog"]
    return data,read(cat)


def branch_shard(ref, identity):
    receipt=pinned(ref)
    assert receipt["identity"]==identity
    ps=receipt["proofs"]
    pairs=pinned(ps["pairs"])["rows"]
    naturals=pinned(ps["natural"])["rows"]
    natural={n["id"]:n for n in naturals if "id" in n}
    branches={r["id"]:r for r in pinned(ps["branches"])["rows"]} if ref["admit"] else {}
    for idx in ref["admit"]:
        g=pairs[idx]
        assert g["id"]==receipt["groups"][idx]["id"]
        if g["split"]!="train":
            assert g["split"]=="holdout"
            continue
        e=natural[g["natural"]]
        assert g["split"]==e["split"] and e["proof"]
        args=g["room"],g["seed"],g["offset"]
        main,*alts=g["choices"]
        assert main["record"]==e["id"] and all(a["record"] in branches for a in alts)
        for j,c in enumerate(g["choices"]):
            point=main["C_index"] if j==0 else g["step"]
            rec=row(c["C"],e["deck"],c["hp"],*args,point,G,DEPLOYED if j==0 else ALTERNATIVE,g["enc"])
            assert c["target"]==rec[2]
            yield rec
        for c in alts:
            b=branches[c["record"]]
            proof=b["proof"]
            assert b["group"]==g["id"] and b["split"]==e["split"] and proof["hp"]==b["hp"]==c["hp"]
            assert len(proof["full_C"])==len(proof["full_tape"])==64
            for at,board in b["later_C"]:
                yield row(board,e["deck"],b["hp"],*args,at,N,LATER,g["enc"])
    if ref["origin"]!="12J":
        for e in naturals:
            if e.get("split")!="train" or "proof" not in e:
                continue
            for j,(_,board) in enumerate(e["natural"]["C"]):
                yield row(board,e["deck"],e["result"]["hp"],e["room"],e["seed"],e["offset"],j,N,NATURAL,e["enc"])


def legacy_shard(ref):
    for e in pinned(ref)["records"]:
        assert e["verified"]
        for j,(_,board) in enumerate(e["C"]):
            yield row(board,e["deck"],e["hp"],e["room"],e["seed"],e["offset"],j,N,NATURAL,e["enc"])


def dev_groups(path):
    p=read(path)
    refs={r["path"]:r for r in p["batches"]}
    used=defaultdict(set)
    for k in p["groups"]:
        assert k["seed"] not in used[k["room"]]
        used[k["room"]].add(k["seed"])
        x=pinned(refs[k["shard"]])
        assert x["identity"]==p["identity"]
        root=x["roots"][k["row"]]
        assert root["id"]==k["id"] and root["split"]=="development"
        entry=next(n for n in x["natural"] if n["id"]==root["natural"])
        yield entry,root
