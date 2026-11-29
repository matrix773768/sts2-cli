"""Independent checks of public search rows, action binding, freeze and artifacts."""
from difflib import unified_diff
import gzip
import hashlib
import json
from pathlib import Path
from analyze import rows

here=Path(__file__).resolve().parent
e=here/"evidence"
root=here.parents[2];src=root/"sts2-infra3b/engine/SpireEngine/src"
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def export_patch():
    def diff(name,old,new):
        return "".join(unified_diff(old.splitlines(True),new.splitlines(True),
            fromfile="a/engine/SpireEngine/src/"+name if old else "/dev/null",
            tofile="b/engine/SpireEngine/src/"+name))
    lib=(src/"lib.rs").read_text()
    text=diff("lib.rs",lib,lib+"\npub mod natural;\n")
    module=(here/"natural.rs").read_text()+'\n#[cfg(test)]\n#[path="posterior_tests.rs"]\nmod posterior_tests;\n'
    text+=diff("natural.rs","",module)
    text+=diff("posterior_tests.rs","",(here/"posterior_tests.rs").read_text())
    (here/"infra-public-search.patch").write_bytes(text.encode())

def main():
    frozen=json.loads((e/"freeze.json").read_bytes())
    assert digest(root/"core-l03-build/target/release/l03.exe")==frozen["executable"]
    assert all(digest(here/name)==h for name,h in frozen["sources"].items())
    data=rows("confirm-v2.jsonl.gz")
    base=rows("confirm-g2.jsonl.gz")
    assert [r["seed"] for r in data]==[r["seed"] for r in base]==frozen["confirm"]
    checks=0;interventions=0;same=0
    for r,g in zip(data,base):
        assert r["battles"][0]["board_sha"]==g["battles"][0]["board_sha"]
        changed=False
        for n in r["notes"]:
            assert r["actions"][n["step"]]==n["i"]
            if "samples" not in n:
                assert n["i"]==n["ref"]
                continue
            vals=n["samples"];want=1 if n["mode"]=="exact" else frozen["k"]
            assert all(len(v)==want for v in vals.values())
            assert len(n["options"])==len(vals)
            if n["i"]!=n["ref"]:
                changed=True;interventions+=1
                assert all(None not in vals[str(j)] for j in (n["ref"],n["i"]))
                if n["mode"]=="mc":
                    ev=n["reevaluation"]
                    assert all(len(v)==want and None not in v for v in ev.values())
            checks+=1
        if not changed:
            assert r["actions"]==g["actions"] and r["status"]==g["status"]
            same+=1
    result=dict(seed_pairs=len(data),verified_searches=checks,executed_interventions=interventions,
                no_intervention_identical_runs=same,distribution_class_count=len(json.loads((e/"forward.json").read_bytes())["distribution"]))
    (e/"audit.json").write_text(json.dumps(result,indent=1))
    export_patch()
if __name__=="__main__":main()

