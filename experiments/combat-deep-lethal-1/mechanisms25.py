"""Audit old projection and potential defensive tradeoffs. All inputs are development observations."""
from finite25 import *
from reverse25 import target,strength
def live(b):return [e for e in b['enemies']if e['hp']>0]
def features(b):
    e,=live(b)
    return dict(strength=strength(b),vulnerable=dict(e['powers']).get('Vulnerable',0),pinned=[x['kind']for x in b['top']],
       carry=[x['kind']for x in b['hand']],hp=b['hp'],enemy=e['hp']+e['block'],potential=target(b)['future'])
def possible(menus):
    unique={};flags=set()
    for m in menus:
        for o in m['options']:
            b=o['end'];key=tuple(o['actions'])
            if b.get('phase')!='PlayerTurnStart'or len(live(b))!=1:continue
            assert unique.setdefault(key,b)==b
        for x in m['prefixes']:
            if x['event']=='unknown_draw':flags.add((tuple(x['prefix']),x['reveal_action']))
    return unique,flags
def old():
    report=[]
    for i in range(80):
        a=read(D/f'devplan2/plan/{i}.gz')['receipt'];b=a['pub']['board']
        v=target(b);assert v['goal']==a['goal']['goal']
        endings,draw=possible(a['menus'].values())
        rows=[dict(features(e),line=list(line))for line,e in endings.items()]
        differences={field:len(set(sig(e[field])for e in rows))>1 for field in ['strength','vulnerable','pinned','carry','potential']}
        report.append(dict(i=i,n=len(rows),draw=len(draw),root=features(b),differences=differences,rows=rows))
    result=dict(n=len(report),complete=sum(r['n']for r in report),roots=sum(bool(r['n'])for r in report),
      varying={k:[r['i']for r in report if r['differences'][k]]for k in differences},draw=sum(r['draw']for r in report),
      can_draw=[r['i']for r in report if r['draw']],change=sum(x['potential']!=r['root']['potential']for r in report for x in r['rows']))
    print('old',result)
    return report,result
def tradeoffs(t):
    # Fully revealed only. Enumerate every viable current-turn EndTurn at the actual player-HP boundary.
    z=[]
    def step(s,line):
        if s.code is not None or s.turn!=t.turn:return
        for j,ch in s.edges.items():
            c,=ch
            if s.labels[j]=='EndTurn':
                if c.code is None and c.turn==t.turn+1:z.append((c.hp,c.best[1],c.enemy,line+[j]))
            else:step(c,line+[j])
    step(t,[])
    if not z or not t.best[0]:return {}
    winner=[q for q in z if q[1]==t.best[1]]
    if not winner:return {}
    best=max(winner);guard=max(z);out=dict(best=best,guard=guard)
    if guard[0]>max(q[0]for q in z if q[1]):out['forced']=True
    cheaper=[q for q in z if q[1]and q[1]<best[1]and q[0]<best[0]]
    if cheaper:out['safer']=min(cheaper)
    return out
def exact():
    questions=[];rows=[]
    for base in ('stage1','stage2','stage4'):
        for r in read(D/base/'baseline.gz'):
            x=r['case'];u,t=load_case(D/r['source'],x)
            root=u['P']['submission']['public']['board'];v=target(root);name=x['path']
            options,flags=possible([u['P'],u['W']])
            tmp=[]
            for line,b in options.items():
                reply=prefix(t,line)
                if reply is None:continue
                data=features(b)
                tmp.append(dict(data,case=name,idx=x['i'],line=line,n=t.n,w=reply[0],sumhp=reply[1],guaranteed=reply[0]==t.n,
                    fixed=v['future']>=data['enemy'],updated=data['potential']>=data['enemy'],fixedfuture=v['future']))
            rows.extend(tmp)
            questions.append(dict(name=name,d=t.n,idx=x['i'],n=len(tmp),enc=live(root)[0]['kind'],hp=root['hp'],
                turn=tradeoffs(t)if x['k']==0 else {}))
    result=dict(n=len(rows),cases=len(set(z['case']for z in rows)),roots=len(set(z['idx']for z in rows)))
    for k in ('fixed','updated'):
        result[k]={field:sum(z[k]==p and z['guaranteed']==ref for z in rows)for field,p,ref in [('tp',1,1),('fp',1,0),('fn',0,1),('tn',0,0)]}
    result['forced']=[r['name']for r in questions if r['turn'].get('forced')]
    result['safer']=[r['name']for r in questions if r['turn'].get('safer')]
    print('exact',result)
    return questions,rows,result
if __name__=='__main__':
    f=D/'diagnosis';f.mkdir(exist_ok=True)
    a,b=old();record(f/'old.gz',a)
    q,r,c=exact()
    record(f/'targets.gz',r);record(f/'tradeoffs.gz',q)
    record(f/'audit.json',dict(old=b,exact=c,reader=fh(Path(__file__))))
