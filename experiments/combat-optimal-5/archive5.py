"""Close only this study's local run. No source or evidence is removed.
Pass one can be checkpointed as immutable files accumulate. After the seal,
recheck5 reads every protected/rebuildable byte in a separate process."""
from walk5 import *
import json,gzip,zipfile,datetime
sys.path.insert(0,str(R/'tools'))
import research_assets as assets
PRE=J/'inventory/early.gz'
NAME='combat-optimal-5'
def binary(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def group(key):
    if key.startswith('build/') and key.endswith(('.rs','.toml','.lock','.py','.md','.txt','.pdb','.rlib','.rmeta','.a','.d','.json.in')):return 'rebuild'
    return 'protected'
def package_name():return W/'CombatLab25/COMBAT-OPTIMAL-5-results.zip'
def first(n,finish=False):
    t=time.monotonic();start=now();safe()
    old={}
    if finish and PRE.exists():old=read(PRE)['digests']
    data,cache=selection()
    if finish:
        assert all(not k.endswith('.partial')for k in data)
        assert set(old)<=data.keys()
    else:data={k:v for k,v in data.items()if not k.endswith('.partial')and not k.startswith('inventory/')}
    keep={k:v for k,v in old.items()if data[k]==v[:2]}
    names=sorted(data.keys()-keep.keys())
    print(start,'hash',len(names),'prior',len(keep),'cache',cache,'threads',n,now(),flush=True)
    for j,(k,(sz,h))in enumerate(stream(names,n),1):
        assert data[k][0]==sz,(k,sz,data[k])
        keep[k]=[*data[k],h]
        if j%20000==0:print(j,len(names),now(),round(time.monotonic()-t,1),round(left(),1),flush=True)
    assert data.keys()==keep.keys()
    if finish:
        after,tmp=selection();assert after==data and cache==tmp
        return keep,cache
    store(PRE,dict(at=start,finished=now(),seconds=time.monotonic()-t,seen=len(data),digests=keep))
    print('early',len(keep),hashfile(PRE),now(),flush=True)
def finalize(n):
    assert J==W/'sts2-assets/experiment-logs'/NAME/'run01'and J.resolve()==J
    assert assets.ROOT==W/'sts2-assets'
    assert (J/'review-final.json').is_file()and (J/'native-review.json').is_file()
    for p in [DOC/'REPORT.md',HOME/'README.md',DOC/'COVERAGE.md',DOC/'REPRODUCE.md']:assert p.is_file()
    sums=DOC/'SHA256SUMS.txt';target=package_name();manifest=HOME/'manifest.json'
    index=J/'assets.jsonl.gz';seal=J/'closed.json'
    for p in [index,seal,target,sums,manifest,target.with_suffix('.zip.sha256')]:assert not p.exists(),p
    start=now();keep,cache=first(n,True)
    parts=Counter();root=J.relative_to(assets.ROOT).as_posix()
    with index.open('xb')as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0,compresslevel=5)as gz:
        for rel in sorted(keep):
            size,_,digest=keep[rel];role=group(rel)
            gz.write(binary(dict(path=root+'/'+rel,size=size,sha256=digest,role=role))+b'\n')
            parts[role]+=size
    lookup=assets.entry(index);assets.verify(lookup)
    light=sorted(f for d in [HOME,DOC]for f in d.rglob('*')if f.is_file())
    hashes={f.relative_to(R).as_posix():assets.sha(f)for f in light}
    c=dict(task=NAME,at=start,complete=now(),monotonic=time.monotonic(),index=lookup,files=len(keep),
        protected=parts['protected'],rebuildable=parts['rebuild'],private_cache=cache,light=hashes,freed=0,free=safe(),
        purpose='OPTIMAL-5 NIGHT 在线整战盲确认、原生重演、机制适用性与有理数求解证据。无训练或策略晋级。',
        base=read(J/'open.json'),keep='保护锁、记录、二进制、哈希、证据、失败和复核材料。构建副本可由原版、生成器和快照重建。私有构建缓存可另审，本轮没有清理。')
    with seal.open('xb')as out:out.write(binary(c))
    info=dict(experiment=NAME,version=1,root=root,training=0,files=dict(seal=assets.entry(seal),index=lookup),
        protected=parts['protected'],rebuildable=parts['rebuild'],cache=cache,files_count=len(keep),
        total_bytes=sum(parts.values())+cache+seal.stat().st_size+index.stat().st_size,release_bytes=0)
    for item in info['files'].values():assets.verify(item)
    with manifest.open('xb')as f:f.write(binary(info))
    light.append(manifest)
    with sums.open('x',encoding='utf8',newline='')as f:
        for p in sorted(light):f.write(assets.sha(p)+'  '+p.relative_to(R).as_posix()+'\n')
    light.append(sums)
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED)as z:
        for f in sorted(light):z.write(f,f.relative_to(R).as_posix())
    with target.with_suffix('.zip.sha256').open('x',encoding='utf8',newline='')as f:f.write(assets.sha(target)+'  '+target.name+'\n')
    print(info,target,assets.sha(target),now(),left(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='early':first(int(sys.argv[2]))
    if sys.argv[1]=='seal':finalize(int(sys.argv[2]))
