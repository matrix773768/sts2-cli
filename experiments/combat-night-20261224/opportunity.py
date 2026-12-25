"""Freeze the survey of parent draw opportunities. One subsequent intervention per root.
No value lookup on the world or any of these evaluation keys is allowed in this roster."""
from nbase import *
def lock():
    out=[];seen=set()
    for tag in ['a1','ah1']:
        path=T/'roots'/tag
        roster=read(path/'roster.gz');h=read(path/'done.gz')
        assert read(path/'main/second.gz')['proof']==fh(path/'done.gz')
        for i,r in enumerate(roster):
            q=path/f'items/{i//128:04d}/{i}.gz'
            assert fh(q)==h['files'][str(i)][0]
            x=read(q)
            # Exclude original examples and any duplicate across deliberate strata.
            if tag=='a1'and i in (20,71,167,161,833,931):continue
            if x['force']is None:continue
            stamp=sig([r['master'],r['j'],x['force']])
            if stamp in seen:continue
            a=x['data']['P'];index=a['chosen']
            if index is None:continue
            selected=a['outcomes'][index]
            if selected[1]!='C':continue
            # Use the first direct card draw in parent admission order. If multiple
            # exist we do not get to see their outcomes before deciding.
            candidates=[(j,t)for j,t in enumerate(a['reveals']) if len(t[0])==1 and t[1]=='unknown_draw' and t[3]=='card']
            if not candidates:continue
            j,draw=candidates[0]
            assert draw[0][0]!=selected[0][0]
            seen.add(stamp)
            paths={'P':dict(path=selected[0],witness=dict(kind='C',origin='P',index=index,table='outcomes')),
                 'draw':dict(path=draw[0],witness=dict(kind='unknown_draw',origin='P',index=j,table='reveals',card=draw[4]))}
            out.append(dict(root=tag,i=i,row=r,force=x['force'],paths=paths,pub=x['pub']))
    key=T/'chance/frozen'
    d=put(key/'plans_draw.gz',out)
    print(len(out),Counter(x['root']for x in out),Counter(x['paths']['draw']['witness']['card']for x in out))
    put(key/'plans_draw.json',dict(version=1,at=now(),source=fh(Path(__file__)),studies=['a1','ah1'],
      observations=len(out),draws=32,protocol='P committed C vs first immediate unknown draw via card. Cross-fit halves, keys 0,2,... vs 1,3,..., ties retain P. Continuation P. Stratified challenge case series only.',
      plans=d,exclude='Deduplicate by master, fight and prior tape. Six earlier examples omitted from the regular panel; no result filter.'))
if __name__=='__main__':lock()
