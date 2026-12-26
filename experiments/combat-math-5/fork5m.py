from ctx5 import *
import rk5m,bound5m
def forks():
    rows=[]
    for j in range(8):
        x=read(Z5/f'pairs/{j}.gz')
        l,r=[x['runs'][k]['row'] for k in ('C1','K1')]
        if l['tape']==r['tape']:continue
        for a,b in zip(l['parts'],r['parts']):
            assert [a[k]for k in ('root','at','hp')]==[b[k]for k in ('root','at','hp')]
            if a['tries'][0]['path']!=b['tries'][0]['path']:break
        else:raise AssertionError()
        at=a['at'];assert l['tape'][:at]==r['tape'][:at]
        rows.append(dict(name=f'F{j}',i=x['pt']['i'],st=a['root'],hp=a['hp'],public=sha(raw([a['root'],a['hp']])),
            mask=l['mask'],at=at,inp=x['inp'],tape=l['tape'][:at],paths=[q['tries'][0]['path'] for q in (a,b)]))
    assert len(rows)<=4
    put5('forks.gz',rows)
    for r in rows:
        if r['mask']==4:rk5m.judge(r)
        else:bound5m.proof(r,16)
if __name__=='__main__':forks()
