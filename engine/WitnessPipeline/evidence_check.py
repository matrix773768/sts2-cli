"""Reproduce a real predeclared REP-9B paired verification case, including both arms."""
import json
import sqlite3

from pipeline import OUT, produce
from archive import Archive
from audit import check
from common import WORK as LEGACY, fight, read
import library


def run():
    with sqlite3.connect(f"file:{(LEGACY/'witness-v01.sqlite').as_posix()}?mode=ro",uri=True) as old:
        # This acceptance fixture checks a non-empty evidence grade, not tactical yield.
        rows=old.execute("select root,template from verification group by root,template having sum(exact)>=2 order by root").fetchall()
        root_id=next(r for r,rid in rows if library.get_route(old,rid)["evidence_grade"]=="replicated")
        case=next(c for c in read(LEGACY/"retest-design.json.gz") if c["root"]==root_id)
        root=next(r for r in read(LEGACY/"course-roots.json.gz") if r["id"]==root_id)
        ids=[v["ep"] for v in case["arms"].values()]
        ids.extend(r["id"] for r in read(LEGACY/"attempts-retest.json.gz")["attempts"] if r["root"]==root_id)
        tasks=[]
        for eid in ids:
            ep=read(LEGACY/"episodes"/(eid+".json.gz"))
            p=ep["policy"]
            j=fight(root,p["pct"],p["rng"],p["sample"])
            j.update(p)
            assert "restore_step" not in p
            tasks.append(dict(root=root,model=ep["model"],source=ep["source"],job=j))
        out=OUT/"replicated-fixture"
        produce(tasks,out,design=[case])
        arc=Archive(out)
        independent=check(arc,ids[:2])
        query="""select v.arm,t.sig,v.ep,r.sig,v.rng,v.exact,v.effect,v.win,v.reward
                 from verification v join route t on v.template=t.id join route r on v.route=r.id
                 where v.root=? order by v.arm,v.rng"""
        with sqlite3.connect(out/"index.sqlite") as new:
            trials=new.execute(query,(root_id,)).fetchall()
            assert len(trials)==16 and trials==old.execute(query,(root_id,)).fetchall()
            grades=[]
            for arm,ref in case["arms"].items():
                eid=ref["ep"]
                def route(db,archive=None):
                    rid=db.execute("select template from verification where root=? and arm=? limit 1",(root_id,arm)).fetchone()[0]
                    return library.get_route(db,rid,eid,archive=archive)
                a,b=route(old),route(new,arc)
                for key in ("signature","evidence","evidence_grade","stable_on_sampled_suffix","effect","actions","successor"):
                    assert a[key]==b[key],key
                grades.append([arm,b["evidence_grade"],b["stable_on_sampled_suffix"],b["evidence"]])
        result=dict(root=root_id,episodes=len(ids),denominator=len(trials),grades=grades,independent=independent)
        (OUT/"evidence-check.json").write_text(json.dumps(result,indent=2))
        print(result)


if __name__=="__main__":
    run()
