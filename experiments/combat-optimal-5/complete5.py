"""One-sided feasible policies after the strongest short bound. First try
to end for free; in the suffix allow spending HP. Reprice the full witness
under the original recurrence. Boolean values are not cost estimates."""
from attainoffers5 import *
from whitestudy5 import expectation
C=J/'completion'
def build_relax():
    def generate(w,modules):
        d=J/'build/att16';assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        body=(d/'math.rs').read_text('utf8')
        a='if m.cost!=0{continue}'
        assert body.count(a)==1
        return body.replace(a,'if m.cost!=0&&!m.turn{continue}')
    mathbuild.generate=generate
    mathbuild.build('up16',16)
def run(j,n):
    jobs=read(A/'offer.json')['jobs']
    jobs=[z for z in jobs if z['key'].startswith('30178-')]
    jobs.sort(key=lambda z:(not z['key'].endswith('Skip'),-z['mass']))
    for v in jobs[j::n]:
        k=v['key'];h=v['h'];t=v['t']
        prior=A/k/f'{h}-{t}/summary.json'
        if not prior.exists()or 'exact'in read(prior):continue
        d=C/k
        if (d/'summary.json').exists():continue
        while ram()[1]<7700000000 and left()>3750:time.sleep(14)
        if left()<3750:return
        f=item(k)[0];g=Game(f);s=g.init
        d.mkdir(exist_ok=False,parents=True)
        m=Machine('up16',d);call=m.call
        m.call=lambda *args:call(*args,t-h)
        a=stamp(m)
        try:q=m.solve(g,s,t,0,27500000,960000,0,'choice.txt');b=stamp(m)
        finally:m.close()
        r=dict(root=sha(raw(f)),key=k,h=h,t=t,lo=v['lower'],prior=hashfile(prior),at=now(),cpu=b[1]-a[1],wall=b[0]-a[0],
           peak=b[2],boolean=q,build=m.meta['src'],ver='nxp16',src=hashfile(HOME/'complete5.py'))
        if q.get('up')=='0':
            m=Machine('nxp16',d)
            try:z=proof5.audit(m,g,s,t,0,2150000,'choice.txt')
            finally:m.close()
            r.update(audit=z,policy=hashfile(d/'choice.txt'))
            if 'value'in z:
                assert F(z['value'])>=F(v['lower'])and q['proof']==z['states']
                r.update(upper=z['value'])
        print(k,h,t,v['lower'],q.get('stop','ok'),r.get('upper','-'),q.get('proof'),round(r['wall']/1e9,3),now(),flush=True)
        store(d/'summary.json',r)
def report():
    out=[];summary=[];proof=[]
    for k in ('18642','30178'):
        v=records()[k]
        d={}
        for nm,(lo,hi,src,levels)in v['table'].items():
            key=k+'-'+nm
            l=F(lo);u=F(hi)if hi!='None'else None
            evidence='prior'
            for p in (A/key).glob('*/summary.json'):
                q=read(p)
                if q.get('exact'):
                    assert q['lo']==lo==q['exact']['value']and hashfile(p.parent/'choice.txt')==q['policy']
                    u=l;evidence='attain'
            p=C/key/'summary.json'
            if p.exists():
                q=read(p)
                if q.get('upper'):
                    assert hashfile(p.parent/'choice.txt')==q['policy']
                    if u==None or F(q['upper'])<u:
                        u=F(q['upper']);evidence='extend'
            assert u==None or u>=l
            d[nm]=(l,u)
            out.append(dict(k=k,card=nm,lower=lo,upper=str(u),was=hi,certificate=evidence,closed=int(l==u)))
        assert len(d)==34
        (l,x),(u,y)=[expectation('AttackPotion',{a:z[i]for a,z in d.items()})for i in (0,1)]
        summary.append(dict(k=k,lower=str(l),upper=str(u),lo=float(l),hi=float(u)if u!=None else '',closed=sum(a==b for a,b in d.values()),feasible=sum(b!=None for a,b in d.values())))
        proof.append(dict(k=k,lo=x,hi=y))
        print(summary[-1],now())
    sheet('FINISH',out);sheet('FINISH-BOUNDS',summary);publish('FINISH-PROOF.json',proof)
if __name__=='__main__':
    if sys.argv[1]=='build':build_relax()
    if sys.argv[1]=='go':run(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':report()
