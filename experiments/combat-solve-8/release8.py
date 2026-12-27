"""Read-only inheritance check in the matching project. No timers or output files.
A subsequent study must use its own resource control and its own DEV authorization."""
from cohort8 import verify as verified8
from admission8 import additional
from roll8 import *
from collections import Counter
def replay(mode='sample'):
    assert mode in ('menu','sample','all')
    source=verified8()
    tag=source['tag'];arm=source['arm'];meta=read(Z/f'build/{tag}/meta.json')
    assert meta['source']==libs() and meta['driver']=={p.relative_to(H).as_posix():hashfile(p)for p in (H/'driver').rglob('*')if p.is_file()}
    assert hashfile(Z/f'build/{tag}/service.exe')==meta['binary']
    known=read(Z/f"scan/{source['scan']}.gz")['rows']
    with (D/'SCOPE.csv').open(encoding='utf8')as f:counts=list(csv.DictReader(f))
    current=read(D/'CHECK.json')
    assert current['seal']==hashfile(Z/'freeze.json')
    if (D/'DOMAIN.json').is_file():
        domain=read(D/'DOMAIN.json')
        assert domain['api']==hashfile(H/'release8.py')and domain['data']==hashfile(D/'SCOPE.csv')
        assert domain['lock']==current['seal']and domain['binary']==meta['binary']
    bind8();bins=Counter();tested=0;served=Counter();withdrawn=[]
    with worker8(tag)as u:
        for n,((r,f),a,v,t)in enumerate(zip(frames(),read(Z/'gates.gz'),known,counts,strict=True),1):
            assert v['key']==key(r)==a['key'] and r['rank']==t['rank']==v['rank']
            assert r['room']==t['room'] and sha(r['donor'].encode())[:16]==t['donor']
            barriers,g=admit8(r,f,a,u)
            assert barriers==v['blocks']and bool(g)==v['static']==v['menu']==bool(int(t['menu']))
            if not g:
                assert t['state']=='declined'and t['issues']=='|'.join(sorted(set(barriers)))
                continue
            menu=compare8(g,g.init,u,f)
            assert menu and len(menu)==int(t['actions'])==v['legal']and sha(raw(sorted(menu.items())))==v['menukey']
            bins[r['room']]+=1
            if additional(f):
                assert not int(t['done'])
                withdrawn.append(t['rank']);continue
            served[r['room']]+=1
            if not int(t['quoted']) or mode=='menu':continue
            j=int(t['j'])
            if mode=='sample'and t['source']=='balance'and j%64!=1:continue
            doc=read(Z/f"paired/{t['source']}/{j}.gz")
            assert doc['key']==key(r)and doc['tag']==tag
            z=doc['results'][arm]
            x=z['quotes'][0]
            check,_=quote(g,g.init,u,arm,0)
            assert check['path'][0]in menu
            for data in (check,x):data.pop('ns')
            assert raw(check)==raw(x),(t['rank'],t['source'],j)
            tested+=1
    assert n==8192 and all(bins[k]==current['total'][k]['menu']for k in ['Normal','Weak'])
    if (D/'DOMAIN.json').is_file():
        assert domain['addendum']==hashfile(H/'admission8.py')
        assert sorted(withdrawn)==sorted(v['rank']for v in domain['withdrawals'])
        assert all(served[k]==domain['final'][k]['menu']for k in ('Normal','Weak'))
    if mode=='all':assert tested==domain['final']['All']['quoted']
    print('published',dict(served),'withdrawn',withdrawn)
    print('rechecked',dict(bins),'quotes',tested,tag,arm,meta['binary'],timestamp())
if __name__=='__main__':replay(*sys.argv[1:])
