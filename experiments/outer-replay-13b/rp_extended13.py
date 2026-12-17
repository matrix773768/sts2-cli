"""Initialize the amended clock in the supervisor's child and every Windows spawn child."""
from extra13 import b,extend
import sys
extend()
if __name__=='__main__':
    task,*args=sys.argv[1:]
    if task=='rp_fights13':
        import rp_fights13 as f
        assert args==['A','B','TA','TB']
        for group in args:f.launch(group,12,b.CUTOFF)
    elif task=='rp_meter13':
        import rp_meter12
        rp_meter12.DRAIN=b.DRAIN
        rp_meter12.watch()
    elif task=='rp_inspect13':
        import rp_inspect13 as q
        q.run(args[1:],int(args[0]))
    elif task=='rp_report13':
        import rp_report13 as report
        report.study()
    elif task=='rp_scores13':
        import rp_scores13 as s
        assert args in (['lock'],['verify'])
        if args[0]=='lock':s.lock()
        else:s.validate()
    elif task=='rp_review13':
        import rp_review13 as r
        assert args==['weights']
        r.weights()
    else:raise ValueError(task)
