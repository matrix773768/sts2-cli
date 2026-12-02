"""Exercise production CLI, archive query and independent replay; reject a duplicate run."""
import json
import sqlite3
import subprocess
import sys

from archive import Archive, dump
from audit import check
from benchmark import plan
from build import HERE, REPO
from common import assets
from pipeline import OUT


def main():
    tasks=plan(2,2)
    path=OUT/"cli-plan.json.gz"
    dump(path,tasks)
    target="rep9b-p1-cli-acceptance"
    cmd=[sys.executable,str(HERE/"pipeline.py"),str(path),target,"--workers","2"]
    subprocess.run(cmd,check=True,capture_output=True)
    directory=assets.resolve("experiment-logs/"+target)
    arc=Archive(directory)
    digest=assets.sha(directory/"manifest.json.gz")
    repeat=subprocess.run(cmd,capture_output=True)
    assert repeat.returncode and b"new destination" in repeat.stderr
    assert assets.sha(directory/"manifest.json.gz")==digest
    ids=list(arc.index["episodes"])
    replay=check(arc,ids)
    with sqlite3.connect(directory/"index.sqlite") as db:
        route=db.execute("select o.route from occurrence o join edge e on o.ep=e.ep and o.boundary=e.ordinal where e.kind='C' limit 1").fetchone()[0]
    results={}
    for op in ("show","score","resume"):
        argv=[sys.executable,str(REPO/"engine/BossCourse/routes.py"),op,str(route),"--collection",str(directory),"--greedy"]
        row=json.loads(subprocess.check_output(argv))
        results[op]=len(row["actions"] if op=="show" else row["scores"] if op=="score" else row["suffix"])
    result=dict(independent=replay,read_score_resume=results,duplicate_rejected=True)
    (OUT/"entry-check.json").write_text(json.dumps(result,indent=2))
    print(result)


if __name__=="__main__":
    main()
