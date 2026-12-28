"""One natural trajectory for the targeted normal development group, including the known example."""
from touch2 import *
import nativecost
TR='tonic'
def run():
    selected=[v for v in get('touch/pool.gz')['items']if v['room']=='Normal']
    roles={'S':limb(58),'J':study(limb(58),8)}
    keep('tonic-plan.json',dict(phase='diagnostic reuse, all targeted Normal, no reserve claims',
        main=pin(OUT/'transfer.json'),extra=pin(OUT/'touch/focus.json'),label=TR,
        arm={k:asdict(v)for k,v in roles.items()},keys=[r['rank']for r in selected],source=pin(HOME/'tonic.py')))
    physical2.NAMES['J']='Choice'
    physical2.experiment(TR,'v41',selected,'PrSJ',roles,True,receipt=pin(OUT/'transfer.json'))
def report():
    nativecost.LABELS['J']='Choice'
    nativecost.panel(TR,'TONIC')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
