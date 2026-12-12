"""Independent secondary camp replication on both extra Legacy rosters."""
from rl2_env import JOB,save,read,pin,active
from datetime import datetime
from cohort import supervise


def main():
    target=JOB/"camp-extra/plan.json"
    if not target.exists():
        save(target,dict(time=datetime.now().astimezone().isoformat(),source=pin(JOB/"replication/schedule.json"),
            model=pin(JOB/"models/matched-camp.json"),test="two extra panels pooled, exploratory, no primary data"))
    from rl2_audit import analyze,paired,summarize,OUT
    legacy=[]
    camp=[]
    for i,first in enumerate(read(JOB/"replication/schedule.json")["starts"]):
        active()
        tag=f"extra-camp{i}"
        supervise(tag,first,1024,"eval","matched-camp")
        if not (OUT/(tag+".json")).exists():
            analyze(tag)
        legacy.extend(read(OUT/f"rep{i}-legacy.json.gz"))
        camp.extend(read(OUT/(tag+".json.gz")))
    result=paired(legacy,camp)
    print(result["differences"]["clear2"],result["exact_mcnemar_two_sided"])
    save(JOB/"camp-extra/results.json",dict(legacy=summarize(legacy),camp=summarize(camp),comparison=result))


if __name__=="__main__":
    main()
