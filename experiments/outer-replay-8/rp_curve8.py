"""Development-only 10k learning-curve point. The main selection always uses the full fit."""
from domain8 import *
import rp_train8 as fit
from rp_batch8 import PACK,fast,paths,put5,donefile
CURVE=fit.CACHE/'curve10'
PANEL=CURVE/'prefix.json.gz'

def planned():
    tasks=[]
    s=0
    for t in fast(PACK)['units']['train']:
        tasks.append(t)
        s+=len(t['moves'])*t['n']
        if s>=10000:break
    return tasks

def freeze_prefix():
    gate(500000000)
    tasks=planned()
    refs={}
    for t in tasks:
        _,rec,fail=paths(t)
        assert rec.exists()!=fail.exists(),t['id']
        refs[sig(t)]=pin(rec if rec.exists() else fail)
    if not PANEL.exists():
        put5(PANEL,dict(plan=sig(tasks),refs=refs,complete=True,at=now().isoformat()))
    assert fast(PANEL)['refs']==refs
    print('dev-only first blocks',len(tasks),flush=True)

if __name__=='__main__':
    freeze_prefix()
    fit.FIT=CURVE/'selection.json.gz'
    fit.FROZEN=CURVE/'corpus.json.gz'
    # Only the training manifest/rows are redirected. Use the same stream algorithm,
    # optimizer, initial states, dev split, epochs and feature adapters as the main fit.
    fit.donefile=lambda g:PANEL if g=='train' else donefile(g)
    fit.gettasks=lambda g:planned() if g=='train' else fast(PACK)['units'][g]
    fit.train()
