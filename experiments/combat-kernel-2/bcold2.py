"""Only certificates and pinned development cases. No engine, launcher or scheduler."""
from reader2 import *
sys.path.insert(0,str(HERE.parent/'combat-deep-lethal-1'))
import checkback25 as old,finite25 as F,route25
def decode(t):
    if 'sets'not in t:return t
    bits={}
    for members,label in t['sets']:
        assert label not in bits and len(members)==len(set(members))>0
        assert min(members)>=0 and max(members)<t['cases']
        bits[label]=sum(2**u for u in members)
    data=t['data'][:]
    pending=1;i=0
    def one(i):
        mask,num=data[i:i+2];data[i]=bits[mask]
        if not num:return i+3
        i+=6
        for _ in range(num-1):
            count=data[i+1];i+=2
            for _ in range(count):i=one(i)
        return i
    assert one(0)==len(data)
    return dict(t,data=data)
original=F.parse
F.parse=lambda t:original(decode(t))
def part(phase,name):
    p=D/('six'+phase);ledger=load(p/'done.json');assert ledger['start']==digest(p/'start.json')
    f=p/'parts'/(name+'.gz');assert digest(f)==ledger['files'][name]
    z=load(f);assert z['start']==ledger['start']
    return z['rows']
def shards(case):
    stem=case[:-3];p=D/'backsix'
    cert=load(p/'policy'/case);expected=part('derive',stem)
    assert all(cert[k]==v for k,v in expected.items())
    parent=load(D/'played6/actual'/case)['arms']
    for i in range(0,720,24):
        b=part('parents',stem+'-'+str(i))
        for a in ('P','W'):
            assert b[a]==parent[a][i:i+24]and [q['h']for q in b[a]]==list(range(i,i+24))
        assert part('trace',stem+'-'+str(i))==cert['trace'][i:i+24]
    del parent
    actual=load(p/'actual'/case);assert actual['frozen']==digest(p/'policy'/case)
    for i in range(0,720,24):
        a=part('execute',stem+'-'+str(i))
        assert a['logs']==actual['actual'][i:i+24]and a['frozen']==actual['frozen']
    return route25.six(case)
def certificates():
    t=time.perf_counter();out={}
    for tag,names in [('backmain',['25-0-0','19-0-0','34-3-3','61-1-2']),('backmore',['131-0-0']),('backsix',['69-0-6','129-0-6'])]:
        p=D/tag;cfg=load(p/'start.json');d=D/cfg['space']
        assert digest(d/'space.json')==cfg['gate']and digest(d/'baseline.gz')==load(d/'space.json')['data']
        pairs=old.walk(p)
        for name in names:
            file=name+'.gz'
            r,=[b for b in load(d/'baseline.gz')if b['case']['path']==file]
            v,=[z for m,z in pairs if z['name']==file and m==r['m']]
            more=shards(file)if tag=='backsix'else {}
            x=old.verify(r,p,v)
            y,=[a for a in load(p/'results.gz')if a['name']==file]
            assert x==y
            out[name]=dict(conditions=len(x['actual']),hit=sum(q>0 for q in x['hits']),hp=statistics.fmean(x['actual']),status=collections.Counter(x['types']),rules=x['rules'],shards=more,ref=v)
            print(name,out[name]['status'],round(time.perf_counter()-t,1),flush=True)
    assert sum(z['conditions']for z in out.values())==1451
    save(K/'certificates.json',dict(result=out,read=digest(Path(__file__)),time=time.perf_counter()-t))
def verify_trees(*tags):
    out=[]
    for tag in tags:
        n=0
        for z in load(K/tag/'review.json'):
            f=K/tag/(z['case']+'.gz');assert z['hash']==digest(f)
            a=load(f);t=a['world']['search_log'][0]['enumeration']
            e=D/z['origin'];row,=[r for r in load(e/'catalog.json')if r['path']==f.name]
            assert digest(e/'trees'/f.name)==row['sha'];x=load(e/'trees'/f.name)['tree']
            for k in ('menus','steps','cases','fail','examples'):assert t[k]==x[k]
            assert decode(x)['data']==decode(t)['data']
            assert z['edges']==t['steps'] and z['example']==x['examples'] and z['fail']==x['fail']
            assert z['cpu']==a['cpu'] and z['wall']==a['wall']
            if 'detail'in t:
                d=t['detail'];assert d==z['detail'] and d[0]+d[1]==t['steps'] and d[6]<=t['steps']
            n+=t['steps']
        out.append([tag,n,digest(K/tag/'review.json')])
    print(out)
    save(K/'treecheck.json',out)
if __name__=='__main__':
    if len(sys.argv)==1:certificates()
    else:verify_trees(*sys.argv[1:])
