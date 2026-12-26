"""Local read-only handoff check; no inventory outside the three new directories."""
from audit5 import *
def verify():
    assert __debug__
    doc=REPO/'docs/storage-5'
    ledger=read(doc/'ACCOUNT.json')
    assert ledger['deleted']==0 and ledger['net_release']==-ledger['added']
    assert ledger['unattributed']==ledger['volume_delta']-ledger['net_release']
    assert read(RUN/'receipt.json')['preview']==digest(RUN/'preview.json')
    assert not read(RUN/'preview.json')['entries']and not read(RUN/'receipt.json')['executed']
    assert (RUN/'before-seal.txt').read_bytes()==(RUN/'after-seal.txt').read_bytes()
    assert (RUN/'before-seal.txt').read_text(encoding='utf-8-sig').startswith('verified 1053 177553509 54 ')
    with gzip.open(RUN/'before-objects.gz')as x,gzip.open(RUN/'after-objects.gz')as y:
        objects=json.load(x);assert objects==json.load(y)and len(objects)==1120
    assert sum(r['allocated']for r in objects)==184211240
    assert len({(r['volume'],r['id'])for r in objects})==len(objects)
    assert all(r['links']==1 and not r['attributes']&(512|1024|2048)for r in objects)
    snapshots=[]
    for key in ('before','after','idle'):
        v=read(RUN/(key+'-snapshot-cim.json'))['cim']
        assert v['pagefiles_MB'][0]['AllocatedBaseSize']==26308
        snapshots.append(next(r['FreeSpace']for r in v['fixed']if r['DeviceID']=='C:'))
    assert snapshots==ledger['sampled_free']
    for key in ('before','after'):
        assert not read(RUN/(key+'-inventory.json'))['issue_count']
    tests=read(RUN/ledger['pilot']/'tests.json')
    assert tests['simulated_aborts']==4 and tests['checkpoint_intact']and tests['gate']==17
    assert tests['reader']['count']==4 and tests['reader']['loss']==126 and tests['reader']['steps']==88
    dirs=dict(private=[RUN],tools=[HERE],docs=[doc])
    stats,rows=scan(dirs)
    assert sum(v['allocated']for v in stats.values())==ledger['added'],stats
    files={p.relative_to(HOME).as_posix():digest(p)for folders in dirs.values()for p in children(folders[0])if p!=doc/'ACCOUNT.json'}
    assert hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()==ledger['set_sha256']
    print('Verified',len(files)+1,'audit files;',len(objects),'preserved. Allocation',ledger['added'],'deleted',ledger['deleted'])
if __name__=='__main__':verify()
