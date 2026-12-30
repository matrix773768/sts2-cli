"""After the lock. Explain all win reversals, worst losses and the slowest primary run."""
from fightro import *
from reviewro import audit
import lockro
def differences(out):
    u=out['runs']
    n=out['r']['id'];items=[]
    for m,base_name in [('target','rank0'),('target','order'),('target','B0'),('G','rank0'),('G8','rank0'),('same','rank0'),('B0','rank0')]:
        a,b=[u[t]['result']for t in (m,base_name)]
        p=next((i for i,(x,y)in enumerate(zip(a['tape'],b['tape']))if x!=y),None)
        if p is None:assert a['tape']==b['tape']and a['settled']==b['settled'];continue
        x,y=a['rows'][p],b['rows'][p]
        assert (x['t'],x['hp'],x['k'])==(y['t'],y['hp'],y['k'])
        def move(row):
            kind=(row['card']or {}).get('kind','')
            return (kind+' '+row['op']).strip()
        def decision(z):
            i=max(k for k in range(p+1)if z['rows'][k]['s'])
            s=z['rows'][i]['s'];d=s.get('detail',{})
            return i,s['j'],d.get('at',0),s['menu'][s['j']][0]
        (i,slot,at,seq),(j,other,b_at,seq0)=map(decision,(a,b))
        items.append(dict(id=n,enc=out['enc'],method=m,ref=base_name,hp=a['settled'],prior=b['settled'],
               ms=u[m]['ns']*1e-6,base_ms=u[base_name]['ns']*1e-6,step=p,turn=x['t'],health=x['hp'],start=i,oldstart=j,
               act=move(x),old=move(y),plan=seq,previous=seq0,slot=slot,other=other,at=at,old_at=b_at))
    return items
def cross(lane,total):
    lock=lockro.locked('arc')
    ids=['w1392Boss','w1362Boss','w1611Boss','w1351Elite','w1062Boss','w1662Elite','w1671Boss']
    with ExitStack()as ctx:
        verify=ctx.enter_context(closing(api.pv.Verify()))
        probe=ctx.enter_context(closing(api.pv.g.Probe('g3')))
        hosts={m:ctx.enter_context(closing(Client('arc')))for m in ['target','rank0','order']}
        for i,id_ in enumerate(ids):
            if i%int(total)!=int(lane):continue
            out=f'cross/{id_}.gz'
            if (OUT/out).exists():continue
            a=get(f'native/live/{id_}.gz')
            r=a['r'];root=api.pv.from_p2(probe,'dev',(r['i'],r['j']))
            names=['target','order'if id_=='w1671Boss'else 'rank0']
            runs=[]
            for start in names:
                raw_=a['runs'][start]['result']
                cut=len(raw_['rows'][0]['s']['menu'][raw_['rows'][0]['s']['j']][0])
                assert raw_['rows'][cut]['s']
                for end in names:
                    z=req(r);z['prefix']+=raw_['tape'][:cut]
                    with environment(**lock['methods'][end]):
                        y=hosts[end].wide(z,step_d=1)
                    assert 'gap'not in y,str(y.get('gap'))
                    rows=raw_['rows'][:cut]+y['rows']
                    y.update(arm='H',backend='extended',tape=raw_['tape'][:cut]+y['tape'],entry=raw_['entry'],rows=rows,settled=y['hp'],
                        paid=y['paid']+sum(raw_['fees'][:cut]),
                        drinks=y['drinks']+sum('DrinkPotion'in t['op']for t in rows[:cut]),
                        discards=y['discards']+sum('DiscardPotion'in t['op']for t in rows[:cut]))
                    if start==end:assert raw_['tape']==y['tape']
                    verify.independent(root,y)
                    assert cold.physical_replay(probe,req(r),y)==root['frame']
                    for j,w in enumerate(rows):
                        if w['s']:audit(w['s'],lock['methods'][start if j==0 else end],Counter())
                    runs.append(dict(first=start,tail=end,cut=cut,result=y))
            info(id_,[y['result']['settled']for y in runs])
            save(out,orjson.dumps(dict(r=r,runs=runs)))
def summarize():
    table=[];paths=[]
    for r in entries('retest'):
        key=r['id']
        paths+=differences(get('native/live/'+key+'.gz'))
        if (OUT/f'cross/{key}.gz').exists():
            for y in get(f'cross/{key}.gz')['runs']:
                z=y['result'];table.append(dict(id=key,start=y['first'],tail=y['tail'],cut=y['cut'],hp=z['settled'],
                   win=z['won'],paid=z['paid'],pot=z['drink'],steps=len(z['tape'])))
    assert len(table)==28
    export('CROSS.csv',table);export('DIVERGENCE.csv',paths)
if __name__=='__main__':
    if sys.argv[1]=='run':lanes(3,'work')
    elif sys.argv[1]=='work':cross(*sys.argv[2:])
    else:summarize()
