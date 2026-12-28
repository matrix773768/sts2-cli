"""Exact reference attribution and DEV root-by-root demonstration. Diagnostic programs only."""
from oraclecases import *
from chip import *
def tagbook():
    pairs=[('30210','skip','30210redotruthA','30210redotruthA'),('30210','all','rw3','30210-full-5'),('5777','all','5777redotruthA','5777-full-6')]
    out=[]
    with lifted()as m:
        for k,c,left,right in pairs:
            a,b=[get('truth/'+v+'.json')for v in (left,right)]
            assert a['src']==b['src']==m.meta['src']and a['s']==b['s']
            g=adapt(oldrows()[k]);s=tuple(b['s']);g.init=s
            x=a['lo'];y=b['hi'];q=x['v']
            assert x['v']==y['v']==a['v']['lo']==b['v']['up']and b['compatible']
            decisions={};w=OUT/('truth/'+right+'.txt')
            assert pin(w)==b['digest']
            with w.open()as tape:
                for line in tape:
                    *z,d,f,u=map(int,line.split())
                    ix=(tuple(z),d,f)
                    assert ix not in decisions
                    decisions[ix]=u
            t=b['t'];credit=g.units(t,s)[0];acts=[]
            for _ in range(18):
                j=decisions[s,t,credit];acts.append(j)
                fee,n,turn,den,rows=m.step(g,s,j)
                if turn or n:break
                assert len(rows)==1;s=rows[0][1]
                if not s[3]:break
            out.append(dict(rank=k,action=c,lo=x['v'],up=y['v'],hp=float(Fr(q)),steps=' '.join(map(str,acts)),order=a['t'],later=t,
                 lower=left,upper=right,enumerated=x['n'],edges=x['e'],upper_n=y['n'],nodes=b['v']['nodes'],den=den,outcomes=len(rows),
                 hash=pin(w)))
    table('EXACT.csv',out)
    print([(q['rank'],q['action'],q['hp'],q['steps'])for q in out])
def rates(label):
    rows=oldrows()
    for k in ['30210','5777']:
        r=rows[k]
        with service(label)as h:
            for method,cfg in [('A1',handle('D1')),('A2',handle('D2')),('C',Setup(fuel=150000)),
                       ('H',Setup(5,10,5,0,520000)),('G',Setup(5,10,5,1,520000))]:
                dest=f'rates/{label}-{k}-{method}.gz'
                if not (OUT/dest).exists():
                    v=quote2(h,r,cfg,flags=32,n=512,shift=number('chip-paired',r['key']))
                    save(dest,v)
                v=get(dest);d=decode(v);y=ys(v)
                print(k,method,code(v['F'][d['j']]),d['quote']/1e9,d['issue'],round(fmean(y[d['j']]),3),flush=True)
def panel(label='v5'):
    out=[]
    for k in ['30210','5777']:
        for a in ['A1','A2','C','H','G']:
            v=get(f'rates/{label}-{k}-{a}.gz');d=decode(v);y=ys(v)
            assert all(min(x)>=0 for x in y)
            for i,f in enumerate(v['F']):
                act=code(f);x={}
                if k=='30210'and act[0]==81:
                    ix=next(q[1]for q in get('scout/30210-D1.gz')['F']if code(q)==act)
                    x=get(f'compare/pass{ix}.gz')
                if k=='30210'and act==[65,70,81]:
                    x=dict(lo='306137/89100',up='306137/89100')
                out.append(dict(rank=k,method=a,pick=int(i==d['j']),j=i,path=' '.join(map(str,act)),proposal=f[8]/1e9,q=f[-1]/1e9,worked=f[9],
                             valid=len(y[i]),paid=fmean(y[i]),lo=x.get('lo',''),hi=x.get('up',''),exact=int('lo'in x and x['lo']==x['up']),
                             issue=d['issue'],depth=d['finished']))
    table('EXACT-CANDIDATES.csv',out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
