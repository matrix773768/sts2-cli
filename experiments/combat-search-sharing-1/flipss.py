"""Diagnose all five winner reversals. Do not pool into the registered study."""
from strongss import *
from statistics import mean,stdev
from math import sqrt
import csv
def plan():
    first=[v for v in csv.DictReader((DOC/'FIRST_COMMIT.csv').read_text('utf8').splitlines())if int(v['winner'])]
    assert len(first)==5 and sum(int(v['winner'])for v in first)==3
    allpos={(r['id'],r['idx']):r for r in sample('held',all_steps=True)}
    rows=[]
    for v in first:
        k=v['id'];r=allpos[k,int(v['index'])]
        h=get(f'native/held/{k}.gz')
        a,b=[h['runs'][m]['result']for m in ('same','sibling')]
        i=r['at']
        assert i==int(v['action'])and get(f'base/{k}.gz')['result']['tape'][:i]==a['tape'][:i]==b['tape'][:i]
        assert a['won']!=b['won'] and a['rows'][i]['s']['j']==int(v['old']) and b['rows'][i]['s']['j']==int(v['new'])
        acts=[q[0]for q in a['rows'][i]['s']['menu']]
        assert acts==[q[0]for q in b['rows'][i]['s']['menu']]
        ix=[int(v['old']),int(v['new'])]
        for result,j in zip((a,b),ix):
            assert result['tape'][i:i+len(acts[j])]==acts[j]
        rows.append(dict(r=r,ids=ix,menu=acts,winner=int(v['winner']),actual=int(v['hp'])))
    assert all(read(f)['domain']!=81 for f in (OUT/'cont').glob('*/plan.json'))
    register_rows(rows,'flips',81,'same,sibling','held')
def run(lane,total):
    check()
    plan=get('cont/flips/plan.json')
    with conf(),closing(Client('judge1'))as host:
        inputs=[query(t['r'])for t in plan['rows']]
        for i in range(int(lane),36,int(total)):
            for req0,t in zip(inputs,plan['rows']):
                k=t['r']['key']
                f=f'cont/flips/full/{k}-{i:02}.gz'
                if (OUT/f).exists():continue
                if remaining()<=445:
                    info('stop',i,k,remaining());return
                guard()
                sample0=host.wide(req0,cont_ss=t['ids'],step_d=t['r']['idx'],serial_ss=t['base']+(i<<12),
                          roll_ss=False,n_ss=1,diff_ss=i==0)
                assert sample0['menu']==t['menu'] and sample0['ids']==t['ids']
                assert all(x[0]is not None and x[4]<4096 for x in sample0['runs'][0])
                save(f,orjson.dumps(sample0))
            if i%9==0:info('flips',i+1,remaining())
def verify_all():
    f=OUT/'cont/flips/plan.json'
    plan=read(f)
    assert plan['domain']==81
    n=0
    for i in range(36):
        if not all((OUT/('cont/flips/full/'+e['r']['key']+f'-{i:02}.gz')).exists()for e in plan['rows']):break
        n+=1
    n=n//3*3
    assert n>=3
    out=[];checks=0
    for j,t in enumerate(plan['rows']):
        r=t['r'];k=r['key'];a,b=t['ids']
        assert t['base']==(0xdf<<56)+(81<<44)+(j<<28)
        changes=[];rescued=lost=0;hp=0
        for i in range(n):
            z=get('cont/flips/full/'+k+f'-{i:02}.gz')
            assert z['menu']==t['menu']and z['ids']==t['ids']and z['start']==t['base']+(i<<12)and not z['roll']
            first,second=z['runs'][0]
            if i==0:
                assert z['checks']==first[2]+second[2]
                assert first[8][0][0]==t['menu'][a]and second[8][0][0]==t['menu'][b]
                checks+=z['checks']
            x,y=first[0],second[0]
            changes.append(u(y)-u(x))
            hp+=y-x;rescued+=int(x==0<y);lost+=int(y==0<x)
        assert sum(changes)==hp+48*(rescued-lost)
        out.append(dict(key=k,turn=r['turn'],winner=t['winner'],actual=t['actual'],old=a,new=b,
                        n=n,mean=round(mean(changes),6),se=round(stdev(changes)/sqrt(n),6),
                        hp=round(hp/n,6),rescued=rescued,lost=lost))
    export('REVERSALS.csv',out)
    for v in out:info(v)
    info('verified',save('verify/flips.json',dict(completed=n,checked=checks,plan=digest(f),
         amount=10*n,all_files=len(list((OUT/'cont/flips/full').glob('*.gz'))),results=digest(DOC/'REVERSALS.csv'))))
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='plan':plan()
    if op=='play':lanes(3,'lane')
    if op=='lane':run(*args)
    if op=='verify':verify_all()
