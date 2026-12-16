"""Extra historical domain audit including the older probe-only fold and engineering labels."""
from domain9 import *
from rp_plan9 import DES,ALL,LOCK,fast,put5
import gc

def check_extra(keys):
    d=SEVEN/'results/observations.json.gz'
    assert sha(d)==fast(SEVEN/'results/manifest.json')[d.name]
    previous=fast(d)
    rows={k:[y for b in part for y in b['rows']] for k,part in previous.items()}
    refs={}
    for j,source in enumerate((SEVENTH,EIGHTH),7):
        inventory=fast(source/'inventory.json.gz')
        data=[]
        for items in ALL.values():
            for enemy in items:
                key='engineering/'+enemy+'.json.gz'
                f=source/key
                assert inventory[key]==[f.stat().st_size,sha(f)]
                refs[str(j)+'/'+key]=inventory[key]
                data.extend(x['label'] for x in fast(f)['data'])
        rows['engineering'+str(j)]=data
    record={}
    for name,part in rows.items():
        values=sorted({(v['key'],v['actor']) for v in part})
        for field in ('key','actor'):
            assert not {x[field] for x in keys}&{v[field] for v in part}
        record[name]=dict(n=len(values),digest=sig(values))
    return dict(recheck=record,hashes=refs,probing=sha(d),keys=sig(keys))
if __name__=='__main__':
    gate(300000000)
    gc.disable()
    assert not LOCK.exists()
    out=check_extra(fast(DES/'keys.json.gz')['keys'])
    print({k:v['n'] for k,v in out['recheck'].items()})
    print(put5(DES/'extra-keys.json',out))
