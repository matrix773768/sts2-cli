"""Exclusive closure of one new asset subtree only."""
from pathlib import Path
import sys,os,hashlib,json,shutil,gzip,time,zipfile,datetime
H=Path(__file__).resolve().parent
W=next(x for x in H.parents if (x/'sts2-rep').is_dir())
A=W/'sts2-assets'
sys.path.insert(0,str(W/'sts2-rep/tools'))
import research_assets as manager
def raw(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def sha(p):return manager.sha(p)
def seal(task,repo):
    assert task=='combat-deep-lethal-1'
    d=A/'experiment-logs'/task/'run01'
    e=repo/'experiments'/task;r=repo/'docs'/task
    assert d.resolve()==d and not any((d/q).exists()for q in ('closed.json','lock.json','dev-closed.json'))
    assert (r/'REPORT.md').is_file() and (e/'README.md').is_file()
    assert not list(d.rglob('*.partial'))
    start=datetime.datetime.now().astimezone().isoformat()
    items=[];skipped=0;recover=0;long=0
    for f in sorted(d.rglob('*')):
        if not f.is_file():continue
        assert f.resolve()==f and not f.is_symlink()
        rel=f.relative_to(d).as_posix()
        if rel.startswith(('build/target/','build/cargo-home/'))or '/work/'in rel:
            skipped+=f.stat().st_size;continue
        kind='rebuild'if rel.startswith('build/') and not rel.endswith(('meta.json','.exe'))else 'protected'
        x=manager.entry(f);items.append(dict(x,role=kind))
        if kind=='protected':long+=x['size']
        else:recover+=x['size']
    file=d/'dev-assets.jsonl.gz'
    with file.open('xb')as out:out.write(gzip.compress(b''.join(raw(z)+b'\n'for z in items),compresslevel=6,mtime=0))
    check=manager.entry(file)
    data=gzip.decompress(manager.verify(check).read_bytes()).splitlines()
    for row,expected in zip(data,items,strict=True):
        v=json.loads(row);assert v==expected;manager.verify(v)
    light={f.relative_to(repo).as_posix():sha(f)for p in (e,r)for f in sorted(p.rglob('*'))if f.is_file()}
    close=dict(task=task,scope='development only',acceptance='paused',at=start,complete=datetime.datetime.now().astimezone().isoformat(),index=check,files=len(items),
       protected=long,rebuildable=recover,private_cache=skipped,light=light,freed=0,free=shutil.disk_usage(d).free,
       purpose='研究固定战原生重放与独立冷复核。无训练、部署或自然开局。',base=json.loads((d/'open.json').read_bytes()),
       keep='保护名单、二进制、证据、原始终局、事故与复核索引。源码副本可由父版及补丁重建。仅私有编译缓存和工作临时目录列为可退役候选，本轮不删。')
    with (d/'dev-closed.json').open('xb')as out:out.write(raw(close))
    manifest=dict(experiment=task,version=1,root=d.relative_to(A).as_posix(),training=0,files=dict(seal=manager.entry(d/'dev-closed.json'),index=check),
            protected=long,rebuildable=recover,cache=skipped,files_count=len(items),
            total_bytes=sum(f.stat().st_size for f in d.rglob('*')if f.is_file()),release_bytes=0)
    for v in manifest['files'].values():manager.verify(v)
    with (e/'manifest.json').open('xb')as out:out.write(raw(manifest))
    files=sorted(f for p in (e,r)for f in p.rglob('*')if f.is_file())
    sums=r/'SHA256SUMS.txt'
    with sums.open('x',encoding='utf8')as out:
        for f in files:out.write(sha(f)+'  '+f.relative_to(repo).as_posix()+'\n')
    target=W/'CombatLab25'/(task.upper()+'-dev-results.zip')
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED)as z:
        for f in files+[sums]:z.write(f,f.relative_to(repo).as_posix())
    with zipfile.ZipFile(target)as z:
        assert z.testzip()is None
        for f in files+[sums]:assert z.read(f.relative_to(repo).as_posix())==f.read_bytes()
    target.with_suffix('.zip.sha256').write_text(sha(target)+'  '+target.name+'\n','utf8')
    print(manifest,target,sha(target))
if __name__=='__main__':seal(sys.argv[1],Path(sys.argv[2]).resolve())
