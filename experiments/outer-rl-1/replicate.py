"""Post-hoc second-half replication. Keep the predeclared ablation result intact."""
from orl_job import JOB, read, pin, exclusive, save
from cohort import supervise
from orl_measure import aggregate, write
from rl_metrics import paired


def main():
    design = read(JOB/"selection.json")
    start = read(JOB/"ablation-dose.json")["n"]
    assert start==1024 and design["n"]==2048
    assert read(JOB/"ablation-plan.json")["model"]==pin(JOB/"models/matched-camp.json")
    receipt = JOB/"replication-plan.json"
    if not receipt.exists():
        save(receipt,dict(post_hoc=True,reason="positive reach change, inconclusive final conversions",
            previous=pin(JOB/"ablation-paired.json"),start=design["first"]+start,n=1024))
    supervise("replicate",design["first"]+start,1024,model="matched-camp")
    second,_ = aggregate("replicate")
    first,_ = aggregate("ablation")
    late,_ = aggregate("confirm-late")
    legacy,_ = aggregate("confirm-legacy")
    write(JOB/"replication.json",dict(second=paired(second,late[start:]),
        pooled=paired(first+second,late),camp_vs_legacy=paired(legacy,first+second)))


if __name__=="__main__":
    with exclusive("replicate"):
        main()
