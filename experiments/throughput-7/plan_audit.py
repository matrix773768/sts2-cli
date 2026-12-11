"""Audit selected paths and observed replans from THROUGHPUT-6 FULL certificates."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import os
import shutil
from time import perf_counter, process_time

import orjson

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSET = REPO.parent/"sts2-assets"
PREVIOUS = ASSET/"experiment-logs/throughput-6"
ROOT = PREVIOUS.with_name("throughput-7")
BASE = "126750463aaa75331b6980ef31d57b915425658e"
PANELS = {"encode-x": 144, "holdout-x": 144, "capacity-x": 5760}


def load(path):
    body = path.read_bytes()
    return orjson.loads(gzip.decompress(body) if path.suffix == ".gz" else body)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def pin(path):
    return dict(path=path.relative_to(ASSET).as_posix(), sha256=sha(path), bytes=path.stat().st_size)


def check(ref):
    path = ASSET/ref["path"]
    assert pin(path) == ref, path
    return path


def save(path, value):
    assert not path.exists(), path
    body = orjson.dumps(value, option=orjson.OPT_APPEND_NEWLINE|orjson.OPT_NON_STR_KEYS)
    staged = path.with_name(path.name+".writing")
    with staged.open("xb") as stream:
        stream.write(gzip.compress(body, compresslevel=4, mtime=0) if path.suffix == ".gz" else body)
    os.rename(staged, path)


def execution(query):
    if "ending_recovery" in query:
        return "ending_recovery", query["ending_recovery"]["executed"]
    if "chance_override" in query:
        return "b_selected", query["chance_override"]
    if "chosen" in query:
        return "endpoint_selected", query["chosen"]
    return None


def plan_rows(proof):
    tape = proof["actions"]
    fight = proof["fight"]
    origin = fight["entry_step"]
    assert [(i, action) for i, action, _ in fight["actions"]] == list(enumerate(tape, origin))
    queries = proof["queries"]
    steps = [q["step"] for q in queries]
    assert steps == sorted(set(steps)) and all(origin <= s < origin+len(tape) for s in steps)
    maps = {channel:{q["step"]:q for q in proof["conditional_"+channel]} for channel in ("B","C")}
    assert all(len(maps[ch]) == len(proof["conditional_"+ch]) and set(maps[ch]) <= set(steps) for ch in maps)
    bounds = defaultdict(list)
    for step, board in proof["actual_proof"]["cs"]:
        bounds[step].append(board)
    out = []
    for i, query in enumerate(queries):
        step = query["step"]
        actual = tape[step-origin]
        later = queries[i+1] if i+1<len(queries) else None
        next_step = later["step"] if later else None
        obs_end = next_step if later else origin+len(tape)
        stats = query["stats"]
        assert query["count"] == len(query["options"])
        sel = execution(query)
        b, c = maps["B"].get(step), maps["C"].get(step)
        assert bool(b and b["applied"]) == ("chance_override" in query)
        assert bool(c and c["applied"]) == ("first_override" in query)
        row = dict(step=step, turn=query["turn"], next_step=next_step, action=actual,
                   roots_between_actions=obs_end-step, transitions=stats["steps"],
                   search_wall_ns=query["generation_ns"], stop=stats["reference_stop"],
                   known_planning_draws=stats["known_draws"], pending=query.get("pending_root",False),
                   legal=query["legal"], options=query["count"])
        if b:
            row["b_samples"] = len(b["samples"])
        if c:
            row["c_samples"] = len(c["samples"])
            assert c["chosen"] == actual
        if sel is not None:
            kind, index = sel
            option = query["options"][index]
            path = option["actions"]
            assert path and path[0] == actual
            tape_path = tape[step-origin:step-origin+len(path)]
            endpoint = option["end"]
            overlap = next_step is not None and next_step < step+len(path)
            exact = tape_path == path
            if endpoint.get("terminal") is True:
                actual_endpoint = tape_path and step+len(path) == origin+len(tape) and endpoint["hp"] == proof["hp"]
                endpoint_type = "terminal"
            else:
                actual_endpoint = endpoint in bounds.get(step+len(path)-1,())
                endpoint_type = "pre_draw"
            row.update(kind=kind, selected_path_length=len(path), selected_path_exact=exact,
                       selected_endpoint=endpoint_type, endpoint_exact=bool(actual_endpoint),
                       intervening_root=overlap)
            if overlap:
                row["old_next_index_match"] = path[next_step-step] == tape[next_step-origin]
                row["intervening_search_wall_ns"] = later["generation_ns"]
        else:
            assert actual == query.get("first_override",query["actor"])
            if c:
                row["kind"] = "c_first_override" if c["applied"] else "c_first_kept"
            elif b:
                row["kind"] = "b_kept_actor"
            elif "score_only" in query:
                row["kind"] = "quote_only"
            elif query["has_reference"] and len(query["options"]) == 1 and query["options"][0]["reference"]:
                row["kind"] = "single_reference_unselected"
            else:
                row["kind"] = "actor_fallback"
            if row["kind"] == "single_reference_unselected":
                path = query["options"][0]["actions"]
                assert path[0] == actual
                row["unselected_reference_length"] = len(path)
                if len(path) >= 2 and next_step == step+1 and later["turn"] == query["turn"] and step not in bounds:
                    row["unselected_same_turn_index_match"] = path[1] == tape[next_step-origin]
                    row["unselected_next_search_wall_ns"] = later["generation_ns"]
        out.append(row)
    return out


def summarize(records):
    total = Counter()
    length = Counter()
    roots_by_turn = Counter()
    group = defaultdict(Counter)
    for battle in records:
        rows = battle["roots"]
        total.update(battles=1, actual_actions=battle["actions"], actual_pre_draw_markers=battle["pre_draw_markers"],
                     independently_verified_shorts=battle["short"])
        if battle["collector_cpu_ns"] is not None:
            total["collect_cpu_ns"] += battle["collector_cpu_ns"]
        for count in Counter(root["turn"] for root in rows).values():
            roots_by_turn[count]+=1
        for row in rows:
            c = group[row["kind"]]
            same = ("roots","transitions","search_wall_ns","b_samples","c_samples","known_planning_draws")
            for key in same:
                value = 1 if key=="roots" else row.get(key,0)
                total[key] += value
                c[key] += value
            total[f"reference_stop/{row['stop']}"] += 1
            if "selected_path_length" in row:
                n = row["selected_path_length"]
                length[n] += 1
                total.update(selected=1, selected_actions=n, selected_followups=n-1, selected_multi=int(n>1),
                             verified_full_paths=int(row["selected_path_exact"] and row["endpoint_exact"]),
                             selected_endpoint_pre_draw=int(row["selected_endpoint"]=="pre_draw"),
                             intervening_roots=int(row["intervening_root"]))
                if row["intervening_root"]:
                    total["intervening_search_wall_ns"] += row["intervening_search_wall_ns"]
                    total["old_next_index_match"] += row["old_next_index_match"]
            if "unselected_same_turn_index_match" in row:
                c.update(observational_continuations=1, observational_index_matches=int(row["unselected_same_turn_index_match"]),
                         observational_next_search_wall_ns=row["unselected_next_search_wall_ns"])
    return dict(total=dict(total), selected_path_length=dict(sorted(length.items())),
                roots_per_observed_turn=dict(sorted(roots_by_turn.items())), by_kind={k:dict(v) for k,v in group.items()})


def panel(name, archive_files):
    folder = PREVIOUS/name
    manifest = PREVIOUS/"full-audit-output"/(name+".json.gz")
    labels = load(check(archive_files[manifest.relative_to(ASSET).as_posix()]))
    verified = {row["id"]:row for row in labels["labels"]}
    result = load(check(archive_files[(folder/"result.json").relative_to(ASSET).as_posix()]))
    assert result["panel"] == labels["panel"]
    receipts = []
    records = []
    for ledger in sorted(folder.glob("lane-*.jsonl")):
        ref = archive_files[ledger.relative_to(ASSET).as_posix()]
        receipts.append(ref)
        with check(ref).open("rb") as stream:
            for line in stream:
                row = orjson.loads(line)
                label = verified.pop(row["id"])
                assert row["file"] == label["file"] == archive_files[row["file"]["path"]]
                assert row["digest"] == label["digest"] and row["phase"] == 0
                body = load(check(label["file"]))
                proof = body["proof"]
                assert proof["arm"]=="B2-NBC" and proof["verified"] and not proof["invalid"] and body["digest"] == label["digest"]
                roots = plan_rows(proof)
                assert len(roots)==row["o96_roots"] and sum(q["search_wall_ns"] for q in roots)==row["o96_ns"]
                records.append(dict(id=row["id"], seed=label["seed"], act=row["act"], tier=row["tier"],
                                    actions=len(proof["actions"]), pre_draw_markers=len(proof["actual_proof"]["cs"]),
                                    collector_cpu_ns=row["collector_cpu_cycles"][0], short=proof["short_verified"],
                                    evidence=label["file"], roots=roots))
    assert not verified and len(records) == PANELS[name] == result["completed"]
    records.sort(key=lambda row:row["id"])
    bands = {f"{act}/{tier}":summarize([row for row in records if row["act"]==act and row["tier"]==tier])
             for act in (1,2) for tier in ("N","E","Boss")}
    return dict(panel=result["panel"], legacy_index=pin(manifest), lane_receipts=receipts, bands=bands,
                summary=summarize(records)), records


def run(out):
    assert shutil.disk_usage(ASSET).free >= 153_000_000_000
    start, cpu = perf_counter(), process_time()
    lock = HERE.with_name("throughput-6")/"archive.json"
    index = lock.with_name("external-index.json.gz")
    assert sha(index)==load(lock)["index"]
    refs = {item["path"]:item for item in load(index)}
    out.mkdir(exist_ok=False, parents=True)
    results = {}
    for name in PANELS:
        data, rows = panel(name, refs)
        shard = out/(name+".json.gz")
        save(shard, rows)
        data["audit_rows"] = pin(shard)
        results[name] = data
        print(name, data["summary"]["total"], flush=True)
    save(out/"result.json", dict(base=BASE, upstream_archive_sha256=sha(lock), upstream_index_sha256=sha(index),
                                panels=results, elapsed_s=perf_counter()-start, cpu_s=process_time()-cpu))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--job", default="plan-audit")
    args = cli.parse_args()
    assert args.job.isascii() and args.job.replace("-","").isalnum()
    run(ROOT/args.job)
