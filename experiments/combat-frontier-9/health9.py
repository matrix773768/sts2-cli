"""Read the resource and access evidence after the last native jobs."""
from f9 import *
def check():
    verify('FINAL')
    assert get(W/'bin/trace.json')['exe']==digest(W/'bin/trace.exe')
    for k in ('FIRST','REVERSE','CONTROL','permutation'):
        assert not get(H/f'{k}.json')['identity']['denied']
    readings=[get(p) for p in (H/'clock').glob('*.json')]
    assert all(x['ac']==1 and x['free']>72e9 and x['ram']>3.5e9 for x in readings)
    r=dict(observed=len(readings),begin=get(D/'BASE.json')['plan']['first'],end=guard(),
        minFree=min(x['free']for x in readings),minRam=min(x['ram']for x in readings),ac=True,passes=[])
    for label in ('forward','backward'):
        folder=H/'matches'/label
        diary=get(folder/'order.json')
        assert not get(folder/'E.json')['identity']['denied']
        r['passes'].append(dict(name=label,count=len(diary['order']),total=diary['total']/1e9,
             online=diary['online']/1e9,cold={a['side']:a['elapsed']/1e9 for a in diary['headers']}))
    z=get(D/'TAMPER.json');assert z['edits']>0 and z['rejected']['action']>0
    matches=rows(D/'FIGHTS.csv')
    assert len(matches)==924
    for k in ('P','T','Plan','Joint'):
        def arms(source):
            return {v['id']:[v[t] for t in ('hp','paid','potions','discard','win')]for v in source if v['method']==k}
        assert arms(matches)==arms(rows(V/'FIGHTS.csv'))
    assert sum(get(H/f'review{i}.json')['stats']['submitted'] for i in range(2))==924
    assert not (H/'failures').exists()
    print(r);log(D/'HEALTH.json',r)
if __name__=='__main__':check()
