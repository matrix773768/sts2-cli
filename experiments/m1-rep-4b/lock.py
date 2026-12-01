from datetime import datetime, timezone
from common import *

def main():
    pp=paths()
    latest=load(pp["latest"])
    assert sha(pp["start"])==read(RUN/"parent.json")["sha256"]
    assert sha(pp["latest"])==read(RUN/"run-ended.json")["final_sha256"]
    lock=dict(base="b96b16630196aeb2278248ae4c762c0bbf9f54b1",native=sha(EXE),models={},
              panels={"greedy":[97100000,1024],"sample":[97200000,512]},policy_rng="seed + 43810",
              analysis="All scheduled worlds, paired between models within each mode; pointwise 95% intervals. No exclusions or replacement.",
              continuation="Development best, conditional on separate resolution of numerical replay guard.")
    for label,p in pp.items():
        cp=load(p)
        d=cp["state"]
        assert cp["seal"]==latest["seal"]
        if label=="best": assert d["update"]==latest["state"]["best_update"]
        lock["models"][label]=dict(file=p.name,sha256=sha(p),weights=cp["weights"],total=d["total"],update=d["update"])
    p=HERE/"selection-lock.json"
    if p.exists():
        prev=read(p)
        assert lock=={k:v for k,v in prev.items() if k!="locked_utc"}
    else:
        lock["locked_utc"]=datetime.now(timezone.utc).isoformat()
        with p.open("x",encoding="utf8") as f:json.dump(lock,f,indent=2)
    print(sha(p),json.dumps(lock["models"]))
if __name__=="__main__":main()
