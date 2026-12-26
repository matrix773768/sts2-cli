"""Raw fatality and outlier analysis. One paired developer illustration only."""
from trial import *
from gap5 import select
def events(lab,r,what,s,key):
    n=r['n'];v=lab(seed=n,init=True,actions=r['tape'])
    assert sha(raw(v))==r['digest']
    c=Counter();g,l,h=replay(n,v,c)
    assert l==r['loss']
    parts=r.get('parts')or r.get('record',{}).get('parts',[])
    for j,(off,state,act,pay)in enumerate(h):
        b=v[off]['board'];g,hand,bag,e,d=state
        actual=sum(max(0,p-u) for z in v[off+1:off+1+len(act)]for p,u in z['paid'])
        p=parts[j]if parts else {}
        yield dict(case=what,master=s,i=r['i'],a=r['a'],n=n,arm=key,loss=l,death=c['death'],step=off,turn=b['turn'],hp=b['hp'],
            enemies=' '.join(str(x['hp'])for x in b['enemies']),attack=' '.join(str(x['attack'])for x in b['enemies']),
            energy=e,block=d,hand=''.join(v*z for v,z in zip(LET,hand)),bag=''.join(v*z for v,z in zip(LET,bag)),
            play=show(act),full=pay,actual=actual,status=p.get('status',''),previous=show(p['previous']['path'])if p.get('previous')else '',
            t=p.get('t',''),old=p['previous']['t']if p.get('previous')else '',visits=sum(x['visits']for x in p.get('tries',[])),
            quote_ms=sum(x['ns']for x in p.get('tries',[]))/1e6)
def cases():
    assert (J/'primary.json').exists()
    lab=Lab();rows=list(spec.read(DOC/'RESULTS.csv'));out=[];dead=[]
    focus={ix*7+DECK.index(a):scope.split('+')[-1]for (i,a),group in select().items()for scope,s,ix in group if '+'in scope}
    for j,r in enumerate(rows):
        if r['x_dead']=='0'and j not in focus:continue
        what=focus.get(j,'death')
        i,_,_,s,a=spec.key(r)
        logs=read(J/f'blind/{j//7:04}.gz')['entries'][j%7]['logs'];ps={}
        for k in 'PWX':
            ps[k]=list(events(lab,logs[k],what,s,k));out.extend(ps[k])
        if r['x_dead']=='0':continue
        pair=logs['X']['tape'],logs['P']['tape']
        d=next((l for l,(a1,a2)in enumerate(zip(*pair))if a1!=a2),min(map(len,pair)))
        def at(k):return next(q for q in reversed(ps[k])if q['step']<=d)
        p=ps['X'][-1]
        dead.append(dict(master=s,i=i,a=a,p=r['p_loss'],w=r['w_loss'],divergence=d,turn=at('X')['turn'],P=at('P')['play'],X=at('X')['play'],
            altered=sum(q['status']=='change'for q in ps['X']),last=p['turn'],hp=p['hp'],enemies=p['enemies'],intent=p['attack'],play=p['play'],actual=p['actual'],full=p['full']))
    assert all(sum(q['actual']for q in out if q['n']==r['n'] and q['arm']==r['arm'])==r['loss']for r in out)
    sheet('OUTLIERS',out);sheet('FATAL',dead)
    lab.close()
def contrast():
    lab=Lab();pl=Roll('v02')
    report=[];cnt=0
    for s,i in read(J/'dev/d2/plan.json'):
        for a in DECK:
            n=seed(s,i,a);x=read(J/f'dev/d2/G6/{n}.gz')
            change=next((j for j,p in enumerate(x['parts'])if p['status']=='change'),None)
            if change is None:continue
            ctrl=recipe('G6',i,a);ctrl['roll']=False
            y=short(lab,pl,n,i,a,ctrl)
            idx=x['parts'][change]['at']
            assert x['tape'][:idx]==y['tape'][:idx] and tuple(x['parts'][change]['previous']['path'])==y['parts'][change]['path']
            path=J/f'contrast/{n}.gz'
            if path.exists():
                assert read(path)['tape']==list(y['tape'])
            else:store(path,y)
            cnt+=1
            report.append(dict(master=s,i=i,a=a,n=n,idx=idx,roll=x['loss'],keep=y['loss']))
            if x['loss']<y['loss']or cnt>=20:
                lab.close();pl.close()
                p=Lab()
                sheet('SWITCH-SCREEN',report)
                view=[*events(p,x,'developer',s,'G6'),*events(p,y,'developer',s,'keep')]
                sheet('SWITCH',view)
                p.close()
                print(report,now());return
if __name__=='__main__':cases();contrast()
