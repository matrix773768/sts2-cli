"""Time the existing O96 FULL standard workload under a new output root."""
from rl2_env import active,JOB,END
import sys
import tp8_run

campaign=tp8_run.run_campaign


def isolated(args,**kwargs):
    active()
    kwargs.update(root=JOB/"queries",cap=2_000_000_000)
    campaign(args,**kwargs)


if __name__=="__main__":
    tp8_run.run_campaign=isolated
    sys.argv=[sys.argv[0],"speed","o96","mechanism","--input","capacity-mixed",
              "--limit","480","--deadline",END.isoformat()]
    tp8_run.main()
