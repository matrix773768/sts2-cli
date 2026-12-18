"""Optional paired endpoint supervision. Each item is a two-route menu with 8 paired outcomes."""
from night import *
from library import digest,split,public_fields
from functools import lru_cache

ARMS=('P0','P1-MC','P1-TD')
LABELS=X/'paired/shared-C-mc.json.gz'

@lru_cache(1)
def checked():
    data=obj(LABELS)
    assert data['MC_only'] and data['assignment']==pin(X/'paired/allocation.json.gz')
    menu={}
    for row in data['labels']:
        s=row['seed'];route=row['origin']
        b,d=row['board'],row['deck']
        assert row['partition']==split(s) and public_fields(b) and row['identity']==digest([b,d])
        assert route not in menu.setdefault(s,{})
        menu[s][route]=row
    for choice in obj(open_pin(data['assignment']))['roots']:
        s=choice['seed']
        a,c=menu[s]['P0-actual'],menu[s]['same-menu alternative']
        assert a['reference']==c['reference'] and a['deck']==c['deck']
        bundle=obj(open_pin(a['reference']))
        assert bundle['ok'] and choice['slate']==digest(bundle['root'])
        for row,candidate in zip([a,c],bundle['root']['candidates'],strict=True):
            b=row['board'];assert candidate['endpoint']==b and row['deck']==bundle['root']['deck']
            expected={}
            for key,g in zip(choice['keys'],bundle['data']['observations'],strict=True):
                assert key==g['key']
                for item in g['results']:
                    if item['candidate']!=candidate['id']:continue
                    assert item['verified'] and item['proof'] and item['settlement']['cs'][0][1]==b
                    assert item['version'] in ARMS and (item['version'],key) not in expected
                    h,y=b['hp'],item['settlement']['hp']
                    expected[item['version'],key]=[h,y,h-y]
            assert len(expected)==len(row['targets'])==24
            for arm,key,*v in row['targets']:assert v==expected.pop((arm,key))
    assert len(menu)==64
    return menu

def endpoint_pairs(policy,partition='train'):
    """Yield only ordered public inputs and net loss [route, condition]. No TD links or raw keys."""
    if partition not in ('train','dev') or policy not in ARMS:raise ValueError('unknown pool')
    for s,menu in checked().items():
        if split(s)!=partition:continue
        rows=[menu['P0-actual'],menu['same-menu alternative']]
        points=[(v['board'],v['deck']) for v in rows]
        labels=[{k:loss for a,k,h,y,loss in v['targets'] if a==policy} for v in rows]
        keys=sorted(labels[0])
        assert len(keys)==8 and keys==sorted(labels[1])
        yield points,np.asarray([[v[k] for k in keys] for v in labels],dtype='float32')

def check():
    for arm in ARMS:
        for part,n in (('train',55),('dev',9)):
            z=list(endpoint_pairs(arm,part))
            assert len(z)==n and all(a.shape==(2,8) for _,a in z)
    return pin(LABELS)
if __name__=='__main__':print(check())
