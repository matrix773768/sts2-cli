"""Same physical comparison after the shared traversal change. Secondary only."""
from physical import *
from menus import pair
from contextlib import contextmanager
LABEL='sharedNative2'
def run():
    # shareTree is built from the extended host. A/C also emit aug, switches and slow.
    import physical
    physical.EXTRA=NF
    t,ids,arms=use('native')
    def log(name,group,letters):
        assert name==LABEL and letters==arms
        rows=t.get(ids)
        assert t.info(rows)==get('native/lock.json')['sample']
        save(name+'/lock.json',dict(binary=[pin(executable(x)) for x in ['shareTree','shareOld']],
                input=pin(OUT/'native/lock.json'),args=arms,code=pin(HOME/'fast_native.py')))
        return rows
    @contextmanager
    def warm():
        with pair('share') as p:
            yield Many({OLD:p['G1'],NARROW:p['W0'],FULL:p['C640']})
    t.b.pin=log;t.b.engine=warm;t.b.method=lambda h:lambda *args:pick(h,*args)
    t.b.paired(LABEL,'transfer',arms)
def compare_runs():
    table0=[];checks=Counter()
    for i,r in enumerate(roster()[:10],1):
        x=get(f'native/{i}.gz');v=get(f'{LABEL}/{i}.gz')
        replay=get(f'cold/native/{i}.gz')
        assert x['key']==v['key']==r['key'] and x['order']==v['order']
        assert replay['sha']==pin(OUT/f'native/{i}.gz')
        for wave in ['results','repeat']:
            if wave not in v:continue
            assert set(v[wave])==set(NATIVE)
            for a,name in NATIVE.items():
                ref=x['results'][a];row=v[wave][a]
                assert not row.get('error')
                for key in ['tape','hashes','bills','drink','discard','death','settled','loss']:
                    assert ref[key]==row[key],(i,wave,name,key)
                assert row['loss']==replay['results'][a]['fee']
                if a!='P':
                    for key in ['codes','law','paid','off','full']:assert ref[key]==row[key],(i,name,key)
                    for u,y in zip(ref['quotes'],row['quotes'],strict=True):
                        assert u['path']==y['path']
                        for key in ['state','ix','m','j','paid','quote','qjp','failed','work','sampled']:
                            assert u.get(key)==y.get(key),(i,name,key)
                        checks['quotes']+=1
                checks['moves']+=len(row['tape']);checks['runs']+=1
                table0.append(dict(rank=r['rank'],wave=wave,arm=name,paid=row['loss'],
                    wall=row['clock']['wall']/1e6,cpu=row['clock']['cpu']/1e6,
                    ratio=row['clock']['wall']/v[wave]['P']['clock']['wall']))
    means=[]
    for a in NATIVE.values():
        data=[v for v in table0 if v['arm']==a];first=[z for z in data if z['wave']=='results']
        means.append(dict(arm=a,n=len(data),paid=mean(z['paid'] for z in first),wall=mean(z['wall'] for z in first),
                cpu=mean(z['cpu'] for z in first),maximum=max(z['ratio'] for z in data),worst=max(data,key=lambda z:z['ratio'])['rank'],
                above=sum(z['ratio']>20 for z in data)))
    table('FAST_NATIVE.csv',table0);table('FAST_NATIVE_AVG.csv',means)
    save('review/fast.json',checks)
    print(checks,[(z['arm'],round(z['maximum'],2)) for z in means])
if __name__=='__main__':
    for cmd in sys.argv[1:]:globals()[cmd]()
