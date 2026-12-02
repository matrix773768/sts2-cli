"""Offline assertions on measured trajectories, bounded rewards, quotas and public learning APIs."""
import copy
import sqlite3
import tempfile
from collections import Counter
from common import *
from exposures import ExposureLedger,LEVELS
from rewards import scores,progress,TARGETS
from library import DB,by_state,get_route,alternatives
from routes import actor_scores,continue_c,metric_leaders
from replay import episode,resume_job
from library import course_index

def rejected(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("invalid operation accepted")

def ledger_check():
    a=dict(stage=4,world=1,build="b",ancestor="a",root="r")
    limits=dict.fromkeys(LEVELS,1)
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/"test.sqlite";ledger=ExposureLedger(path,[a],limits)
        assert ledger.reserve([("x",4,75),("x",4,75),("y",4,100)])[-1] is None
        rejected(lambda:ledger.reserve([("x",4,100)]))
        ledger.finish("x","receipt");ledger.db.close()
        ledger=ExposureLedger(path,[a],limits)
        assert ledger.reserve([("x",4,75)])[0]["root"]=="r"
        ledger.finish("x","receipt")
        rejected(lambda:ledger.finish("x","different"));rejected(lambda:ledger.finish("z","missing"))
        rejected(lambda:ledger.reserve([("z",4,65)]))
        rejected(lambda:ExposureLedger(path,[dict(a,root="s")],limits))
        assert ledger.db.execute("select count(*) from draw").fetchone()[0]==1
        ledger.db.close()
    with sqlite3.connect(WORK/"exposure.sqlite") as db:
        assert db.execute("select count(*),count(completed) from draw").fetchone()==(1152,1152)
        maximum={k:db.execute(f"select max(n) from (select count(*) n from draw group by {k})").fetchone()[0] for k in LEVELS}
    return maximum

def rewards_check():
    natural=old("natural");total=0;looped=0;hp_events=0
    for r in natural:
        if r["status"]!="Death":continue
        s=scores(r);total+=1
        assert 0<=s["p"]<=1 and s["linear"]<=s["survival"]<=s["linear"]+.10000001
        if len(r["trace"])>=3:
            dup=dict(r,trace=[r["trace"][0]]+[v for v in r["trace"][1:-1] for _ in range(3)]+[r["trace"][-1]])
            assert scores(dup)==s;looped+=1
        hp_events+=s["milestones"]>0
    assert progress("WATERFALL_GIANT_BOSS",[("WaterfallGiant",999999990,999999999)],0)==1.
    assert progress("TEST_SUBJECT_BOSS",[("TestSubject",212,212)],111)==111/636
    assert progress("TEST_SUBJECT_BOSS",[("TestSubject",313,313)],111)==323/636
    # Net terminal HP ignores arbitrary intervening damage/heal and repeated summoned minion kills.
    for hp in (0,50,199):
        p=progress("THE_KIN_BOSS",[("KinPriest",hp,199)],0)
        assert p==progress("THE_KIN_BOSS",[("KinPriest",hp,199)]+[("KinFollower",0,50)]*15,0)
    assert progress("KAISER_CRAB_BOSS",[("Crusher",0,219),("Rocket",100,200)],0)==1-100/419
    return dict(losses=total,stall_duplicates=looped,survival_positive=hp_events)

def library_check():
    with sqlite3.connect(DB) as db:
        assert db.execute("pragma integrity_check").fetchone()==("ok",)
        rows=db.execute("""select v.template,o.ep,r.state,r.horizon from verification v join occurrence o on o.route=v.template
          join episode e on o.ep=e.id join route r on r.id=o.route where v.arm='alternative' and e.source='historical' and r.horizon='C'
          order by v.root,o.begin limit 1""").fetchone()
        rid,eid,state,horizon=rows
        route=get_route(db,rid,eid);source=route["source"]
        assert not {"action","logits","post_action_damage_events","reward","rng","mechanism_newly_observed"}.intersection(route["start"])
        assert any(r[0]==rid for r in by_state(db,state))
        peers=alternatives(db,source["root"],source["policy"]["pct"],state,horizon)
        assert any(r[0]==rid for r in peers) and any(r[3] for r in peers)
        leaders=metric_leaders(db,peers,"damage",False)
        assert leaders and all(row["route"] in {p[0] for p in peers} for row in leaders)
        assert len(route["actions"])==route["end"]-route["begin"]
        benchmark=actor_scores(route,"latest")
        assert [s["action"] for s in benchmark["scores"]]==[s["action"] for s in route["actions"]]
        continuation=continue_c(route,"latest",9009011)
        assert continuation["terminal"]
        ep=episode(eid);root=course_index()[ep["root"]]
        fallback=fight(root,ep["policy"]["pct"])
        bad=dict(fallback,script=[["mismatched-public-menu",0]])
        with pool("latest","mismatch-control",n=1) as w:
            plain,guarded=run(w,[fallback,bad])
        assert guarded["script_hits"]==0 and guarded["actions_hash"]==plain["actions_hash"]
        job=resume_job(root,ep,route["boundary_index"])
        job["restore_c"]["state"]["board"]["hp"]+=1
        # A negative control gets its own short-lived worker. Require the native C
        # assertion in stderr so unrelated failures cannot masquerade as a rejection.
        with tempfile.TemporaryDirectory(dir=WORK) as dest:
            import subprocess
            folder=Path(dest)
            for asset,name in (("weights","capacity.bin"),("meta","capacity.json")):
                shutil.copyfile(assets.verify(INDEX["models"]["latest"][asset]),folder/name)
            (folder/"jobs.json").write_text(json.dumps([job]),encoding="utf8")
            result=subprocess.run([EXE,"worker",REPO/"experiments",folder],input="reload\nrun\n",
                             text=True,capture_output=True,timeout=30,encoding="utf8",errors="replace")
        assert result.returncode!=0 and "C replay mismatch before draw" in result.stderr
        counts=db.execute("select count(*) from episode").fetchone()[0]
        actual=sum(len(read(WORK/("attempts-"+g+".json.gz"))["attempts"]) for g in ("primary","prior-remainder","fresh","retest","menu","explore"))
        assert counts==actual
        return dict(route=rid,ep=eid,state=state,steps=len(route["actions"]),root=source["root"],peers=len(peers),leaders=leaders,
                    scores=[(s["action"],s["ranks"]) for s in benchmark["scores"]],c_suffix=len(continuation["suffix"]),
                    c_reward=continuation["reward"],episodes=counts,mismatch_fallback=True,corrupted_c_rejected=True)

if __name__=="__main__":
    result=dict(limits=ledger_check(),reward=rewards_check(),library=library_check())
    write(WORK/"acceptance.json.gz",result);print(result)
