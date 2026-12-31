"""Cross-score all four estimators on U's unmodified state distribution."""
from pinbatch import *
from dual3 import rust,prefix
def compile_check():
    s=(X/'top3.rs').read_text('utf8')
    s=s.replace('let mut stack=', 'let mut shared=Lab{deck,span:0,forget:false,horizon:z+7,prices:HashMap::new(),deals:HashMap::new()};let mut stack=')
    s=s.replace('let (paid,law)=p.edges(s,b.act,true);','let b=allocation::allocate(&mut shared,&Turn{near:0,..s});let (paid,law)=shared.edges(s,b.act,true);')
    s=s.replace('let b=allocation::allocate(&mut shared','let forecast=b;let b=allocation::allocate(&mut shared').replace('paid,b.total,bids','paid,forecast.total,bids')
    rust('fixedB',prefix()+s)
def menu(deck,hp,z,m):
    p=W/f'fixedB/{deck}-{hp}-{z}-{m}.gz'
    if not p.exists():
        raw=subprocess.check_output([W/'fixedB/lab.exe',str(deck),str(hp),str(z),*map(str,modes[m])]).decode()
        record(p,raw)
    return list(csv.reader(get(p).splitlines()))[:-1]
def rank(s,est):
    def key(a):
        n=int(a);hit=[0,6,0,9,9,0][3 if n>30 else n]
        return (int(est[a]*1e9+.5),hit<s[1],n==0,9-hit,n)
    return min(est,key=key)
def report():
    from collections import Counter
    allrows=[];cross=[];flips=[];match=[]
    for deck in decks:
        for hp,z,mode in cases(deck):
            o=get(W/f'm/{deck}-{hp}-{z}-{mode}.gz')
            assert o['end']=='1'
            guard()
            ties=0
            for s,p,a,loss,q,est in o['values']:
                # 12 decimals in CSV. Ambiguity confined to the rounding boundary.
                j=rank(s,est)
                if j!=str(a):
                    assert abs(est[j]-est[str(a)])<1.1e-9
                    ties+=1
            allrows.append(dict(deck=hex(deck),hp=hp,z=z,m=mode,J=float(F(o['paid'])),opt=float(F(o['opt'])),R=float(F(o['R'])),states=o['states'],mass=o['end'],s=o['wall'],verify=o['verify'],ambiguity=ties))
            if mode=='U':base=o
            else:
                law=menu(deck,hp,z,mode);c=Counter()
                assert len(law)==len(base['values'])
                for i,((s,p,a,loss,truth,common),r)in enumerate(zip(base['values'],law)):
                    assert r[:11]==base_rows[i][:11]
                    w=float(F(p))
                    est=dict((k,float(x))for k,x in [piece.split(':')for piece in r[12].split()])
                    assert truth.keys()==est.keys()
                    b=rank(s,est);a=str(a)
                    assert abs(float(r[11])-est[b])<1.1e-9
                    assert truth[b][0]==truth[b][1],(s,b)
                    gain=float(F(truth[a][0])-F(truth[b][0]))
                    c['steps']+=w;c['U']+=loss*w;c['sort']+=w*(loss-gain);c['missing']+=0
                    if s[0]==z and s[5]==3:
                        c['first']+=w*gain
                        if mode=='F':match.append([deck,hp,z,s[2],a,b,gain])
                    if a==b:continue
                    c['change']+=w;c['help']+=w*max(0,gain);c['hurt']+=w*max(0,-gain)
                    c['E_U']+=w*abs(common[a]-common[b]-gain);c['E_new']+=w*abs(est[a]-est[b]-gain)
                    if abs(gain)>1e-8:flips.append(dict(deck=hex(deck),hp=hp,z=z,m=mode,i=i,s=str(s),from_U=a,to=b,mass=w,gain=gain,weighted=w*gain,old=common[a]-common[b],new=est[a]-est[b]))
                assert abs(c['U']-float(F(base['R'])))<1e-8
                cross.append(dict(deck=hex(deck),hp=hp,z=z,m=mode,**{k:c[k]for k in 'steps change U missing sort help hurt first E_U E_new'.split()}))
            if mode=='U':base_rows=list(csv.reader(base['raw'].splitlines()))[:-1]
    record(W/'matched.gz',match);record(W/'switch.gz',flips)
    table('PIN-SCORE',allrows);table('PIN-FIXED',cross)
    table('PIN-CASES',[max((x for x in flips if x['m']==m),key=lambda x:x['weighted']*sgn)for m in 'FBD'for sgn in (1,-1)])
    print('done',len(flips),len(match),sum(x['ambiguity']for x in allrows))
if __name__=='__main__':
    if not(W/'fixedB').exists():compile_check()
    report()
