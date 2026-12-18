"""Regression on the separate pilot only."""
from entrance import *
from rp_slam import inspect,setup
from rp_check import group,setup as init
def run():
    init();setup()
    c=Counter();zero=[]
    for ref in read(Z/'pilot/analysis.json')['blocks']:
        data,stats,evs,issues=group(ref)
        assert not issues
        c.update(stats);zero.extend(inspect(('pilot',ref)))
    assert c['full']==96 and c['cs']==436 and c['nested']==810 and zero
    return dict(counts=c,zero=len(zero),native=read(Z/'pilot.json')['tests'])
def main():
    safe()
    with ProcessPoolExecutor(1) as p:x=p.submit(run).result()
    emit('tests.json',x);print(x)
if __name__=='__main__':main()
