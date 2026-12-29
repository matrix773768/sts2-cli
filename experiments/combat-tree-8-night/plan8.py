"""Pre-allocation. Only P2 intake before freeze, not a peek at research performance."""
from p2_8 import *
PIN='204bfdae9956c1ef58c75c436dfcccb9b276bd5f6cba6460efe8d85162393a5e'
REG='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
CELLS=['1Weak','1Normal','1Elite','1Boss','2Weak','2Normal','2Elite','2Boss']
def label(e):return str(e['entry']['act'])+e['room']
def acquire():
    verify();assert len(registry('fixed'))==512 and len(registry('natural'))==128
    v=dict(start=START,at=now(),remaining=remain(),manifest=PIN,registry=REG,source=pins(),
        fixed_worlds=512,quota={k:256 for k in CELLS if k not in ('1Elite','1Boss')},eb=64,natural=128,
        ordinary='First 256 available per listed cell from independent fixed worlds, no screening on outcomes, length, mechanisms or controller. Include final losses. Each cell ordered by within-world occurrence then registry index. If shorter use every acquired entry and explicitly flag shortages. Technical failures stay. Act1 EB exclusively PANEL-1 q64 nested prefixes.',
        pairs='Primary coverage strategy vs physical P. Same-cell alternative off vs event and n are frozen before test. Original donor clusters. Death completed at zero. No replacement. Missing/stop count towards assigned denominator.',
        natural_schedule=[8,32,64,128],trajectories='Both arms, each controls its entire trajectory. No transfer into tuning.')
    info('acquisition',save('plan.json',v))
def cohort(group,limit):
    assert group in ('dev','fixed')
    if group=='fixed':assert (OUT/'freeze.json').is_file()and limit==512
    worlds=registry(group);order={k:[]for k in CELLS}
    for i in range(limit):
        z=get(f'p2/{group}/{i:04}.gz');w=z['world']
        assert z['i']==i and z['master']==worlds[i]['master']and w['world']==worlds[i]['seed']
        count=Counter()
        for j,e in enumerate(w['ov_fights']):
            k=label(e)
            order[k].append((count[k],i,j))
            count[k]+=1
    return {k:[[i,j]for _,i,j in sorted(v)]for k,v in order.items()}
def sample(group,i,j):
    z=get(f'p2/{group}/{i:04}.gz');w=z['world'];e=w['ov_fights'][j]
    return dict(seed=w['world'],prefix=w['tape'][:e['step']]),e
if __name__=='__main__':acquire()
