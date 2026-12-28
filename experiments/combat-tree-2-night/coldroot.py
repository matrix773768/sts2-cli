"""Produce bounded public dumps from the sealed strategy, never from an evaluation stream."""
from transfer2 import *
from contextlib import ExitStack
def take(label,k,tag,r,cfg,original=None,folder="raw"):
    f=f'cold/{folder}/{label}-{k}.gz'
    if (OUT/f).is_file():return
    guard()
    hand={key:r[key]for key in ['code','state']}
    with service(tag)as h:
        plain=quote2(h,hand,cfg)
        assert len(plain['F'])<80 and plain['I'][0][4]<90000
        full=quote2(h,hand,cfg,239)
        assert full['F'][:len(plain['F'])]==plain['F'] and full['M']==plain['M']
        for s in ('D','I'):
            sel=(lambda v:v[:10]+v[16:])if s=='D'else(lambda v:v[1:2]+v[4:])
            assert sel(full[s][0])==sel(plain[s][0])
        if original is not None:
            assert plain['F']==original
        assert len(full['P'])==len(full['N'])
        print(label,k,len(full['N']),len(full.get('O',[])),len(full['K']),len(full['U']),flush=True)
        save(f,dict(label=label,key=k,build=tag,executable=pin(executable(tag)),header=hand,
             cfg=asdict(cfg),reference=original is not None,data=full))
def earlier():
    for k in ('5777','30210','4658','21450','163'):
        take('dev',k,'v32',oldrows()[k],limb(13,g=9))
    for k in ('4','17970','31066'):
        r,=[r for r in roots()if r['rank']==k]
        take('old',k,'v32',r,limb(58),get('crosscheck/'+k+'.gz')['prices']['E58']['F'])
def later():
    selected=set()
    for key in get('north/lock.json')['keys']:
        if key in get('north/lock.json')['quarantine']:continue
        v=get('north/'+key+'-Tree.gz')
        if not v['ok']:continue
        g=v['initial'];enemy=g['code'][0]
        if enemy in selected:continue
        selected.add(enemy)
        take('new',key,'v35',g,Setup(**v['cfg']),v['calls'][0]['offers'])
if __name__=='__main__':globals()[sys.argv[1]]()
