"""Evaluate commitments on fresh conditional tickets after all selection has finished."""
from lock import *
def cost(row):
    return row[0]+3*row[1]+12*row[2]+155*int(not row[3])
def line(desc):return ' '.join(desc[0])
def extract(r):
    x=get('held/'+r['key']+'.gz')['arms']
    a=x['archive']['s']['prices'];b=x['suffix']['s']['prices']
    assert a==x['shared']['s']['prices']
    for arm in ('archive','fast','deep','suffix'):
        assert [p[:2]for p in a]==[p[:2]for p in x[arm]['s']['prices'][:len(a)]]
    return x,len(a),[p[0]for p in b]
def run():
    seal=locked();n=96
    with closing(Host('price'))as h:
        for i,(r,q) in enumerate(roots('confirm')):
            k='ticket/'+r['key']+'.gz'
            if (OUT/k).exists():assert get(k)['lock']==seal;continue
            arms,m,seq=extract(r)
            opts=dict(q,reprice=seq,n=n,tickets=147731+i*107)
            x=h.ask(**opts)
            if 'gap'not in x:
                assert len(x['items'])==len(seq)
                if i%12==0:
                    y=h.ask(**dict(opts,n=3,audit_salt=712516))
                    assert [[d,z[:3]]for d,z in x['items']]==y['items']
            x.update(lock=seal,n=n,tickets=opts['tickets'],m=m)
            save(k,orjson.dumps(x))
            if (i+1)%12==0 or 'gap'in x:info('continuations',i+1,x.get('gap'))
def read_all():
    seal=locked();rows=[];groups=[];extra=[];fail=[];routes=0;edges=0
    for r,_ in roots('confirm'):
        x=get('ticket/'+r['key']+'.gz');assert x['lock']==seal
        meta=dict(key=r['key'],stage=r['stage'],cell=r['cell'],donor=r['donor'])
        if 'gap'in x:fail.append(dict(**meta,error=x['gap']));continue
        arms,m,seq=extract(r)
        menu=x['items'];assert len(menu)==len(seq)
        totals=[];values=[]
        for j,(label,a)in enumerate(menu):
            z=[cost(row)for row in a];v=mean(z)
            assert len(z)==96
            routes+=len(a);edges+=sum(row[4]for row in a)
            values.append(z)
            totals.append(dict(**meta,j=j,extra=int(j>=m),seq='.'.join(map(str,seq[j])),path=line(label),gate=label[1],n=len(z),score=v,
                paid=mean(row[0]for row in a),drink=mean(row[1]for row in a),discard=mean(row[2]for row in a),
                deaths=sum(not row[3]for row in a),half1=mean(z[:48]),half2=mean(z[48:])))
            if j>=m:
                # Same first action, different endpoint. Report a conservative resource test apart from identity.
                k=min((u for u in range(m)if seq[u][0]==seq[j][0]),key=lambda t:arms['archive']['s']['prices'][t][1])
                old=menu[k][0]
                extra.append(dict(**meta,j=j,k=k,base=line(old),other=line(label),state_old=orjson.dumps(old[2:9]).decode(),
                    state_new=orjson.dumps(label[2:9]).decode(),diff=int(label[2:9]!=old[2:9]),improvement=totals[k]['score']-v,
                    selected=int(j==arms['suffix']['s']['win'])))
        rows+=totals
        def score(i):return totals[i]['score']
        def cv(lo,hi,width):
            best=min(range(width),key=lambda i:totals[i][lo])
            return totals[best][hi]
        a=arms['archive']['s']['win']
        for arm in ('archive','fast','deep','suffix'):
            s=arms[arm]['s'];j=s['win'];width=len(s['prices'])
            regret=score(j)-min(map(score,range(width)))
            model=(cv('half1','half2',width)+cv('half2','half1',width))/2
            diff=[b-c for b,c in zip(values[a],values[j])]
            std=(sum((d-mean(diff))**2 for d in diff)/95/96)**.5
            groups.append(dict(**meta,arm=arm,j=j,initial=s['first'],selected=totals[j]['path'],price=score(j),static=s['prices'][j][1],
                returned=s['prices'][j][2],regret=regret,cv_gap=score(j)-model,change=int(j!=a),first=int(seq[a][0]!=seq[j][0]),
                saved=mean(diff),se=std,paid_saved=totals[a]['paid']-totals[j]['paid'],lives=totals[a]['deaths']-totals[j]['deaths'],
                potion_saved=totals[a]['drink']-totals[j]['drink'],cv_ref=model))
    export('PRICES.csv',rows);export('CHOICE.csv',groups)
    if extra:export('SUFFIX.csv',extra)
    if fail:export('UNRESOLVED.csv',fail)
    info('repriced',len(rows),routes,edges,'extra',len(extra),'unresolved',len(fail))
if __name__=='__main__':
    if sys.argv[1]=='read':read_all()
    else:run()
