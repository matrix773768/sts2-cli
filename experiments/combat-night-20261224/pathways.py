"""Enumerate all rescues, displacement, missing wins and score improvements in two development queues.
Repeated conditions are paired by complete path. This is a discrepancy study, never a random combat panel."""
from nbase import *
from ncp import csvtext
import statistics as st
def lock():
    from nchance import planned
    p=T/'roots/learn1';v=read(p/'main/second.gz')
    assert v['proof']==fh(p/'done.gz')and v['rows']==fh(p/'main/roots.gz')
    all_rows=read(p/'main/roots.gz');d=read(p/'done.gz');roster=read(p/'roster.gz')
    points=[];c=Counter();total=0
    for i,row in enumerate(roster):
        fields={}
        for arm in ('N192m10','N192m17'):
            t=all_rows[arm][i]
            assert t['id']==i and t['world']==row['master']
            fields[arm]=[k for k in ('lost','found','gain_win','lose_win','drop_p_win','new_better')if t[k]]
        if not any(fields.values()):continue
        f=p/'items'/f'{i//128:04d}'/f'{i}.gz'
        assert fh(f)==d['files'][str(i)][0]
        q=read(f);a=q['data'];paths={}
        for arm in ['P','W',*fields]:
            u=a[arm];tape=planned(u)
            if u['chosen']is None:
                witness=dict(kind='single',origin=arm,table='lead')
                assert tape==[u['lead']]
            else:
                h=u['outcomes'][u['chosen']]
                witness=dict(kind=h[1],origin=arm,table='outcomes',index=u['chosen'],score=h[2],hp=h[3])
                assert tape==h[0]
            paths[arm]=dict(path=tape,witness=witness)
        total+=len({tuple(x['path'])for x in paths.values()})
        points.append(dict(root='learn1',i=i,row=row,pub=q['pub'],force=q['force'],paths=paths,groups=fields))
        c.update(k+'-'+j for k,v in fields.items()for j in v)
    dest=T/'chance/frozen/plans_side'
    put(dest.with_suffix('.json'),dict(program=fh(Path(__file__)),source=fh(p/'done.gz'),roster=put(dest.with_suffix('.gz'),points),
        count=len(points),units=total,conditions=48,slices=c))
    print(c,len(points),total*48)
def readcase(label):
    import chancecheck
    chancecheck.adddraw=lambda *args:None
    chancecheck.readall(label)
    p=T/'chance'/label
    q=read(p/'spec.gz');records=read(p/'records.gz')
    lock=read(p.parent/'frozen/plans_side.json')
    assert q['n']==lock['conditions']and q['roots']==read(p.parent/'frozen/plans_side.gz')
    assert read(p/'verified.json')['phys']==lock['units']*q['n']
    items=[];table=defaultdict(list)
    for x in q['roots']:
        i=x['i'];part='learn1/'+str(i)+'/'
        for arm,groups in x['groups'].items():
            a,b,w=[records[part+k]for k in ('P',arm,'W')]
            for g in groups:
                gain=[y['loss']-z['loss']for y,z in zip(a,b,strict=True)]
                row=dict(arm=arm,group=g,root=i,donor=x['row']['master'],enc=x['row']['enc'],cell=x['row']['cell'],
                    P=x['paths']['P']['path'],N=x['paths'][arm]['path'],W=x['paths']['W']['path'],count=len(b),
                    same=int(x['paths'][arm]['path']==x['paths']['W']['path']),
                    hp=st.mean(gain),p_loss=st.mean(y['loss']for y in a),n_loss=st.mean(z['loss']for z in b),
                    w_loss=st.mean(z['loss']for z in w),plus=sum(v>0 for v in gain),minus=sum(v<0 for v in gain),
                    rescued=sum(not y['win'] and z['win']for y,z in zip(a,b)),dropped=sum(y['win']and not z['win']for y,z in zip(a,b)),
                    drink=st.mean(y['resource']-z['resource']for y,z in zip(a,b)),
                    now=st.mean(y['now']-z['now']for y,z in zip(a,b)),nxt=st.mean(y['next']-z['next']for y,z in zip(a,b)),
                    wait=st.mean(y['physical']-z['physical']for y,z in zip(a,b)))
                assert abs(row['p_loss']-row['n_loss']-row['hp'])<1e-12
                items.append(row);table[arm,g].append(row)
    put(p/'items.csv',csvtext(items))
    output=[]
    for (name,g),v in sorted(table.items()):
        x=dict(name=name,group=g,n=len(v),masters=len({t['donor']for t in v}),
              **{k:st.mean(t[k]for t in v) for k in ('hp','p_loss','n_loss','w_loss','drink','now','nxt')},
              **{k:sum(t[k]for t in v)for k in ('same','rescued','dropped','plus','minus')})
        x.update(pos=sum(t['hp']>0 for t in v),neg=sum(t['hp']<0 for t in v))
        output.append(x)
        print(name,g,len(v),x['same'],round(x['hp'],3),x['pos'],x['neg'])
    put(p/'slices.csv',csvtext(output))
if __name__=='__main__':
    if len(sys.argv)==1:lock()
    else:readcase(*sys.argv[1:])
