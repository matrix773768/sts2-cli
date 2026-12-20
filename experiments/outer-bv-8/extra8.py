"""Offline-only, reserved world population. Starts only after all four confirm tables and reverse replay."""
from bv import *
from produce8 import pinned
import harvest
def main(name):
    assert name=='reserved'
    pinned()
    assert (OUT/'reference.json').exists() and (OUT/'cold.json').exists() and (OUT/'panel.json').exists()
    assert (U/'blocks/reverse/00000.gz').exists()
    lock=OUT/'regret-lock.json'
    assert elapsed()<32000
    if not lock.exists():
        put(lock,dict(t=stamp(),elapsed=elapsed(),model=digest(U/'models/main/frozen.json'),keys=roles()['regret'],
            hashes={p:digest(OUT/p) for p in ['reference.json','paired.json','behavior.json','future.json','cold.json','panel.json']},
            windows='First public menu of Act 1, then first beginning at t>=1/3 of Act 1, t>=2/3 of Act 1 and t>=1/3 of Act 2. Separate lengths 2-5. No cross-domain transplant.',
            constraint='Fixed root Progress, resources, public law and boss. Static card additions from consecutive eligible offers. No value attributed to a real trajectory.',
            stop=33800))
    with mutex('campaign'):
        harvest.batch('regret',[(i,harvest.roots('regret',i,64)) for i in (0,64)],8)
if __name__=='__main__':run(main)
