"""Read-only checks for the closed experiment. Standard library only unless --assets is requested."""
import gzip
import json
import math
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent


def load(name):
    p=HERE/name
    data=p.read_bytes()
    return json.loads(gzip.decompress(data) if name.endswith(".gz") else data)


def verify():
    if not __debug__:
        raise RuntimeError("Verification requires assertions")
    for path in HERE.glob("*.py"):
        compile(path.read_bytes(),str(path),"exec")
    data=load("results.json")
    paired=load("paired.json")
    records=load("records.json")
    models=load("training-models.json.gz")
    switches=load("switches.json.gz")
    menus=load("menus.json")
    panels=data["panels"]
    assert len(panels)==31 and data["primary"] is None
    assert data["closure"]=="user_ended_after_power_stop"
    index=load("external-index.json.gz")
    assert sha256((HERE/"external-index.json.gz").read_bytes()).hexdigest()==data["index"]["sha256"]
    assert len(index)==data["index"]["files"]==len({x["path"] for x in index})
    assert sum(r["bytes"] for r in index)==data["index"]["size"]
    assert all(r["path"].startswith(data["job"]+"/") and ".." not in Path(r["path"]).parts for r in index)
    files={r["path"]:r for r in index}
    counts=Counter()
    for name,p in panels.items():
        result=p["result"]
        assert p["attempts"]==result["families"]==p["last"]-p["first"]+1
        assert p["wins"]==result["status"].get("Boss2Clear",0)
        assert p["n"]==p["wins"]+result["status"]["Death"]==result["effective"]
        assert p["means"]["win"]==p["wins"]/p["n"]
        assert result["plan"]==files[result["plan"]["path"]]
        counts.update(result["status"])
    assert counts==data["status"] and sum(counts.values())==data["counts"]["families"]
    assert counts["Boss2Clear"]+counts["Death"]==data["counts"]["effective"]
    part=data["partial"]
    assert part["excluded_from_rates"] and part["name"] not in panels
    a,b=set(part["retained"]),set(part["missing"])
    assert len(a)==part["totals"]["receipts"]==659 and len(b)==1389 and not a&b
    assert a|b==set(range(3185000000,3185002048))
    assert all(data["job"]+f"/panels/repeat-road/{s}.receipt.json" in files for s in a)
    assert not any(data["job"]+f"/panels/repeat-road/{s}.receipt.json" in files for s in b)
    for r in paired.values():
        x,y=panels[r["left"]],panels[r["right"]]
        assert (x["first"],x["last"])==(y["first"],y["last"])
        diff=r["win"]["gained"]-r["win"]["lost"]
        assert diff/r["pairs"]==r["win"]["delta"]
        if r["pairs"]==x["n"]==y["n"]:
            assert diff==y["wins"]-x["wins"]
    for label,rec in switches.items():
        r=rec["comparison"]
        assert len(rec["rows"])+rec["counts"]["identical"]==r["pairs"]
        assert sum(row[-1]-row[-2] for row in rec["rows"])==r["win"]["gained"]-r["win"]["lost"]
    assert menus["details"]["check-a10"]["switch_from_skip"]==1127
    for arm in "MWX":
        t=records["training"]["totals"][arm]
        assert t["attempts"]==2304 and t["updates"]==576
        for g in (1,2,3):
            c=records["training"]["cohorts"][arm+str(g)]
            if g>1:
                assert c["parent"]==records["training"]["cohorts"][arm+str(g-1)]["checkpoint"]
            if arm!="M":
                assert files[c["checkpoint"]["path"]]==c["checkpoint"]
        assert models["models"][arm+"3"]["checkpoint"]==c["checkpoint"]
    cells=records["matrix"]["cells"]
    assert len(cells)==10 and all(r["n"]==1024 for r in cells.values())
    html=(HERE/"prior.html").read_text(encoding="utf8")
    fixture=json.loads(html.split('type="application/json">')[1].split("</script>")[0])
    assert fixture["wins"]==[[cells[model+"-"+level]["wins"] for level in ("zero","a10","a30")]
                              for model in ("M3","W3","X3")]
    example=records["example"]
    assert fixture["delta"]==example["residuals"]
    for row in example["observed"]:
        alpha=row["alpha"]
        mass=[math.exp(d)*((1-alpha)/4+alpha*(j==example["base"])) for j,d in enumerate(fixture["delta"])]
        assert mass.index(max(mass))==row["choice"]
        assert max(abs(v/sum(mass)-w) for v,w in zip(mass,row["probabilities"]))<1.e-6
    assert records["unit"]==dict(public=114,illegal=114,invalid_prefix=1)
    for path in (HERE/"README.md",HERE.parents[1]/"docs/outer-rl-3-resume-results.md"):
        import re
        for link in re.findall(r"\]\(([^)]+)\)",path.read_text(encoding="utf8")):
            assert (path.parent/link.split("#")[0]).is_file(),link
    print("Closed archive OK:",len(panels),"panels,",len(index),"files,",len(a),"excluded partial games")
    return index


if __name__=="__main__":
    refs=verify()
    if "--assets" in sys.argv:
        from resume_job import verify_backend,open_pin
        from concurrent.futures import ThreadPoolExecutor
        verify_backend()
        with ThreadPoolExecutor(3) as pool:
            for _ in pool.map(open_pin,refs):
                pass
        print("External hashes OK")
