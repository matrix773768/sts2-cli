"""Check the producer amendment and replay raw labels in the original D1 executable."""
import hashlib
import subprocess
from common import *

def main():
    f=read(E/"freeze.json");src=(HERE/"produce.py").read_text(encoding="utf8")
    first=src.index('                assert r["opening"]');last=src.index('            rows.append',first)
    old=src[:first]+'                assert r["opening"]==j["spec"]["hp"] and not r["multiplayer"] and (r["end"]>0)==(r["status"]=="Victory")\n'+src[last:]
    archived=read(HERE/"evidence/freeze.json")["producer"]
    assert hashlib.sha256(old.encode()).hexdigest()==archived
    assert f["producer"] in (archived,digest(HERE/"produce.py"))
    cases=[];expected=[]
    paths=[E/"train-000.gz",E/"train-099.gz",E/"train-299.gz",E/"confirm-SPINY_TOAD_NORMAL.gz"]
    for path in paths:
        if not path.exists():continue
        a=read(path);by_id={r["id"]:r for r in a["broad"]+a["candidates"]}
        rows=a["labels"][:4]+[r for r in a["labels"] if r["status"]=="terminal_hp_disagreement"]
        for r in rows:
            cases.append(dict(family=str(r["root"]),spec=by_id[r["root"]]["spec"]|dict(seed=r["seed"])))
            expected.append(r)
    path=BUILD/"replay-cases.json";path.write_text(json.dumps(cases))
    assert digest(previous.EXE)==read(D1/"evidence/freeze.json")["exe"]
    for r,line in zip(expected,subprocess.check_output([previous.EXE,previous.W,path,"0","0","off"]).splitlines(),strict=True):
        y=json.loads(line)
        assert all(r[k]==y[k] for k in ("steps","end","end_max","end_gold","end_potions","scaled_stat_delta","seed"))
        if r["status"]=="terminal_hp_disagreement":assert y["status"]=="Defeat" and y["end"]>0
        else:assert r["status"]==y["status"]
    save(E/"replay-checks.json",dict(cross_binary_replays=len(cases),policy=digest(previous.W),
         freeze_producer=f["producer"],amended_producer=digest(HERE/"produce.py"),amendment="terminal/HP disagreement retained and excluded",shared_rule_catalog=digest(E/"catalog.gz")))
if __name__=="__main__":main()
