"""Read only. Validate the complete frozen scan, explicit addendum, and quoted
outputs of the resulting domain. An admitted path may be withdrawn even when
it previously completed. Neither the old reader nor its fingerprint is changed."""
from roll8 import *
from admission8 import additional,final_admit8
from cohort8 import verify as pinned
from collections import Counter
def check(mode):
    assert mode in ('menu','sample','all')
    c=pinned();tag=c['tag'];arm=c['arm'];lock=read(D/'DOMAIN.json')
    for name,p in [('api',H/'release8.py'),('addendum',H/'admission8.py'),('data',D/'SCOPE.csv'),
                   ('scan',Z/f"scan/{c['scan']}.gz"),('lock',Z/'freeze.json'),('binary',Z/f'build/{tag}/service.exe')]:
        assert lock[name]==hashfile(p)
    assert (tag,arm)==(lock['tag'],lock['arm'])
    meta=read(Z/f'build/{tag}/meta.json')
    assert meta['binary']==lock['binary'] and meta['source']==libs()
    assert meta['driver']=={p.relative_to(H).as_posix():hashfile(p)for p in (H/'driver').rglob('*')if p.is_file()}
    with (D/'SCOPE.csv').open(encoding='utf8')as f:table=list(csv.DictReader(f))
    withdraw={r['rank']:r for r in lock['withdrawals']}
    assert len(withdraw)==len(lock['withdrawals'])
    old=read(Z/f"scan/{c['scan']}.gz")['rows']
    bind8();domains=Counter();original=Counter();tested=Counter();start=NS()
    with worker8(tag)as u:
        seq=zip(frames(),read(Z/'gates.gz'),old,table,strict=True)
        for n,((r,f),a,v,t)in enumerate(seq,1):
            room=r['room'];j=t['rank']
            assert v['key']==key(r)==a['key'] and r['rank']==j==v['rank']
            assert room==t['room'] and sha(r['donor'].encode())[:16]==t['donor']
            rawblock,g=admit8(r,f,a,u)
            assert rawblock==v['blocks']and bool(g)==v['static']==v['menu']==bool(int(t['menu']))
            why=additional(f)
            if why:
                reasons,service=final_admit8(r,f,a,u)
                assert service is None and set(why)<=set(reasons)
            if not g:
                assert t['state']=='declined'and t['issues']=='|'.join(sorted(set(rawblock)))
                continue
            menu=compare8(g,g.init,u,f)
            assert menu and len(menu)==int(t['actions'])==v['legal'] and sha(raw(sorted(menu.items())))==v['menukey']
            original[room]+=1
            if why:
                x=withdraw.pop(j)
                assert x['issues']==why and x['pre']==t['state'] and int(t['done'])==int(x['pre']=='ok')
                assert x['source']==t['source'] and x['j']==int(t['j']) and x['room']==room
                continue
            assert all(t[k]=='1'for k in ('quoted','done','fast'))and t['state']=='ok'
            domains[room]+=1
            if mode=='menu'or mode=='sample'and t['source']=='balance'and int(t['j'])%64!=1:continue
            doc=read(Z/f"paired/{t['source']}/{t['j']}.gz")
            assert doc['key']==v['key']and doc['tag']==tag
            z=doc['results'][arm];x=z['quotes'][0];assert not z.get('error')
            new,_=quote(g,g.init,u,arm,0)
            assert new['path'][0]in menu
            for q in (new,x):assert q.pop('ns')>=0
            assert raw(new)==raw(x),(j,t['source'],t['j'])
            tested[room]+=1
            if sum(tested.values())%800==0:print(n,dict(tested),round((NS()-start)/1e9,2),timestamp(),flush=True)
    assert n==8192 and not withdraw
    for room in ['Normal','Weak']:
        assert original[room]==lock['pre'][room]['menu'] and domains[room]==lock['final'][room]['menu']
    if mode=='all':assert domains==tested
    print('original',dict(original),'final',dict(domains),'requoted',dict(tested),tag,arm,lock['binary'],timestamp(),
          round((NS()-start)/1e9,3),flush=True)
if __name__=='__main__':check(*sys.argv[1:])
