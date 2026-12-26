from ctx7 import *
from pilot6 import extract
import access,random
from collections import defaultdict
PP='PowerPotion'
family='AggressionCard DarkEmbraceCard HellraiserCard JugglingCard BarricadeCard JuggernautCard Unmovable'.split()
A={('card.' if i<4 else 'pending.')+k for i,k in enumerate(family)}
group=A|{'potion.PowerPotion','pair.codec'}
def pins():
    v=read(Z/'pre.json')
    assert v['head']==BASE and CONFIG==v['config']
    auth4();auth();setup('prod')
    for path,t in v['inputs'].items():assert hashfile(W/path)==t,path
    return parent6()
def pool():
    return [t for t in read(J/'build/catalogB/meta.json')['rows']if t[:2]==['red','Power']]
def run():
    assert git('rev-parse','HEAD')==BASE and not git('diff','--name-only')and not git('diff','--cached','--name-only')
    assert git('branch','--show-current')=='research/m1-rep-9d2a'
    prev.locked()
    v=read(D6/'DOMAIN.json')
    assert hashfile(H6/'scope6.py')==v['scope']and hashfile(Z6/'release.gz')==v['data']
    cat,src=extract();assert src==read(Z6/'pre.json')['source']
    with (KIT/'POWER18.csv').open(encoding='utf-8-sig')as fp:
        assert [x['kind'] for x in csv.DictReader(fp)]==[x[2]for x in pool()]
    permits=access.load_dev()
    orig=read(Z5/'quotes/b1-all.gz');scan=read(Z6/'scan.gz')
    old=read(Z6/'release.gz');count=Counter();marks=[]
    with (D6/'MOVEMENT.csv').open()as fp:table=list(csv.DictReader(fp))
    with prev.worker('b1')as u:
        for (r,f),o,q,t,m in zip(stream(),orig,scan,old,table,strict=True):
            access.require_dev(permits,r['entry'],r['donor'])
            b,g=prev.admit(r,f,o,u)
            assert o['key']==q['key']==t['key']and m['id']==t['key'][:16] and t['blocks']==b and t['passed']==bool(g)==bool(int(m['s6']))
            if g:
                plan,_=u.plan(g,g.init,1)
                assert {k for k in plan if plan[k]!=q['quote'][k]}<={'ns'}
                count[r['room']]+=1
            names=sorted(set(c['kind']for c in f['deck'])&set(family))
            pp=PP in f['board']['potions']
            if names or pp:
                target=set(b)<=group
                count['target'if target else 'other']+=1
                marks.append(dict(rank=r['rank'],target=target,pp=pp,names=names,initial=[c['kind']for c in f['board']['hand']],detail=[(c['kind'],c['level']) for c in f['deck']if c['kind']in names],blocks=b))
    print(count,len(marks))
    save('facts.gz',marks)
    files=[Z6/k for k in ['pre.json','lock.json','release.gz','scan.gz','cases.gz','integration/r2.gz','closed.json','build/b1/service.exe']]+[D6/'DOMAIN.json',H6/'scope6.py',Z5/'quotes/b1-all.gz',Z4s/'scope-candidate.gz',access.RECEIPT]
    inputs={z.relative_to(W).as_posix():hashfile(z)for z in files}
    seeds=[721303+137*i for i in range(11)]
    save('pre.json',dict(at=now(),head=BASE,inputs=inputs,config=CONFIG,qseeds=seeds,kit=hashfile(Path.home()/'Downloads/COMBAT-SOLVE-7.zip'),facts=hashfile(Z/'facts.gz'),counts=count,resources=gate()))
if __name__=='__main__':run()
