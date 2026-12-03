"""Validate archived evidence and check live policy identity on unchanged action tapes."""
import re
from xml.etree import ElementTree
from produce import OUT, DATA, REPO, MODELS, START, CONF, read, save, zipped, assets
def verify():
    natural=read(OUT/"data-index.json")
    screens=read(OUT/"screen-index.json")
    assert screens["matched_outside_steps"]==natural["decisions"]
    resolved=natural["partition_counts"]
    assert sum(v for k,v in resolved["train"].items() if not k.startswith("CF/"))==14336
    assert sum(v for k,v in resolved["dev"].items() if not k.startswith("CF/"))==2048
    confirm=read(OUT/"confirm.json")
    seen=set();unchanged={"B":0,"C":0};unresolved=[]
    for entry in confirm["shards"]:
        chunk=zipped(assets.verify(entry))
        rows={}
        for r in chunk["rows"]:
            rows.setdefault(r["world"],{})[r["arm"]]=r
            if r["status"] not in ("Boss1Clear","Death"):
                unresolved.append(dict(arm=r["arm"],world=r["world"],status=r["status"],floor=r["end"]["floor"],reached=r["reached"]))
        for w,triplet in rows.items():
            assert w not in seen and set(triplet)==set("ABC")
            seen.add(w);a=triplet["A"]
            for arm in "BC":
                r=triplet[arm]
                assert a["boss"]==r["boss"] and r["split"]=="confirm"
                if all(x[1]==x[2] for x in r["all_card_picks"]):
                    assert (r["hash"],r["steps"],r["end"],r["status"])==(a["hash"],a["steps"],a["end"],a["status"])
                    unchanged[arm]+=1
    assert seen==set(range(CONF,CONF+4096))
    idx=read(OUT/"model-index.json")
    for entry in [idx["combat"],idx["outside"],*idx["binaries"].values(),*idx["checkpoints"].values()]:
        assets.verify(entry)
    groups=zipped(assets.verify(read(OUT/"counterfactual-index.json")))
    assert len(groups)==natural["groups"] and all(START<=x["world"]<START+16384 for x in groups)
    ElementTree.parse(OUT/"training-curves.svg")
    for m in REPO.joinpath("docs").glob("m1-rep-11a-*.md"):
        for link in re.findall(r"\]\(([^)]+)\)",m.read_text(encoding="utf8")):
            assert (m.parent/link).is_file(),link
    save(OUT/"verification.json",dict(complete_common_worlds=len(seen),unchanged_policy_exact=unchanged,technical_confirm=unresolved,
        screen_transitions=screens["matched_outside_steps"],ancestor_menus=len(groups),artifacts_and_links_verified=True))
if __name__=="__main__":verify()
