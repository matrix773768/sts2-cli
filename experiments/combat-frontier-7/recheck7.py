"""Repeat the complete historical crossover proof. Keep the failed partial run."""
import crossover7 as prior
from hub7 import W,H,log,get
def save(path,proof):
    if W/'checkExchange'in path.parents:
        if path.exists():
            saved=get(path)
            assert saved['frames']==proof['frames']
            assert all(saved['native'][k]==proof['native'][k]for k in ('tape','won','settled','paid','drink','discard'))
        path=W/'checkExchangeB'/path.relative_to(W/'checkExchange')
    log(path,proof)
if __name__=='__main__':
    prior.log=save
    prior.test()
