from identity import *
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win
p=int((LOG/"watchdog-kill.log").read_text().strip())
test=read(LOG/"queue/watchdog-kill.done");assert test["exit"]!=0 and win.process_identity(p) is None
write(OUT/"watchdog-proof.json",dict(test=test,child_pid=p,descendant_dead=True,controller=read(LOG/"controller.json"),start=START,gate=GATE,deadline=END,external_guard_cutoff=END-12,per_task_drain=True))
