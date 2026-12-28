"""Conditional drink timing and resource use. Cold test uses isleproof."""
import islands, isleproof
from islands import *
ITEMS={'Maw':('32570','Leaf'),'MawDelay':('32570','Dose'),'Slime':('2593','Dose'),'Nib':('30793','Dose')}
def start(key):
    k,a=ITEMS[key];ctx={b:get('dose3/'+k+'-'+b+'.gz')for b in ['Class',a]}
    v=ctx['Class'];s=tuple(v['steps'][0]['s'])
    assert all(tuple(q['steps'][0]['s'])==s and q['initial']==v['initial']for q in ctx.values())
    return v['initial'],s,{a:q['calls'][0]for a,q in ctx.items()},{a:Setup(**q['cfg'])for a,q in ctx.items()}
def invoke(op,*args):
    for mod in (islands,isleproof):
        mod.case=start;mod.LOCS={k:('dose3',s,'v58',0,b)for k,(s,b)in ITEMS.items()}
    if op=='config':return islands.config(args[0],args[1],','.join(ITEMS),args[2])
    if op in ('run','report','prove'):
        assert set(get(args[0]+'/spec.json')['cases'])==set(ITEMS)
        return getattr(islands if op=='run'else isleproof,op)(*args)
    raise ValueError(op)
if __name__=='__main__':invoke(*sys.argv[1:])
