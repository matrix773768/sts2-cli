"""Time-limited paired isolation of the learned route with camp thresholds held fixed."""
import time
from orl_job import JOB, END, read, save, pin, exclusive
from fit_contrasts import variant
from cohort import supervise
from orl_measure import aggregate, write
from rl_metrics import paired


def main():
    choice = read(JOB/"selection.json")
    assert choice["primary"]=="late"
    plan = JOB/"ablation-plan.json"
    if not plan.exists():
        assert not (JOB/"panels/confirm-legacy/result.json").exists()
        variant("late","matched-camp",scope=["rest"])
        save(plan,dict(parent=choice["models"]["late"],model=pin(JOB/"models/matched-camp.json"),
             start=choice["first"],sizes=[1024,768,512,256],reserve_s=1080,safety=1.2,
             locked_at=time.time(),criterion="first eligible size based on elapsed time only"))
    config = read(plan)
    while not (JOB/"final-paired.json").exists():
        if time.time()>END.timestamp()-config["reserve_s"]:
            return
        time.sleep(15)
    decision = JOB/"ablation-dose.json"
    if not decision.exists():
        seconds_left = END.timestamp()-time.time()
        cost = max(read(JOB/"panels"/("confirm-"+n)/"result.json")["wall_s"]/choice["n"] for n in choice["arms"])
        n = next((n for n in config["sizes"] if n*cost*config["safety"]+config["reserve_s"]<seconds_left),0)
        save(decision,dict(n=n,seconds_left=seconds_left,wall_per_world=cost))
    n = read(decision)["n"]
    if n:
        supervise("ablation",config["start"],n,model="matched-camp")
        camp,_ = aggregate("ablation")
        late,_ = aggregate("confirm-late")
        write(JOB/"ablation-paired.json",paired(camp,late[:n]))


if __name__=="__main__":
    with exclusive("ablate"):
        main()
