"""Diagnostic seal. A continuation must open another run and reuse this prefix read-only."""
from base2 import *
import zipfile
from concurrent.futures import ThreadPoolExecutor
docs='docs/grm-research-2';scripts='experiments/grm-research-2'
ZIP=X/'GRM-RESEARCH-2.zip'
def inventory():
 assert not ARC and not (U/'closed.json').exists()
 t=time.perf_counter();base=guard();assert snap()==read(X/'baseline.json')
 for name in X.glob('*.sha256'):lock(name.stem)
 assert read(X/'cost.json')['ac']==1 and (X/'audit-confirm.json').exists()
 assert fh(A/lock('streams')['original']['path'])==lock('streams')['original']['sha256']
 for code in X.glob('*.py'):compile(code.read_text('utf-8'),code.name,'exec')
 a=Counter(z['start']['pid']for z in log('jobs')if 'start'in z)
 b=Counter(z['end']['pid']for z in log('jobs')if 'end'in z)
 assert a==b
 for line in (H/'SHA256SUMS').read_text('utf8').splitlines():
  h,k=line.split();assert fh(H/k)==h
 paths=sorted(p for p in U.rglob('*')if p.is_file()and p!=U/'inventory.json.gz')
 assert all(p.suffix!='.partial'and not p.is_symlink()for p in paths)
 def check(p):
  assert p.stat().st_size<350000000
  return [rel(p),p.stat().st_size,fh(p)]
 with ThreadPoolExecutor(6)as pp:rows=list(pp.map(check,paths))
 m=U/'inventory.json.gz';put(m,rows)
 assert rows==read(m)
 # second pass over all receipts & files using a separate streaming digest
 def again(r):
  k,n,h=r;a=hashlib.sha256()
  with (U/k).open('rb')as f:
   for part in iter(lambda:f.read(1048576),b''):a.update(part)
  assert (U/k).stat().st_size==n and a.hexdigest()==h
 with ThreadPoolExecutor(5)as pp:list(pp.map(again,rows))
 counts=Counter();sizes=Counter()
 for k,n,h in rows:counts[k.split('/')[0]]+=1;sizes[k.split('/')[0]]+=n
 assert counts['race']+counts['parity']==read(X/'cost.json')['totals']['games']
 assert snap()==read(X/'baseline.json')and guard()['free']>110.e9
 stop=dict(base=HEAD,status='GRM_RESEARCH_2_COMPLETE_FROZEN',started=CLOCK['t0'],ended=now(),inventory=bind(m),files=len(rows),bytes=sum(sizes.values()),count=counts,parts=sizes,checked_seconds=time.perf_counter()-t,at=guard(),elapsed=elapsed(),jobs=sum(a.values()),stopped=True,confirmation=fh(X/'confirm.json'),scores=fh(X/'confirm-summary.json'),audit=fh(X/'audit-confirm.json'),streams=fh(X/'streams.json'),ledger=fh(X/'cost.json'),native=lock('streams')['original'],reserved_lineage=lock('streams')['engines'],observer=lock('observer')['binary'],assets=U.relative_to(A).as_posix())
 put(U/'closed.json',stop)
 put(X/'closed.json',(U/'closed.json').read_bytes())
 print('sealed external',len(rows),stop['bytes'],stop['ended'],elapsed())
def members():
 data={}
 for q in sorted(X.iterdir()):
  if not q.is_file()or q.name in ['MANIFEST.json','SEAL.json',ZIP.name,ZIP.name+'.sha256']:continue
  if q.suffix not in ('.rs','.py','.svg','.md','.csv','.json','.jsonl','.gz','.sha256','.gitattributes'):continue
  parent=scripts if q.suffix in ('.rs','.py')or q.name=='README.md'else docs
  data[parent+'/'+q.name]=q.read_bytes()
 for folder in ('handoff','tables'):
  for p in sorted((X/folder).rglob('*')):
   if p.is_file():
    assert p.suffix not in ('.pyc','.bin')
    v=p.read_bytes()
    k=docs+'/'+p.relative_to(X).as_posix()
    if p.suffix=='.csv' and len(v)>85000:
     z=gzip.compress(v,compresslevel=7,mtime=0);assert gzip.decompress(z)==v
     data[k+'.gz']=z
    else:data[k]=v
 for folder in (docs,scripts):data[folder+'/.gitattributes']=b'* -text\n'
 return data
def zipcheck(paths):
 with zipfile.ZipFile(ZIP)as z:
  assert sorted(z.namelist())==sorted(paths)
  for k,b in paths.items():assert z.read(k)==b
 return fh(ZIP)
def allfiles():
 return {**members(),docs+'/MANIFEST.json':(X/'MANIFEST.json').read_bytes(),docs+'/SEAL.json':(X/'SEAL.json').read_bytes()}
def publish():
 assert snap()==read(X/'baseline.json')and not (R/docs).exists()and not (R/scripts).exists()
 assert fh(X/'closed.json')==fh(U/'closed.json')
 for name in X.glob('*.sha256'):lock(name.stem)
 m=members()
 assert {'REPORT.md','METHOD.md','README.md'}<={p.name for p in X.glob('*.md')}and all(len(x)<4500000 for x in m.values())
 assert left()>60 and health()['ac']==1 and health()['free']>110.e9
 inventory={q:sha(v)for q,v in m.items()}
 put(X/'MANIFEST.json',inventory);put(X/'SEAL.json',dict(manifest=fh(X/'MANIFEST.json'),closed=fh(U/'closed.json'),head=HEAD,at=now(),status='RESEARCH_ONLY',files=len(m),input_zip='e88e879c5f8c94993776acf863c5c9244d0e25d92255eb377bfaeb8331530312'))
 paths=allfiles()
 with zipfile.ZipFile(ZIP,'x',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
  for k,b in paths.items():z.writestr(k,b)
 with Path(str(ZIP)+'.sha256').open('x',encoding='ascii')as f:f.write(zipcheck(paths)+'  '+ZIP.name+'\n')
 for folder in [docs,scripts]:
  target=R/folder;tmp=target.with_name(target.name+'.assembling')
  assert target.parent.resolve()in [R/'docs',R/'experiments']and not target.exists()and not tmp.exists()
  tmp.mkdir()
  for k,b in paths.items():
   if not k.startswith(folder+'/'):continue
   q=tmp/Path(k).relative_to(folder);assert tmp in q.resolve().parents;q.parent.mkdir(parents=True,exist_ok=True)
   with q.open('xb')as f:f.write(b)
   assert q.read_bytes()==b
  tmp.rename(target)
 print(len(paths),sum(map(len,paths.values())),ZIP.stat().st_size,fh(ZIP))
def staged():
 spec=read(X/'baseline.json');new=snap()
 assert new['head']==HEAD and new['pins']==spec['pins']
 assert sorted(v for v in new['dirty'].splitlines()if v.startswith('??'))==sorted(spec['dirty'].splitlines())
 files0=allfiles()
 assert sorted(files0)==sorted(git('diff','--cached','--name-only','-z').rstrip('\0').split('\0'))
 assert zipcheck(files0)==Path(str(ZIP)+'.sha256').read_text().split()[0]
 objs=git('ls-files','--stage','-z','--',docs,scripts).rstrip('\0').split('\0')
 assert len(objs)==len(files0)
 for m in objs:
  meta,k=m.split('\t',1);mode,h,n=meta.split()
  v=files0[k];assert mode=='100644'and n=='0'and (R/k).read_bytes()==v
  assert hashlib.new('sha1',b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()==h,k
 assert git('diff','--cached','--check')==''
 print(len(files0),'files verified',health()['free']/1e9,now())
if __name__=='__main__':dict(inventory=inventory,publish=publish,staged=staged)[sys.argv[1]]()
