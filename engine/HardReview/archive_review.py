"""Seal and independently check the rendered review and its frozen inputs."""
import argparse
import hashlib
import re
import time
from datetime import datetime

from review_paths import ARMS,FAST,HERE,LEARN,OUT,RAW,REPO,bind,pinned,read,save
from guard import win


def local_pin(path):
    data=path.read_bytes()
    if path.suffix in (".md",".json",".py"):
        data=data.replace(b"\r\n",b"\n")
    return dict(file=path.relative_to(REPO).as_posix(),sha256=hashlib.sha256(data).hexdigest())


def check_links(sealing=False):
    for path in OUT.rglob("*.md"):
        text=path.read_text(encoding="utf-8")
        for label,link in re.findall(r"\[([^\]\n]+)\]\(([^()\n]+)\)",text):
            target,sep,anchor=link.partition("#")
            if link.startswith(("http:","https:")):
                continue
            resolved=(path.parent/target).resolve() if target else path
            if sealing and resolved==OUT/"archive.json" and not sep:
                continue
            assert resolved.is_file(),(path,label,link)
            if sep:
                assert f'id="{anchor}"' in resolved.read_text(encoding="utf-8"),(path,label,link)


def check_cases(plan,*,sealing=False):
    from capture_review import choose_cases
    assert choose_cases()[0]==plan
    assets={}
    visits=scenes=options=barriers=actions=0
    for case in plan["cases"]:
        home=OUT/f"case-{case['case']}"
        data=read(home/"witness.json.gz")
        assert case==data["case"] and data["panel_sha256"]==plan["source"]
        pub=(home/"public.md").read_text(encoding="utf-8")
        assert not re.search("logit|J-B-2048|实际执行|结算 HP|候选 [0-9]",pub)
        rep=(home/"replay.md").read_text(encoding="utf-8")
        assert all(f"{arm} 逐回合实录" in rep for arm in ARMS)
        for arm in ARMS:
            side=data["full"][arm]
            v=side["verified"]
            log=side["run"]
            f=v["fight"]
            assert v["verified"] and v["independent_hash"]==v["native_hash"]==log["hash"]
            assert len(log["rows"])==len(v["actions"])==log["steps"]==len(f["actions"])
            assert len(log["future_history"])==len(f["cs"])
            assert sum(r["action"].startswith("DrinkPotion") for r in log["rows"])==f["potions"]
            original=read(pinned(v["raw"]["pin"]))["records"][v["raw"]["row"]]
            assert original["verified"] and original["scores"]==v["scores"]
            assert (original["seed"],original["offset"],original["hp"],original["win"],original["potions"])==(
                *case["key"],f["hp"],f["win"],f["potions"])
            assert original["C"]==f["cs"] and original["steps"]==f["actions"] and original["after"]==f["after"]
            assert all(m["stats"]["steps"]<=96 for m in log["search_log"])
            assets[v["raw"]["pin"]["path"]]=v["raw"]["pin"]
            visits+=1
            actions+=log["steps"]
        a,b=(data["full"][arm]["verified"]["actions"] for arm in ARMS)
        assert a[:case["first"]]==b[:case["first"]] and a[case["first"]]!=b[case["first"]]
        for scene in data["scenes"]:
            assert f'id="{scene["scene"].lower()}"' in pub and f'id="{scene["scene"].lower()}"' in rep
            assert scene["physical_recovery"]
            m=scene["search"]
            src=data["full"][scene["arm"]]
            assert src["verified"]["actions"][:scene["step"]]==scene["prefix"]
            row=src["run"]["rows"][scene["step"]]
            assert row["board"]==scene["board"] and row["full_menu"]==scene["menu"]
            assert len(m["options"])==m["count"]
            expected_packets=m["count"] if "scoring" in m else 0
            assert len(scene["futures"])==expected_packets
            for arm in ARMS:
                if "scoring" in m:
                    values=m["scoring"]["values"][arm]
                    eligibility=[i for i,o in enumerate(m["options"]) if not o["end"].get("terminal") or o["end"]["hp"]>0]
                    assert len(values)==m["count"]
                    assert max(eligibility or range(m["count"]),key=values.__getitem__)==m["scoring"]["choice"][arm]
            tapes={tuple(t["path"]):t for t in scene["traces"]}
            for o in m["options"]:
                t=tapes[tuple(o["actions"])]
                assert not t["blocked"] and [r["native"] for r in t["steps"]]==o["actions"]
            for p in m["prefixes"]:
                tape=p["prefix"]+[p["reveal_action"]]
                assert [t["native"] for t in tapes[tuple(tape)]["steps"]]==tape
            scenes+=1
            options+=m["count"]
            barriers+=len(m["prefixes"])
        for v in data["identity"].values():
            assets[v["path"]]=v
    check_links(sealing)
    return dict(cases=len(plan["cases"]),actual_replays=visits,actual_actions=actions,
                scenes=scenes,complete_candidates=options,barriers=barriers),assets


def job_receipts():
    external=[]
    jobs=[]
    for file in sorted((OUT/"jobs").glob("*.json")):
        r=read(file)
        assert r["active_after"]==0 and r["process_identity"] is not None
        assert win.process_identity(r["pid"])!=r["process_identity"]
        job={k:r[k] for k in ("module","args","exit","pid","active_after","start","stop","deadline","deadline_fired")}
        jobs.append(dict(job,receipt=file.name))
        external.append(bind(RAW/r["log"]))
    assert all(any(j["module"]==m and j["exit"]==0 for j in jobs) for m in ("capture_review","render_review"))
    return jobs,external


def verify():
    a=read(OUT/"archive.json")
    for s in a["workspace"]:
        assert local_pin(REPO/s["file"])==s,s
    for s in a["assets"]:
        pinned(s)
    jobs,_=job_receipts()
    assert jobs==a["jobs"] and a["active_workers"]==0
    counts,_=check_cases(read(OUT/"selection.json"))
    assert counts==a["counts"]
    print("Verified",counts,"Windows Job receipts",len(jobs),"active workers",a["active_workers"])


def main():
    import os
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify",action="store_true")
    opt=parser.parse_args()
    if opt.verify:
        verify()
        return
    path=OUT/"archive.json"
    assert not path.exists()
    deadline=datetime.fromisoformat(os.environ["FAST1_DEADLINE"])
    assert deadline.tzinfo is not None and time.time()<deadline.timestamp()
    counts,assets=check_cases(read(OUT/"selection.json"),sealing=True)
    jobs,logs=job_receipts()
    local=[*sorted(HERE.glob("*.py")),*sorted(file for file in OUT.rglob("*") if file.is_file())]
    local.extend([LEARN/"archive.json",LEARN/"confirmation-seal.json",
      *(LEARN/f"confirm-hard-{arm}.json" for arm in ARMS),LEARN/"confirm-hard-panel.json.gz",FAST/"build-compact.json",
      REPO/"docs/m1-rep-12j-research-contract.md",REPO/"docs/m1-rep-12j-hard-learn-results.md",
      REPO/"experiments/m1-rep-12h-night/physical-decision-review.md"])
    outfile=dict(base="2a9b6cd",counts=counts,jobs=jobs,active_workers=0,
          workspace=[local_pin(f) for f in local],assets=[*assets.values(),*logs],
          reproduce=dict(commands=["python -X utf8 engine/HardReview/launch_review.py capture_review",
              "python -X utf8 engine/HardReview/launch_review.py render_review",
              "python -X utf8 engine/HardReview/archive_review.py",
              "python -X utf8 engine/HardReview/archive_review.py --verify"],
              windows_env="Set REVIEW_RUN to a new ID and FAST1_DEADLINE to an absolute ISO-8601 time with offset before capture."),
          sealed=datetime.now(deadline.tzinfo).isoformat(),deadline=deadline.isoformat())
    assert time.time()<deadline.timestamp()
    save(path,outfile)
    verify()


if __name__=="__main__":
    main()
