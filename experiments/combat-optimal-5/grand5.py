"""Pairs with two separate cost flags, including two Attack grants."""
from completepair5 import *
import mathbuild,packing5,grantbuild5,inspect
def build():
    old=mathbuild.generate
    def overlay(n,modules):
        src=old(n,modules)
        for a,b in grantbuild5.PATCHES:
            assert src.count(a)==1,a
            src=src.replace(a,b)
        return src
    mathbuild.generate=overlay
    for w in [8,16,32]:
        if not (J/f'build/cp{w}/meta.json').exists():packing5.pack_build('cp'+str(w),w)
def config(tag):
    meta=read(J/f'generated/sequence/{tag}/test.json')
    assert not meta['issues']and meta['ver']=='grant32'
    policy('grant32',tag)
    missed=[]
    for a,c in extra():
        count=meta['cards'].get(a+'/'+c,0)+meta['cards'].get(c+'/'+a,0)
        if not count:missed.append((a,c))
        f=Game(study.context(a,c));g=Game(opened(initial(real(11353)),a,c,'CA'))
        assert (f.code,f.init)==(g.code,g.init)
    print(len(extra()),len(missed),missed[:6],now(),flush=True)
    assert not missed
    jobs=extra()
    random.Random(24371).shuffle(jobs)
    store('reach/completepairs/plan.json',dict(jobs=jobs,at=now(),snap=hashfile(HOME/'whitestudy5.py'),overlay=hashfile(HOME/'grand5.py'),qa=tag))
def launch(j,n,secs):
    v=vars(study).copy()
    src=inspect.getsource(study.run).replace("'wc'+str(w)","'cp'+str(w)")
    assert 'cp' in src
    exec(src,v)
    v['run'](j,n,secs)
def total(pub):
    study.DOMAIN='wpairs'
    study.jobs=lambda:sorted(BASE)
    d,items,hist=study.atlas()
    for dom,jobs in [('widerpairs',new_jobs()),('completepairs',extra())]:
        for a,c in jobs:
            assert (a,c)not in d
            f=study.context(a,c);path=J/f'reach/{dom}/{study.name(a,c)}'
            arr=[]
            for p in sorted(path.glob('*/result.json')):
                x=study.evidence5.norm(p)
                assert x['root']==sha(raw(f))
                if x['signature']:assert hashfile(p.parent/read(p)['file'])==x['signature']
                arr.append(x)
            z=study.evidence5.combine(arr)
            items.append(dict(attack=a,white=c,**z));hist.extend(arr)
            d[a,c]=[study.F(z['lower']or 0),study.F(z['upper'])if z['upper']else None]
    assert len(d)==len(items)==34*19
    print(Counter(z['proof']for z in items),len(hist),now(),flush=True)
    out=[];details=[]
    for order in ['AC','CA']:
        (l,x),(u,y)=[study.recurse(d,order,j,True)for j in (0,1)]
        assert u is None or l<=u
        out.append(dict(order=order,physical_menus=5456*20825,lower=str(l),upper=str(u),lo=float(l),hi=float(u)if u!=None else '',pairs=len(A2)*len(C2),closed=int(l==u)))
        print(out[-1],now(),flush=True)
        details.append(dict(order=order,lo=x,hi=y))
    if pub:
        sheet('CASCADE-MENU',items);sheet('DUAL-POTION',out);publish('DUAL-POTION-PROOF.json',details)
if __name__=='__main__':
    setup2()
    cmd=sys.argv[1]
    if cmd=='build':build()
    if cmd=='plan':config(sys.argv[2])
    if cmd=='run':launch(*map(int,sys.argv[2:]))
    if cmd in ['report','show']:total(cmd=='report')
