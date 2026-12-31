from lab3 import *
from fractions import Fraction
from collections import defaultdict
def cell_stats():
    a=rows(D/'DUAL.csv')
    out=[]
    for k in sorted(set(int(i['a'])for i in a)):
        for m in ['D21','U21','V21','X21']:
            g=[x for x in a if int(x['a'])==k and x['m']==m]
            assert len(g)==12
            out.append(dict(a=k,m=m,**{n:st.mean(float(t[n])for t in g)for n in ['opt','J','R','ms']}))
    table('DUAL-CELLS',out)
    c=[dict(r)for r in rows(PREV/'ORDER-PAIRS.csv')if r['arm']in ('T','P','D21')]
    for r in c:
        assert abs(float(r['D'])-float(r['Ra'])+float(r['Rb']))<1e-8
    table('PAIRS',[{k:r[k]for k in 'base a b deckA deckB arm opt Ra Rb D D_lo D_hi abs_D flip'.split()}for r in c])
def regress():
    import duolive
    out=[]
    for a,questions in [(19,{124995:10485,124169:3752}),(15,{142487:4735}),(23,{126421:1868}),(21,{126453:6430})]:
        path=fac.W/f'op4/Q-{a:02}.gz';guard()
        assert digest(path)==read(path.with_suffix('.ok'))['sha']
        with gzip.open(path)as f:
            head=orjson.loads(next(f));events=defaultdict(list)
            ids=sorted(set(q[0]for q in head['events'] if q[1]=='T'),key=lambda x:hashlib.sha256(f'legacy3/{x}'.encode()).digest())[:16]
            for e in head['events']:
                if e[1]=='T'and e[0]in ids:events[e[5]].append((e[0],e[6],e[9]))
            indexes=set(events)|set(questions.values());data={}
            for line in f:
                r=orjson.loads(line)
                if r[0]in indexes:data[r[0]]=r
        assert indexes==set(data)
        def vector(x):
            j,z,s,*_=x
            return ' '.join(map(str,duolive.vector(z,s)))
        payload='\n'.join(vector(d)for d in data.values())+'\n'
        raw=subprocess.check_output([W/'duo/lab.exe','ask','8',str(a),'1.1','0','13','0','D21,U21,V21,X21'],input=payload.encode()).decode().splitlines()
        def word(w):return ' '.join(duolive.op.ACT[int(k,16)]for k in format(w,'x'))
        for (j,x),line in zip(data.items(),raw,strict=True):
            _,z,s,_,l,u,_,best,actions=x
            assert l==u and all(i==h for _,_,i,h in actions)
            q={w:Fraction(i)for w,_,i,h in actions};assert min(q.values())==q[best]
            sel=line.split()
            for i,m in enumerate('DUVX'):
                w=int(sel[3*i]);paid=int(sel[3*i+1]);price=float(sel[3*i+2])
                if w not in q:
                    print('absent',a,j,w);raise ValueError(word(w))
                t=dict(a=a,j=j,z=z,m=m,word=word(w),paid=paid,quote=price,Q=float(q[w]),R=float(q[w]-q[best]),best=word(best),opt=float(q[best]))
                if j in questions.values():out.append(dict(group='case',s=next(k for k in questions if questions[k]==j),**t,T='',missing='',Tloss='',proposed=''))
                for sid,chosen,menu in events[j]:
                    miss=min(q[o]for o in menu)-q[best]
                    out.append(dict(group='visit',s=sid,**t,T=word(chosen),missing=float(miss),Tloss=float(q[chosen]-q[best]),proposed=int(w in menu)))
        print(a,len(out),flush=True)
    record(W/'duo/visits.gz',out)
    table('ANCHORS',[q for q in out if q['group']=='case'])
    groups=[]
    for a in sorted({q['a'] for q in out}):
        for m in 'DUVX':
            z=[x for x in out if x['group']=='visit'and x['m']==m and x['a']==a]
            groups.append(dict(a=a,m=m,n=len(z),worlds=len(set(x['s']for x in z)),**{k:st.mean(x[k]for x in z)for k in ['missing','Tloss','R','proposed']}))
    table('VISITS',groups)
if __name__=='__main__':
    if not(D/'DUAL-CELLS.csv').exists():cell_stats()
    regress()
