"""Compare independent rule-table samples to the frozen D1 importer at matched seeds."""
import re
import subprocess
import time
from common import *
def main():
    start=time.perf_counter();cat=read(E/"catalog.gz")["entries"]
    pilots=read(E/"pilot-000.gz")["broad"];base=[pilots[0],next(r for r in pilots if r["source"]=="synergy")]
    jobs=[];refs=[]
    for enc,e in cat.items():
        for j in [0,73]:
            for root,hp in zip(base,[18,81]):
                s=root["spec"]|dict(encounter=enc,act=e["act"],act_variant=e["variant"],hp=hp,max_hp=88,seed=f"D11SPAWN{enc}{j}")
                jobs.append(dict(family=str(len(jobs)),spec=s));refs.append([(x["species"],x["hp"]) for x in e["worlds"][j]])
    path=BUILD/"spawn-check.json";path.write_text(json.dumps(jobs))
    original=previous.EXE
    assert digest(original)==read(D1/"evidence/freeze.json")["exe"]
    rows=subprocess.check_output([original,previous.W,path,"0","0","off"]).splitlines()
    for job,expected,line in zip(jobs,refs,rows,strict=True):
        r=json.loads(line);actual=[(k.split('"')[1],hp) for k,hp in r["enemies"]]
        assert r["opening"]==job["spec"]["hp"] and actual==expected
    save(E/"spawn-check.json",dict(worlds=len(rows),encounters=len(cat),matched_fields=["slot order","species","HP"],
        deck_and_hp_variants=2,rule_seeds=[0,73],original=digest(original),seconds=time.perf_counter()-start))
if __name__=="__main__":main()
