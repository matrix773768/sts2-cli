"""Seal the plan audit, original source locks and the FULL diagnostic rerun."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
import re
from runpy import run_path
import shutil
import sys

import orjson

from plan_audit import ASSET, BASE, HERE, PANELS, PREVIOUS, REPO, ROOT, check, load, pin, save, sha

sys.path.insert(0,str(HERE.with_name("throughput-6")))
from tp6_config import POLICY

ARCHIVE, INDEX = HERE/"archive.json", HERE/"external-index.json.gz"
START = datetime.fromisoformat("2026-12-11T16:35:51+08:00")
TARGET = re.compile(r"PlayCard \{ hand_idx: (\d+), target: Some\((\d+)\) }$")


def ordinary(path):
    assert path.is_relative_to(ROOT) and not path.lstat().st_file_attributes & 0x400, path


def inputs():
    policy = load(POLICY)
    x = load(PREVIOUS/"frozen-plan.json")
    old = load(PREVIOUS/"study.json")
    assert old["policy"]==sha(POLICY)
    refs = [policy[key] for key in ("engine","jb","b40")]+list(policy["outside"].values())
    refs += list(old["upstream"].values())+[x["candidate"]]
    artifact = load(check(x["candidate"]))
    refs += [artifact["binary"]]
    files = ["src/bin/collect.rs","src/entity_input/frame.rs","src/environment.rs"]
    refs += [ref for ref in artifact["source"] if any(ref["path"].endswith(f"/{file}") for file in files)]
    assert len(artifact["source"]) > len(files)
    official_source=Path(policy["engine"]["path"]).parents[2]/"source"/"src/bin/collect.rs"
    refs.append(pin(ASSET/official_source))
    outcomes = load(ROOT/"plan-audit-verified/result.json")
    for panel in outcomes["panels"].values():
        refs.extend([panel["panel"],panel["legacy_index"],*panel["lane_receipts"]])
    history = load(ROOT/"natural-history/result.json")
    refs.extend([history["historical"],*(item["source"] for item in history["runs"])])
    canon = {}
    for ref in refs:
        row = pin(ASSET/ref["path"])
        assert ref["sha256"]==row["sha256"] and ref.get("bytes",ref.get("size",row["bytes"]))==row["bytes"]
        assert canon.setdefault(row["path"],row)==row
    return [canon[k] for k in sorted(canon)]


def validate():
    manifest = load(ROOT/"plan-audit-verified/result.json")
    totals = Counter()
    for name,panel in manifest["panels"].items():
        rows = load(check(panel["audit_rows"]))
        stat = panel["summary"]["total"]
        assert len(rows)==len({r["id"] for r in rows})==PANELS[name]==stat["battles"]
        assert stat["selected"]==stat["verified_full_paths"] and not stat["intervening_roots"]
        totals.update(stat)
    natural = load(ROOT/"natural-history/result.json")
    assert len(natural["runs"])==6
    assert natural["summary"]["total"]["selected"]==natural["summary"]["total"]["verified_full_paths"]
    assert natural["summary"]["total"]["intervening_roots"]==0
    check(natural["details"])
    jobs = {}
    for receipt in sorted(ROOT.glob("*/jobs/*.json")):
        row = load(receipt)
        assert not row["forced"] and not row["active_after"]
        jobs[receipt.parents[1].name] = dict(receipt=pin(receipt),exit=row["exit"],cpu_s=row["cpu"],
            wall_s=row["stop"]-row["start"],min_free=min(s["free_bytes"] for s in row["samples"]),
            peak_mib=row["peak_mb"],active_after=row["active_after"])
    assert jobs["trace-panel"]["exit"]==0 and jobs["trace-smoke"]["exit"]==1
    trace = load(ROOT/"trace-panel/result.json")
    assert trace["cases"]==trace["publisher"]["committed"]==144
    ledger = check(trace["ledger"])
    old = {row["id"]:row for row in load(PREVIOUS/"full-audit-output/encode-x.json.gz")["labels"]}
    witnesses = {}
    coverage = Counter()
    with ledger.open("rb") as stream:
        for line in stream:
            row = orjson.loads(line)
            archived = old.pop(row["id"])
            evidence = load(check(row["file"]))
            assert archived["digest"]==row["digest"]==evidence["digest"]
            assert archived["full_proof"]==row["full_proof"] and evidence["reference"]==archived["file"]
            tags = {}
            for action in evidence["trace"]:
                step = action["step"]
                if action["duplicate_named_cards"]:
                    tags.setdefault("same_named_cards",step)
                facts = action["hand_facts"]
                for name,level,cost,base,enchant in facts:
                    if level:
                        tags.setdefault("upgraded_card",[step,name])
                    if enchant:
                        tags.setdefault("enchanted_card",[step,name])
                    if cost!=base and base>=0:
                        tags.setdefault("public_cost_differs",[step,name,cost,base])
                target = [m.groups() for binding in action["indexed_targets"] if (m:=TARGET.fullmatch(binding))]
                if any(hand==other and index!=second for (hand,index),(other,second) in combinations(target,2)):
                    tags.setdefault("multiple_legal_targets",step)
                if action["first_stop"] in ("unknown_draw","mechanism_rng","C","terminal"):
                    tags.setdefault(action["first_stop"],[step,action["binding"]])
            for left,right in zip(evidence["trace"],evidence["trace"][1:]):
                if left["energy"]!=right["energy"] and left["turn"]==right["turn"]:
                    tags.setdefault("same_turn_energy_change",right["step"])
                if left["exhausted"]<right["exhausted"]:
                    tags.setdefault("exhaust_growth",right["step"])
                if not left["pending"] and right["pending"]:
                    tags.setdefault("choice_opened",right["step"])
            if evidence["counts"].get("selected_interior_choice_opening"):
                tags["selected_interior_choice_opening"] = evidence["counts"]["selected_interior_choice_opening"]
            if any(q["applied"] for q in evidence["proof"]["conditional_B"]):
                tags["B_applied"] = next(q["step"] for q in evidence["proof"]["conditional_B"] if q["applied"])
            if any(q["applied"] for q in evidence["proof"]["conditional_C"]):
                tags["C_applied"] = next(q["step"] for q in evidence["proof"]["conditional_C"] if q["applied"])
            for key,value in tags.items():
                coverage[key]+=1
                witnesses.setdefault(key,dict(id=row["id"],file=row["file"],coordinate=value))
    assert not old
    return dict(jobs=jobs, audited=dict(totals), natural=natural["summary"]["total"], diagnostic=trace["cases"],
                witnesses=dict(coverage=coverage,representatives=witnesses))


def reclaim():
    assert ROOT.resolve(strict=True)==ASSET.resolve(strict=True)/"experiment-logs/throughput-7"
    policy = load(POLICY)["outside"]
    expected = {"capacity.bin":policy["combat"]["sha256"], "capacity.json":policy["combat_metadata"]["sha256"]}
    copies = []
    for directory in ROOT.glob("trace-*/tmp/native-pool"):
        ordinary(directory)
        assert directory.resolve(strict=True)==directory
        for name, digest in expected.items():
            path = directory/name
            if path.is_file():
                ordinary(path)
                assert path.resolve(strict=True)==path and sha(path)==digest
                copies.append(pin(path))
                path.unlink()
    empty = []
    for temp in ROOT.glob("trace-*/tmp"):
        for directory in sorted([temp,*temp.rglob("*")],key=lambda p:len(p.parts),reverse=True):
            ordinary(directory)
            if directory.is_dir() and not any(directory.iterdir()):
                assert directory.resolve(strict=True)==directory
                empty.append(directory.relative_to(ROOT).as_posix())
                directory.rmdir()
    return dict(model_copies=copies,empty_directories=empty)


def source_hashes():
    return {file.name:sha_normalized(file) for file in sorted(HERE.glob("*.py"))}


def sha_normalized(path):
    from hashlib import sha256
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def seal():
    assert not INDEX.exists() and not ARCHIVE.exists()
    results = validate()
    refs = inputs()
    cleanup = ROOT/"cleanup.json"
    if not cleanup.exists():
        save(cleanup,reclaim())
    helpers = run_path(str(HERE.with_name("throughput-1.2")/"seal.py"))
    allocated_size = helpers["allocated_size"]
    files = []
    disk = 0
    for path in sorted(ROOT.rglob("*")):
        ordinary(path)
        if path.is_file():
            assert path.resolve(strict=True)==path and not path.name.endswith(".writing")
            files.append(pin(path))
            disk += allocated_size(path)
    assert disk<3_000_000_000
    save(INDEX,files)
    finished = datetime.now(timezone(timedelta(hours=8)))
    save(ARCHIVE,dict(base=BASE,policy=sha(POLICY),sources=source_hashes(),inputs=refs,
         start=START.isoformat(),finished=finished.isoformat(),elapsed_s=(finished-START).total_seconds(),
         disk_free=shutil.disk_usage(ASSET).free,allocated=disk,file_count=len(files),index=sha(INDEX),cleanup=pin(cleanup),
         **results))


def verify():
    archive = load(ARCHIVE)
    assert archive["base"]==BASE and archive["policy"]==sha(POLICY) and archive["sources"]==source_hashes()
    assert archive["index"]==sha(INDEX) and archive["inputs"]==inputs()
    files = load(INDEX)
    assert len(files)==archive["file_count"]
    for ref in files:
        check(ref)
    for key,value in validate().items():
        assert archive[key]==value
    print(archive["diagnostic"], "new FULL observations;",archive["audited"]["battles"],
          "existing battle certificates;",archive["natural"]["battles"],"historical natural battles;",len(files),"pinned files",flush=True)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","verify"))
    if cli.parse_args().action=="seal":
        seal()
    verify()
