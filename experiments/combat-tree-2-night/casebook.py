"""Published steps, complete conditional masses and observed re-decisions. Historical DEV only."""
from contrast2 import *
from fractions import Fraction
from fruit import asprob
from crown import limb

DEMONSTRATE='163 21450 4658 17986 27010 22074 3714 30210'.split()
def text(word,n):
    return ' '.join(map(str,word.to_bytes(n,'little')))
def trajectory(x,a,rep=0):
    tasks=get(f'contrasts/schedule/{x}.json')
    t,=[t for t in tasks if [a,'Live'] in t['labels']]
    k=rep//16*16
    c=get(f"contrasts/labels/{x}-{t['a']}-{t['side']}-{k}.gz")
    events=[dict(zip(EV,r,strict=True))for r in c['E']if r[0]==rep-k]
    assert len(events)==c['B'][rep-k][4]
    assert sum(z['paid']for z in events)==c['B'][rep-k][1]
    return c['conditions'][rep-k],events
def one(h,r,a):
    x=r['rank'];q=quote2(h,r,candidates()[a],35)
    pre=get(f'contrasts/quotes/{x}-{a}.gz')
    assert all(pre[k]==q[k]for k in ('D','F','M')if k!='D')
    assert all(u==q['U'][j]for j,u in pre['track'])
    assert len(q['U'])==pre['entries']
    d=decode(q);assert d['word']==decode(pre)['word']
    return q
def play(label='stories'):
    spec=get('contrasts/spec.json')
    assert spec['tag']=='v14'
    keep(label+'/lock.json',dict(inputs=pin(OUT/'contrasts/spec.json'),base=pin(executable('v14')),list=DEMONSTRATE))
    with service('v14')as h:
        for r in rootset(DEMONSTRATE):
            x=r['rank']
            for a in ('Base','Deep'):
                name=f'{label}/{x}-{a}.gz'
                if (OUT/name).exists():continue
                q=one(h,r,a)
                print(x,a,len(q.get('O',[])),len(q['U']),decode(q)['j'],flush=True)
                save(name,q)
def details(input='stories',title='STORIES'):
    focus=[];masses=[];edits=[];decisions=[]
    spec=get('contrasts/spec.json')
    for r in rootset(DEMONSTRATE):
        x=r['rank']
        for a in ('Base','Deep'):
            head=dict(rank=x,arm=a)
            v=get(f'{input}/{x}-{a}.gz')
            moves=v['F'];d=decode(v);best=d['j']
            second=min((f for f in moves if f[1]!=best),key=lambda f:f[-1])[1]
            keys=[best,second]
            events=v['U']
            before=events[0]
            for j,t in enumerate(events):
                if j and t[6]==before[6]and j<len(events)-1:
                    before=t;continue
                src=t[6]
                edits.append(dict(head,index=j,action=t[0],parent=t[1],slot=t[2],member=t[3],cost=t[4],old=before[6],new=src,
                     old_before=before[8]/1e9,old_after=t[10+before[6]]/1e9,new_before=before[10+src]/1e9 if len(before)>10+src else '',
                     new_after=t[8]/1e9,margin=t[9]/1e9,rival=t[7]))
                before=t
            for f in moves:
                j=f[1];kids=[y for y in v.get('O',[])if y[:2]==[0,j]]
                final=f[-1]/1e9
                role='chosen'if j==best else 'rival'if j==second else 'other'
                direct=f[8]/1e9;initial=direct;shift=0;groups=0
                if kids:
                    assert f[9]==1 and abs(sum(asprob(y)for y in kids)-1)<1e-8
                    initial=f[4]+sum(asprob(y)*(y[5]+y[13])/1e9 for y in kids)
                    shift=sum(asprob(y)*(y[14]-y[13])/1e9 for y in kids)
                    assert abs(initial+shift-final)<1e-7
                    groups=sum(asprob(y)for y in kids if y[2]==-2)
                    for y in kids:
                        p=asprob(y);frac=Fraction(p).limit_denominator(10000000)
                        masses.append(dict(head,j=j,role=role,member=y[10],public=y[3],id=y[11],estimator=y[12],
                            route='terminal' if y[2]==-1 else 'group'if y[2]==-2 else 'explicit',
                            child=y[2],p=p,rational_hint=str(frac),via=y[5]/1e9,init=y[13]/1e9,final=y[14]/1e9,shift=p*(y[14]-y[13])/1e9))
                else:assert f[9]!=1 and abs(final-direct)<1e-8
                focus.append(dict(head,j=j,role=role,code=text(f[2],f[3]),commit=text(d['word'],d['length'])if j==best else '',
                    fee=f[4],draw=f[5],turn=f[6],kind=f[9],direct=direct,initial=initial,shift=shift,value=final,
                    outcomes=len(kids),unopened=groups,retained_margin=final-moves[best][-1]/1e9))
            for sample in range(64):
                salt,steps=trajectory(x,a,sample)
                assert salt==number(spec['stream'],r['key'],sample)
                for q in steps:
                    decisions.append(dict(head,condition=sample,step=q['tick'],state=q['state'],real=text(q['path'],q['length']),
                        paid=q['paid'],quote=q['price']/1e9,proposal=text(q['proposed'],q['size'])if q['size']else '',
                        expected=q['quote']/1e9 if q['quote']>=0 else '',mass=q['mass']/1e12,same_end=q['endpoint'],next=q['next']))
            print(x,a,best,second,len([t for t in edits if t['rank']==x and t['arm']==a]))
    table(title+'.csv',focus);table(title+'-CHANGES.csv',edits)
    for name,data in [('OUTCOMES',masses),('PLAY',decisions)]:
        save(input+'/'+name.lower()+'.gz',data)
        if name=='OUTCOMES':
            sample=[r for r in data if r['rank']in ['163','21450'] and r['role']!='other']
        else:sample=[r for r in data if r['condition']==0]
        table(title+'-'+name+'.csv',sample)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
