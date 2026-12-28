"""Describe overlap, first divergences and within-slate re-ranking. No new decisions."""
from repair3 import *
from statistics import mean
def summarize():
    check()
    out=[];fixed=[]
    for s in tab('FROZEN.csv'):
        if s['group']=='weak':continue
        x=get(stored(s['group'],int(s['index'])))
        m=x['book'];b=x['B']
        fields={k:s[k]for k in ('group','index','world','entry','enemy')}
        t=dict(**fields,B_closed=int(b['complete']),n=len(m))
        expand={}
        for a in 'EM':
            v=x['alloc'+a]
            top=[min(v,key=lambda r:r[k])[0]for k in range(4,8)]
            assert top[1]==x[a]['ix']
            expand[a]={w[0]for w in v[:len(m)]if w[11]>0}
            t.update({a+'_'+k:z for k,z in dict(extra=len(v)-len(m),extra_pick=int(top[1]>=len(m)),
                prior=top[0],post=top[1],cross_prior=top[2],cross_post=top[3],tie=sum(y[5]==v[top[1]][5]for y in v),
                cross_tie=sum(y[7]==v[top[3]][7]for y in v),opened=sum(y[8]>0 for y in v),more=sum(y[11]>0 for y in v),
                restricted=min(v[:len(m)],key=lambda y:y[5])[0]).items()})
        t.update(extra_pool_diff=int([y[1:3]for y in x['allocE']]!=[y[1:3]for y in x['allocM']]),
            expanded_diff=len(expand['E']^expand['M']),both=len(expand['E']&expand['M']))
        if b['complete']:
            for j,a in enumerate(['C','U','u']):
                t[a]=b['ix'][j]
                t[a+'_tie']=b['score'][j].count(max(b['score'][j]))
        fixed.append(t)
    for s in tab('SWITCH.csv'):
        if s['group']=='weak' or s['via']=='same':continue
        i=int(s['div'])
        d=merged(s['group'],int(s['index']),int(s['ticket']))['results']
        a,b=[d[k]['decisions'][i]for k in 'EB']
        assert a['at']==b['at'] and d['E']['tape'][:a['at']]==d['B']['tape'][:b['at']]
        z={k:s[k]for k in ['group','index','ticket','world','enemy','turn','gain','drinks','pure','via']}
        z.update(E=' '.join(map(str,a['path'])),B=' '.join(map(str,b['path'])),e_idx=a['ix'])
        if b['complete']:
            elist=[unpackword(w[2],w[3])for w in a['F']]
            blist=[w['path']for w in b['menu']]
            assert elist[:len(blist)]==blist
            j=b['ix'][0]
            z.update(shared=int(a['ix']<len(blist)),size=len(blist),e_size=len(elist),b_idx=j,
                     eb_paid=a['F'][j][-1]/1e9,ee_paid=a['F'][a['ix']][-1]/1e9,
                     bb_hp=b['score'][0][j],be_hp=b['score'][0][a['ix']]if a['ix']<len(blist)else None,
                     c_any=int(b['rows']>0),other_actions=b['count'].get('reselect',0))
        out.append(z)
    table('DIVERGENCE.csv',out);table('OVERLAP.csv',fixed)
    for a in 'EM':
        print(a,[sum(z[a+'_'+k]for z in fixed)for k in ('extra','extra_pick','opened','more')],
              [sum(z[a+'_'+k]!=z[a+'_post']for z in fixed)for k in ('prior','cross_post')],
              [sum(z[a+'_'+k]>1 for z in fixed)for k in ('tie','cross_tie')])
    print('expanded',sum(z['expanded_diff']>0 for z in fixed),sum(z['expanded_diff'] for z in fixed),sum(z['both']for z in fixed))
    for a in [0,1,None]:
        z=[r for r in out if r.get('shared')==a]
        print('overlap',a,len(z),sum(int(q['gain'])for q in z),sum(q.get('c_any',0)for q in z))
        if a==1:
            for lo,hi in [(0,.25),(.25,1),(1,1e6)]:
                v=[q for q in z if lo<=q['bb_hp']-q['be_hp']<hi]
                print(lo,hi,len(v),sum(int(q['gain'])for q in v),sum(int(q['gain'])<0 for q in v))
    print('no bottle change',sum(q['drinks']=='0' for q in out),sum(int(q['gain'])for q in out if q['drinks']=='0'))
    assert len(out)==229 and len(fixed)==96
if __name__=='__main__':summarize()
