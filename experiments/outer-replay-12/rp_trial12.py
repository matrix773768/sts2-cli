"""End-to-end source pilot. Keep these tail identities permanently outside model data."""
from domain12 import *
from rp_pool12 import PLAN,RULE,put5,origins
from rp_index12 import index,idxset,fast
from rp_recover12 import recover,roster
EXT=JOB/'design/cold-source.json'
if __name__=='__main__':
    assert now()<LOCK and not RULE.exists()
    ids=read(PLAN)['order']['train'][-128:]
    if not EXT.exists():
        put5(EXT,dict(seeds=ids,plan=pin(PLAN),role='pilot2',at=now().isoformat(),
           purpose='estimate setup cost once per pool for natural/index/restore, never train or evaluate'))
    assert ids==read(EXT)['seeds']
    origins('pilot2',10,ids,LOCK)
    index('pilot2',10)
    recover('pilot2',10)
