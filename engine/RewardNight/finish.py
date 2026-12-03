"""Render and audit the final report, then commit only this study on the frozen worktree."""
import ast
import re
import subprocess
from xml.etree import ElementTree
from night_inputs import *

def finish():
    import report
    renderer=Path(os.environ.get("REP10A_PLOT_PYTHON",str(Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe")))
    subprocess.run([str(renderer),str(HERE/"curves.py")],check=True)
    report.main()
    doc=REPO/"docs/m1-rep-10a-results.md";body=doc.read_text(encoding="utf8")
    for path in re.findall(r"\]\(([^)]+)\)",body):
        if not (doc.parent/path).is_file():raise ValueError("broken report link "+path)
    ElementTree.parse(OUT/"training-curves.svg")
    for p in HERE.glob("*.py"):ast.parse(p.read_text(encoding="utf8"))
    subprocess.run([sys.executable,str(HERE/"replay_win.py"),str(OUT/"first-clear.json.gz")],check=True)
    q=read(OUT/"compute.json")
    assert q["frames"]==4096*q["updates"] and all(r["n"]==1024 for r in q["final"].values())
    def git(*args):return subprocess.check_output(["git","-C",str(REPO),*args],text=True).strip()
    audit=read(OUT/"independent-evaluation.json")
    assert len(audit["models"])==4 and audit["formal_model_runs"]==53248
    assert all(v["primary"]["n"]==1024 and v["replication"]["n"]==12288 for v in audit["models"].values())
    receipt=dict(report=assets.sha(doc),evaluation=assets.sha(OUT/"independent-evaluation.json"),
                 formal_wins=len(audit["formal_victories"]),updates=q["updates"],finished=time.time())
    save(LOG/"report-verified.json",receipt)
    if git("branch","--show-current")!="research/m1-rep-9d2a" or git("rev-parse","HEAD")!=CFG["base"]:
        raise RuntimeError("worktree changed before publication")
    scope=["docs/m1-rep-10a-results.md","engine/RewardNight","experiments/m1-rep-10a"]
    git("add","--",*scope)
    git("diff","--cached","--check","--",*scope)
    git("commit","--only","-m","Archive REP-10A PPO and paired independent A10 NoSL evaluations","--",*scope)
    publication=dict(status=git("status","--short","--branch"),commit=git("rev-parse","HEAD"))
    save(LOG/"git-publication.json",publication)
    save(LOG/"confirmed.json",dict(time=time.time(),mode="evaluation-only-makeup",
         lock=assets.entry(LOG/"makeup-lock.json"),verified=assets.entry(LOG/"report-verified.json"),commit=publication["commit"]))
