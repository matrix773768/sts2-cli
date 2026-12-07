"""Audit archived J-B trajectories and encode identical G and N inputs for both arms."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from gzip import decompress
from hashlib import sha256
from pathlib import PurePosixPath
from statistics import fmean
from time import perf_counter

from loop1_fit import CData, write_tensor
from night_portfolio_diagnosis import read_cases
from night_portfolio_paths import keys
from pilot_portfolio_run import SETTLED, native_proof_matches
from pipeline import p
from special_portfolio_paths import ELITE, ENCOUNTERS, JB, NAMES, NIGHT, OUT, RAW, checked, digest, read, save

TRAJECTORIES = 4


def get(ref):
    path, raw = checked(ref)
    return p.orjson.loads(decompress(raw) if path.suffix == ".gz" else raw)


def slot(ref):
    parts = PurePosixPath(ref["path"]).parts
    root, *tail = parts[parts.index("trials") + 1:]
    if len(tail) == 1:
        role, fold, teacher, first = tail[0].split(".", 1)[0].split("-")
        return root, {"a": "anchor", "b": "alternative", "e": "entrance"}[role], fold, NAMES[int(teacher)], int(first)
    role, fold, teacher, first = tail
    return root, role, fold, teacher, int(first.split(".", 1)[0])


def picks(identity, role, n, count):
    return sorted(range(n), key=lambda i: digest(["p4a-fixed-trajectory", identity, role, i]))[:count]


def shard(plan):
    ref, identity, role, fold, first, keyset, e, path, endpoint, choose = plan
    result = get(ref)
    s = result["summary"]
    assert (s["root"], s["route"], s["fold"], s["teacher"]) == (identity, role, fold, JB)
    group = fold != "entry"
    rows = result["rows"] if group else [r for r in result["rows"] if r["index"] in choose]
    selected = []
    labels = []
    missing = 0
    for row in rows:
        i = row["index"]
        assert i >= first and row["key"] == keyset[i]
        if not row["verified"] or row["status"] not in SETTLED:
            assert not group, (ref, i)
            missing += 1
            continue
        f = row["fight"]
        assert f["enc"] == e["encounter"] and f["room"] == e["room"]
        assert len(f["deck"]) == len(e["deck"]) and row["hp"] == f["hp"]
        assert f["win"] or f["hp"] == 0
        assert native_proof_matches(row["proof"], f), (ref, i)
        if group:
            prefix = [a[1] for a in f["actions"][:len(path)]]
            assert prefix == path
            if fold == "terminal":
                assert f["hp"] == endpoint["hp"] and len(f["actions"]) == len(path)
            else:
                assert [[step,c] for step,c in f["cs"] if step < len(path)] == [[len(path)-1,endpoint]]
            labels.append((i, f["hp"]))
        if i in choose:
            cs = [[step,c] for step,c in f["cs"] if step >= len(path)]
            assert all(not c.get("terminal") and "bag" in c for _,c in cs)
            selected.append(dict(role=role, key=row["key"], index=i, file=ref, hp=f["hp"], cs=cs))
    return labels, selected, missing


def summarize(values):
    ranked = sorted(values)
    if not ranked:
        return {}
    return dict(n=len(ranked), mean=fmean(ranked), minimum=ranked[0], maximum=ranked[-1],
                p50=ranked[len(ranked)//2], zeros=ranked.count(0))


def audit():
    t = perf_counter()
    finished=OUT/"data-audit.json"
    if finished.is_file():
        receipt=read(finished)
        checked(receipt["cache"])
        for ref in receipt["indexes"].values():
            checked(ref)
        return
    archive = read(NIGHT / "archive.json")
    source = read(NIGHT / "training-production.json")
    manifest = (NIGHT / "assets.json").read_bytes()
    assert archive["rehashed"] == archive["assets"] and not archive["archive_faults"]
    assert sha256(manifest).hexdigest() == archive["manifest"]
    assert sha256((NIGHT / "training-production.json").read_bytes()).hexdigest() == archive["verified_stages"]["training-production.json"]
    refs = {r["path"]: r["sha256"] for r in p.orjson.loads(manifest)["files"]}
    identity = read(NIGHT / "teachers.json")
    for ref in (identity["conditional"], identity["reference"], identity["actor"], identity["proof"],
                identity["physical"], identity["policies"][JB]["weight"]):
        assert refs[ref["path"]] == ref["sha256"]
        checked(ref)
    assert identity["policies"][JB]["budget"] == "O96" and identity["policies"][JB]["contract"]["actor"] == "U5313"
    roster = get(read(NIGHT / "training-roster-00.json")["roster"])
    entries = roster["entries"]
    assert len(entries) == len({e["seed"] for e in entries})
    forbidden = {r["seed"] for r in read(NIGHT / "scout-entries.json")["entries"]}
    iso = roster["source"]
    banks = {enc: CData() for enc in ENCOUNTERS}
    g = defaultdict(list)
    n = defaultdict(list)
    info = {enc: Counter() for enc in ENCOUNTERS}
    used = defaultdict(set)
    chosen_index = []
    unused_index = []
    cursor = 0
    with ThreadPoolExecutor(8) as pool:
        for wave in source["waves"]:
            art = wave["artifacts"]
            block = entries[cursor:cursor+wave["entrances"]]
            cursor += wave["entrances"]
            resolved = {r["id"]:r for ref in art.get("labels",[]) for r in get(ref)["roots"]}
            frozen = {r["entry_id"]:r for ref in art.get("frozen_candidates",[]) for r in get(ref)["roots"] if r["id"] in resolved}
            assert len(resolved) == len(frozen)
            slots = defaultdict(list)
            blockids = {e["id"] for e in block if e["encounter"] in banks}
            rootids = {r["id"] for e,r in frozen.items() if e in blockids}
            for fold in ("entry", "B", "terminal"):
                for ref in art.get(fold,[]):
                    assert refs[ref["path"]] == ref["sha256"]
                    root, role, actual_fold, teacher, i = slot(ref)
                    assert fold == actual_fold
                    if teacher == JB and (root in blockids or root in rootids):
                        slots[root,role,fold].append((i,ref))
            jobs = []
            states = []
            for e in block:
                enc, eid, seed = e["encounter"], e["id"], e["seed"]
                if enc not in banks:
                    continue
                assert e["room"] == ("Elite" if enc in ELITE else "Boss")
                assert eid in blockids and seed not in forbidden and seed not in used[enc]
                assert iso["first"] <= seed < iso["first"]+iso["worlds"]
                assert all(not start <= seed < start+size for start,size in iso["exclude"])
                used[enc].add(seed)
                root = frozen.get(eid)
                recipe = []
                if root:
                    raw = resolved[root["id"]]
                    assert raw["seed"] == root["seed"] == seed and raw["encounter"] == root["encounter"] == enc
                    assert raw["deck"] == root["deck"] == e["deck"] and raw["holdout_keys"] == root["holdout_keys"]
                    for r,label in zip(root["routes"],raw["labels"],strict=True):
                        assert r["endpoint"] == label["endpoint"] and r["path"] == label["chosen_route"]
                        terminal = bool(r["endpoint"].get("terminal"))
                        choice = [] if terminal else picks(root["id"],r["id"],32,1)
                        spec = (root["id"],r["id"],"terminal" if terminal else "B",raw["holdout_keys"],r["path"],r["endpoint"],choice)
                        recipe.append(spec)
                number = TRAJECTORIES-sum(len(s[-1]) for s in recipe)
                recipe.append((eid,"entrance","entry",keys(eid,"3b-entry-selection",64),[],None,picks(eid,"entrance",64,number)))
                planned = []
                for identity_key,role,fold,keyset,path,end,choose in recipe:
                    files = sorted(slots[identity_key,role,fold])
                    if fold == "entry":
                        info[enc]["entry_J_shards"] += len(files)
                        info[enc]["entry_J_available_slots"] += 16*len(files)
                    unused_index.append(dict(entry=eid, seed=seed, encounter=enc, root=identity_key, role=role,
                                              fold=fold, indexed=[f for _,f in files], selected_indexes=choose))
                    first_job = len(jobs)
                    for first,ref in files:
                        selected = [i for i in choose if first <= i < first+16]
                        if fold != "entry" or selected:
                            jobs.append((ref,identity_key,role,fold,first,keyset,e,path,end,selected))
                    planned.append((role,fold,range(first_job,len(jobs)),len(choose)))
                states.append((e,root,planned))
            done = list(pool.map(shard,jobs))
            for e,root,planned in states:
                enc, seed, eid, deck = (e[k] for k in ("encounter","seed","id","deck"))
                stat = info[enc]
                tracks = []
                labels = []
                gc = []
                for role,fold,index,want in planned:
                    out = [done[i] for i in index]
                    shots = [r for _,z,_ in out for r in z]
                    tracks.extend(shots)
                    stat["selected_N_unavailable"] += want-len(shots)
                    if fold != "entry":
                        values = sorted(r for z,_,_ in out for r in z)
                        assert [x[0] for x in values] == list(range(1 if fold == "terminal" else 32))
                        hp = [v for _,v in values]
                        stat["verified_G_trials"] += len(hp)
                        if fold == "terminal":
                            hp *= 32
                        i = len(labels)
                        prev = resolved[root["id"]]["labels"][i]
                        assert hp == prev["values"][0]
                        labels.append(hp)
                        gc.append(banks[enc].add(prev["endpoint"],deck))
                if labels:
                    assert len(labels) == len(gc) == 2 and any(c>=0 for c in gc)
                    g[enc].append(dict(id=root["id"], seed=seed, entry=eid, ids=gc, labels=labels))
                    stat["G_nonterminal_candidates"] += sum(c>=0 for c in gc)
                accepted = []
                for track in tracks:
                    stat["selected_N_tracks"] += 1
                    stat["N_"+track["role"]] += 1
                    sampled = {}
                    for step,board in track.pop("cs"):
                        stat["N_raw_C"] += 1
                        s = banks[enc].add(board,deck)
                        if s in gc:
                            stat["N_duplicate_of_G"] += 1
                        elif s in sampled:
                            stat["N_repeat_in_trajectory"] += 1
                        else:
                            sampled[s] = step
                    if sampled:
                        accepted.append(dict(ids=list(sampled), hp=track["hp"], key=track["key"]))
                    chosen_index.append(dict(track, entry=eid, seed=seed, encounter=enc,
                                             state_ids=list(sampled), steps=list(sampled.values())))
                if accepted:
                    n[enc].append(dict(entry=eid, seed=seed, tracks=accepted))
                    stat["N_distinct_C_per_entry"] += len({c for track in accepted for c in track["ids"]})
                    stat["N_C_MC_occurrences"] += sum(len(track["ids"]) for track in accepted)
                    stat["N_tracks_with_C"] += len(accepted)
            if wave["number"] % 10 == 0:
                print("4A audit wave",wave["number"],"Hard groups",sum(map(len,g.values())),flush=True)
    train = {}
    for enc in ENCOUNTERS:
        assert g[enc] and n[enc], enc
        train[enc] = dict(groups=g[enc], natural=n[enc], tensors=banks[enc].tensors())
        info[enc].update(worlds=len(used[enc]), entrances=len(used[enc]), groups=len(g[enc]), natural_entries=len(n[enc]),
                         unique_encoded_C=len(banks[enc].rows))
    diag = read(NIGHT / "diagnosis.json")
    planned = read(NIGHT / "diagnosis-plan.json")["roots"]
    roots, cases, _, failures, excluded = read_cases(diag["files"],planned)
    assert len(roots) == 48 and not failures and not excluded
    train_seeds = {seed for ss in used.values() for seed in ss}
    assert len(train_seeds) == sum(map(len,used.values())) and not train_seeds.intersection(r["seed"] for r in roots)
    dev = []
    for r,c in zip(roots,cases,strict=True):
        target = [[x[0] for x in candidate[NAMES.index(JB)]] for candidate in c[1]]
        dev.append(dict(id=r["id"], seed=r["seed"], encounter=r["encounter"], deck=r["deck"],
                        routes=r["routes"], labels=target))
    balanced = {enc:[] for enc in ENCOUNTERS}
    for e in sorted(entries[cursor:],key=lambda r:digest(["p4a-reserved-holdout",r["id"]])):
        if e["encounter"] in balanced:
            assert e["seed"] not in train_seeds and e["seed"] not in forbidden
            balanced[e["encounter"]].append(e)
    quota = min(12,*(len(es) for es in balanced.values()))
    extra = [dict(id=e["id"], job=e["job"]) for enc in ENCOUNTERS for e in balanced[enc][:quota]]
    out = dict(training=train, development=dev, teacher=identity, train_sources=sorted(train_seeds), extra=extra)
    cache = write_tensor(RAW / "features.pt",out)
    paths = dict(selected=RAW / "selected-trajectories.json.gz", unused=RAW / "rollout-index.json.gz")
    save(paths["selected"],chosen_index)
    save(paths["unused"],unused_index)
    from special_portfolio_paths import pin
    coverage = {enc:dict(info[enc], G_HP=summarize([fmean(x) for r in g[enc] for x in r["labels"]]),
                        N_HP=summarize([r["hp"] for r in chosen_index if r["encounter"]==enc and r["state_ids"]]))
                for enc in ENCOUNTERS}
    receipt = dict(teacher=identity["policies"][JB], actor=identity["actor"], proof=identity["proof"],
                   conditional=identity["conditional"], coverage=coverage, parent_manifest=archive["manifest"],
                   cache=cache, indexes={k:pin(path) for k,path in paths.items()}, extra_quota=quota, extra=extra,
                   elapsed=perf_counter()-t)
    save(finished,receipt)
    print("4A audited",sum(r["groups"] for r in coverage.values()),"G roots",len(chosen_index),"N tracks",flush=True)


if __name__ == "__main__":
    audit()
