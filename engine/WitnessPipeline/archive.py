"""Lossless versioned shards for observed REP-9B witnesses."""
import copy
import gzip
import json
import sqlite3
from functools import lru_cache
from build import HERE
from common import read
from landmarks import names
from produce import make_episode
import library
import effects
from rewards import TARGETS

FORMAT = "rep9b-witness-shards/1"


def dump(path, value):
    data = json.dumps(value, separators=(",", ":"), allow_nan=False).encode()
    path.write_bytes(gzip.compress(data, compresslevel=2, mtime=0))


def record(root, model, label, job, row, native):
    menus = row.pop("menus")
    bindings = [(s["menu"], s["full_menu"]) for s in row["detail"]]
    events = [s.pop("events") for s in row["detail"]]
    for step, (menu, full) in zip(row["detail"],bindings,strict=True):
        step.update(menu=menus[menu],full_menu=menus[full])
    ep = make_episode(model,label,root,job,row,native,packed=True)
    turns = {t: ai for t, hp, block, p, ai in row["turns"]}
    seen = set()
    marks = []
    for pos, (step, (menu, full)) in enumerate(zip(ep["steps"],bindings,strict=True)):
        board = step["board"]
        enemies = [(effects.kind(e),e["hp"],e["max_hp"]) for e in board["enemies"]]
        current = names(ep["enc"],turns.get(board["turn"],[]),enemies)
        marks.extend([pos,name] for name in sorted(current-seen))
        seen.update(current)
        step.update(menu=menu,full_menu=full)
    return dict(episode=ep,events=dict(episode=ep["id"],native=native,steps=events),
                menus=menus,root=root,job={k:v for k,v in job.items() if k!="prefix"},landmarks=dict(first_observed=marks,turns=row["turns"],
                trace=row["trace"],terminal=ep["settled"]))


def unpack(item):
    menus = item["menus"]
    ep = dict(item["episode"])
    ep["steps"] = [dict(s,menu=menus[s["menu"]],full_menu=menus[s["full_menu"]])
                   for s in ep["steps"]]
    return dict(item,episode=ep)


class Archive:
    def __init__(self, directory):
        self.directory = directory
        self.index = read(directory/"manifest.json.gz")
        if self.index["format"] != FORMAT:
            raise ValueError("unknown witness format")

    @lru_cache(maxsize=2)
    def shard(self, name):
        return read(self.directory/name)

    def _get(self, eid):
        name, pos = self.index["episodes"][eid]
        return unpack(self.shard(name)[pos])

    def get(self, eid):
        return copy.deepcopy(self._get(eid))

    def route(self, db, rid, eid=None):
        return library.get_route(db,rid,eid,archive=self)


def projection(board,ids,enc,first,cards):
    if enc.removesuffix("_BOSS") in TARGETS:
        return effects.project(board,ids,enc,first,cards)
    # Explicit P0 comparison coordinate. Ordinary-enemy label acceptance is separate.
    return effects.project(board,ids,enc,first,cards,progress_fn=lambda *_: 0.0)


def index(directory, arm, design=None, ordinary_labels=False):
    archive = Archive(directory)
    db = sqlite3.connect(directory/"index.sqlite")
    try:
        db.executescript(library.DDL)
        attempts = []
        for eid in archive.index["episodes"]:
            item = archive._get(eid)
            ep = item["episode"]
            if ordinary_labels and item["root"]["room"]!="Boss":ep["ordinary_labels"]=True
            if ep["source"].startswith("retest-"):
                if ep["script_hits"] != len(ep["policy"]["script"]):raise ValueError("paired physical prefix diverged")
                if not design:raise ValueError("retest tasks require their paired verification design")
                attempts.append({k:ep[k] for k in ("id","root","source","policy","status","reward")})
            library.extract(db,ep,item.get("arm",arm),item["events"],projection)
        library.compare_all(db)
        if design:
            from evidence import evaluate
            labels = evaluate(db,design,attempts,lambda eid: archive.get(eid)["episode"])
            dump(directory/"verification.json.gz",dict(design=design,results=labels))
        db.commit()
        if db.execute("pragma integrity_check").fetchone() != ("ok",):
            raise ValueError("witness index integrity check failed")
    finally:
        db.close()
