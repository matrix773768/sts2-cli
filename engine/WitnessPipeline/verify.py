"""Check logical records, route indices, and an independent native replay sample."""
import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path

from archive import Archive
from benchmark import OUT, P0
from build import EXE
from common import assets, fight, pool, read, run
import common
from events import EVENT_EXE
from replay import script, resume_job

TABLES = ("episode","route","occurrence","comparison","edge","public_state","verification")
QUERIES = {
    "states": "select count(*) from public_state",
    "routes": "select count(*) from route",
    "full_turns": """select count(distinct o.route) from occurrence o join edge b
            on o.ep=b.ep and o.boundary=b.ordinal and o.begin=b.turn_start""",
    "witnesses": """select count(*) from route where flags>0 or id in
            (select route from comparison where better_final or better_local)""",
    "improved_groups": """select count(*) from (select c.root,c.h,r.state,r.horizon from comparison c
            join route r on c.route=r.id group by c.root,c.h,r.state,r.horizon
            having max(c.greedy)=1 and max(c.better_local or c.better_final)=1)"""
}


def same_index(path, other):
    db = sqlite3.connect(path)
    try:
        db.execute("attach ? as baseline",(str(other),))
        counts = {}
        for table in TABLES:
            for a,b in [("main","baseline"),("baseline","main")]:
                q = f"select * from {a}.{table} except select * from {b}.{table} limit 1"
                if db.execute(q).fetchone() is not None:
                    raise AssertionError((table,a,b))
            counts[table] = db.execute("select count(*) from "+table).fetchone()[0]
        return counts
    finally:
        db.close()


def audit(archive, eids):
    results = Counter()
    with pool("latest","independent",exe=EVENT_EXE,n=min(len(eids),8),work=OUT/"scratch") as workers:
        records = [archive.get(eid) for eid in eids]
        jobs = []
        for item in records:
            ep = item["episode"]
            p = ep["policy"]
            j = fight(item["root"],p["pct"],p["rng"],witness=True,effect_events=True)
            j.update(script=script(ep,len(ep["steps"])),prune=False)
            jobs.append(j)
        for item,row in zip(records,run(workers,jobs),strict=True):
            ep = item["episode"]
            assert row["script_hits"] == row["steps"] == len(ep["steps"])
            assert row["actions_hash"] == ep["hash"] and row["settled"] == ep["settled"]
            assert row["status"] == ep["status"] and row["reward"] == ep["reward"]
            assert [s["events"] for s in row["detail"]] == item["events"]["steps"]
            results["audited_decisions"] += row["steps"]
            results["audited_episodes"] += 1
        jobs = []
        items = []
        for item in records:
            ep = item["episode"]
            edges = [i for i,(_,c) in enumerate(ep["boundaries"]) if c["draw"]>=0]
            if edges:
                jobs.append(resume_job(item["root"],ep,edges[len(edges)//2]))
                items.append(item)
        for j,item,row in zip(jobs,items,run(workers,jobs),strict=True):
            assert row["valid"] and row["script_hits"] == len(j["script"])
            if not item["episode"]["policy"]["sample"]:
                assert item["episode"]["hash"] == row["actions_hash"]
            results["restored_C"] += 1
    return dict(results)


def verify(path):
    archive = Archive(path)
    ids = list(archive.index["episodes"])
    result = Counter()
    for eid in ids:
        item = archive.get(eid)
        for kind,name in (("episodes","episode"),("events","events")):
            old = read(P0/"D"/kind/(eid+".json.gz"))
            new = dict(item[name])
            assert new.pop("native") == archive.index["native"]
            old.pop("native")
            if old != new:raise AssertionError((eid,kind,[k for k in old if old[k]!=new[k]]))
        result["episodes"] += 1
        result["events"] += sum(len(rows) for step in item["events"]["steps"] for _,rows in step)
        result["C"] += sum(c["draw"]>=0 for _,c in item["episode"]["boundaries"])
    tables = same_index(path/"index.sqlite",P0/"index-144-plain.sqlite")
    with sqlite3.connect(path/"index.sqlite") as db:
        labels = archive.route(db,1)
        assert labels["actions"] and labels["evidence_grade"] == "observed"
        counters = {k:db.execute(q).fetchone()[0] for k,q in QUERIES.items()}
    independent = audit(archive,[ids[i] for i in (0,27,64,97,160,193,240,287)])
    return dict(records=result,tables=tables,counts=counters,independent=independent)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("name")
    args=parser.parse_args()
    results=verify(OUT/args.name)
    (OUT/(args.name+"-verified.json")).write_text(json.dumps(results,indent=2))
    print(results)
