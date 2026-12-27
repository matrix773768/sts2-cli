"""Disagreement ledger and independent-reference omission tables."""
from stats2 import *
def gaps():
    events=[];per=[];cases=[]
    for r,z in load_runs('L'):
        a=get(f"gaps/{r['rank']}.gz")
        tally=0
        ledger=defaultdict(list)
        for b in a['events']:
            price=a['cache'][b['key']]
            def diff(q):
                u,v=q['prices']
                assert len(u)==len(v)==77 and min(u[5:]+v[5:])>=0
                return mean(u[5:])-mean(v[5:])
            d1,d2=map(diff,price)
            d=(d1+d2)/2
            j=b['outer']
            step=unpack(z[j]['G']['steps'][b['pos']])
            q=dict(rank=r['rank'],room=r['room'],enemy=r['enemy'],index=j,phase=b['pos'],first=b['first'],
                before=b['before'],after=b['after'],cross=b['cross'],estimate=b['estimate'],d1=d1,d2=d2,value=d,
                muword=step['base'],mulen=step['blen'],mupaid=b['mu'],word=step['word'],length=step['length'],paid=b['paid'])
            ledger[j].append(q)
            events.append(q)
            tally+=d
        assert len(a['events'])==sum(bool(u[2]) for v in z for u in v['G']['steps'])
        per.append(dict(rank=r['rank'],room=r['room'],donor=r['donor'],distinct=len(a['cache']),n=len(a['events']),
                        predicted=sum(x['estimate'] for x in a['events'])/len(z),qsum=tally/len(z),
                        actual=mean(v['mu']['paid']-v['G']['paid'] for v in z)))
        for i,v in enumerate(z):
            mu,once,allg,t0=(v[k]['paid'] for k in ['mu','once','G','T'])
            cases.append(dict(rank=r['rank'],room=r['room'],enemy=r['enemy'],index=i,mu=mu,once=once,G=allg,T=t0,
                gain=mu-allg,change=once-allg,events=len(ledger[i]),d=sum(e['value'] for e in ledger[i]),
                first=sum(e['value'] for e in ledger[i] if e['first']),rest=sum(e['value'] for e in ledger[i] if not e['first'])))
    table('GAPS.csv',per)
    table('EVENTS.csv',events)
    table('CASES.csv',cases)
    audit=[];strata=[]
    for room in ['Normal','Weak']:
        v=[r for r in per if r['room']==room]
        audit.append(dict(room=room,n=len(v),events=sum(r['n'] for r in v),distinct=sum(r['distinct'] for r in v),
            estimated=interval([r['predicted'] for r in v]),reference=interval([r['qsum'] for r in v]),
            observed=interval([r['actual'] for r in v]),residual=interval([r['qsum']-r['actual'] for r in v])))
        for k,test in [('all',lambda x:True),('first',lambda x:x['first']),('later',lambda x:not x['first']),
            ('before_draw',lambda x:x['before']),('after_draw',lambda x:x['after']),('later_turn',lambda x:x['cross']>0)]:
            g=[r for r in events if r['room']==room and test(r)]
            if not g:continue
            strata.append(dict(room=room,layer=k,n=len(g),predict=mean(r['estimate'] for r in g),
                one_step=mean(r['value'] for r in g),positive=sum(r['value']>1e-7 for r in g),
                neutral=sum(abs(r['value'])<1e-7 for r in g),negative=sum(r['value']< -1e-7 for r in g),
                confirmed_negative=sum(r['d1']<0 and r['d2']<0 for r in g),sum_per_battle=sum(r['value'] for r in g)/len(v)/8))
    table('LAYERS.csv',strata)
    save(DOC/'ADJUST.json',audit)
    print(audit)
def menus():
    rows=[]
    for r,z in load_runs('screen'):
        rank=r['rank']
        batches={'initial':get(f'menu/{rank}.gz'),**get(f'internal/{rank}.gz')}
        for name,v in batches.items():
            a=v['prices']
            n=len(a['G']['A'])
            assert n>=2 and not any(result['D'][0][-1] for result in a.values())
            winner=a['E2']['D'][0][2]
            ref=np.array([[x[5:] for x in obj['prices']] for obj in v['refs']],float)
            assert ref.shape==(2,n,72) and ref.min()>=0
            xx=ref.mean(2)
            q=xx.mean(0)
            for arm in ('old','G','T'):
                z0=[x[-1] for x in a[arm]['A']]
                order=sorted(range(n),key=lambda j:(z0[j],j))
                for k in (2,4,8):
                    pool=sorted(order[:k])
                    j=min(pool,key=lambda i:a['E2']['A'][i][-1])
                    if k==4 and arm!='old':
                        assert a[arm+'4']['D'][0][2]==j
                    # Independent split chooses the minimum, opposite split scores it.
                    cross=mean(float(xx[1-u][pool[xx[u,pool].argmin()]]-xx[1-u][xx[u].argmin()]) for u in range(2))
                    loss=float(q[pool].min()-q.min())
                    rows.append(dict(rank=rank,room=r['room'],kind='start' if name=='initial' else 'later',index=v.get('tail',0),
                        pos=v.get('step',0),n=n,arm=arm,k=k,retained=len(pool),same=int(j==winner),full=winner,
                        choice=j,fullrank=order.index(winner)+1,best=int(loss<1e-7),near=int(loss<=.25000001),miss=loss,
                        cross=cross,wall=a[arm]['ns']/1e6,complete_ms=a['E2']['ns']/1e6,
                        restricted_ms=a[arm+'4']['ns']/1e6 if k==4 and arm!='old' else ''))
    table('MENUS.csv',rows)
    summary=[]
    for room in ['Normal','Weak']:
        for kind in ['start','later']:
            for arm in ['old','G','T']:
                for k in (2,4,8):
                    for group in ('all','filtered','short'):
                        v=[r for r in rows if r['room']==room and r['kind']==kind and r['arm']==arm and r['k']==k and
                           (group=='all' or (group=='filtered')==(r['n']>k))]
                        if not v:continue
                        summary.append(dict(room=room,kind=kind,arm=arm,k=k,group=group,n=len(v),
                            roots=len(set(x['rank'] for x in v)),same=sum(x['same'] for x in v),near=sum(x['near'] for x in v),
                            best=sum(x['best'] for x in v),omission=mean(x['miss'] for x in v),max=max(x['miss'] for x in v),
                            over1=mean(int(x['miss']>1.00000001) for x in v),cross=mean(x['cross'] for x in v),
                            full_ms=mean(x['complete_ms'] for x in v),top_ms=mean(x['restricted_ms'] for x in v) if k==4 and arm!='old' else ''))
    table('TOPK.csv',summary)
    print(len(rows),len(summary))
if __name__=='__main__':(menus if sys.argv[1]=='menus' else gaps)()
