"""Self-contained file manifest and double-pass checksum. Only writes one release namespace."""
from pobase import *
from concurrent.futures import ThreadPoolExecutor
import zipfile
PROJECT='combat-por-1-night';DOC='docs/'+PROJECT;SRC='experiments/'+PROJECT
HEAVY=Q;ARCHIVE=X/(PROJECT.upper()+'.zip')
def inventory():
 assert not ARC and not(HEAVY/'closed.json').exists()
 t=time.time()
 gate()
 paths=[]
 import stat
 for base,ds,fs in os.walk(HEAVY,onerror=lambda e:(_ for _ in ()).throw(e)):
  folder=Path(base)
  assert not folder.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
  for name in fs:
   p=folder/name
   assert not p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT and p.suffix!='.partial'
   if p!=HEAVY/'inventory.json.gz':paths.append(p)
 paths.sort()
 assert len(paths)>50000
 print('scan',now(),len(paths),flush=True)
 def item(p):return [p.relative_to(HEAVY).as_posix(),p.stat().st_size,fh(p)]
 m=HEAVY/'inventory.json.gz'
 with ThreadPoolExecutor(5)as pool:
  rows=[]
  for i in range(0,len(paths),4096):
   rows.extend(pool.map(item,paths[i:i+4096]))
   if i%32768==0:print('digest',len(rows),now(),health()['free'],flush=True)
 put(m,rows)
 assert read(m)==rows
 def again(row):
  name,n,h=row;p=HEAVY/name
  z=hashlib.sha256()
  with p.open('rb')as f:
   for chunk in iter(lambda:f.read(131072),b''):z.update(chunk)
  assert p.stat().st_size==n and z.hexdigest()==h,p
 with ThreadPoolExecutor(4)as pool:
  for i in range(0,len(rows),4096):
   list(pool.map(again,rows[i:i+4096]))
   if i%32768==0:print('independent digest',i,now(),health()['free'],flush=True)
 sizes=Counter();counts=Counter()
 for k,n,h in rows:
  parent=k.split('/')[0];sizes[parent]+=n;counts[parent]+=1
 gate()
 z=dict(state='CLOSED',project=PROJECT,head=git('rev-parse','HEAD'),stop=now(),seconds=time.time()-t,inventory=bind(m,Q),files=len(paths),
        bytes=sum(sizes.values()),count=counts,parts=sizes,base=HEAVY.relative_to(A).as_posix(),resources=health(),
        identity=fh(HEAVY/'identity.json'),audit=fh(X/'audit.json'),status='complete',frozen=True)
 put(HEAVY/'closed.json',z);put(X/'closed.json',(HEAVY/'closed.json').read_bytes())
 print('closed',len(rows),z['bytes'],z['stop'],flush=True)
def members():
 o={}
 for f in sorted(X.glob('*')):
  if not f.is_file() or f.name in ['SEAL.json','MANIFEST.json',ARCHIVE.name,ARCHIVE.name+'.sha256']:continue
  if f.suffix not in ('.py','.rs','.svg','.md','.csv','.json','.jsonl','.gz','.sha256','.html'):continue
  if f.suffix=='.py':compile(f.read_text(encoding='utf-8'),str(f),'exec')
  if f.name=='COMBAT-POR-1-NIGHT.md':
   o['docs/research-ledger/COMBAT-POR-1-NIGHT.md']=f.read_bytes()
   continue
  path=SRC if f.suffix in ('.py','.rs')or f.name=='README.md'else DOC
  o[path+'/'+f.name]=f.read_bytes()
 for p in (Q/'build/p10/overlay').iterdir():
  if p.name=='por.rs':o[SRC+'/p10/por.rs']=p.read_bytes()
  else:assert p.read_bytes()==o[SRC+'/'+p.name]
 assert o[SRC+'/por.rs']!=o[SRC+'/p10/por.rs']
 for folder in ('handoff','live','tables','charts'):
  for p in sorted((X/folder).rglob('*')):
   if not p.is_file():continue
   assert p.suffix not in ('.pyc','.bin','.pt','.exe','.dll')and not p.is_symlink()
   v=p.read_bytes()
   k=DOC+'/'+p.relative_to(X).as_posix()
   if p.suffix=='.csv'and len(v)>250000:v=gzip.compress(v,compresslevel=7,mtime=0);k+='.gz'
   o[k]=v
 for k in (DOC,SRC):o[k+'/.gitattributes']=b'* -text\n'
 for h,n in [t.split()for t in (X/'handoff/SHA256SUMS').read_text('utf8').splitlines()]:assert sha(o[DOC+'/handoff/'+n])==h
 assert 'docs/research-ledger/COMBAT-POR-1-NIGHT.md' in o
 assert DOC+'/REPORT.md'in o and SRC+'/README.md'in o
 return o
def package():
 assert not ARC and (HEAVY/'closed.json').read_bytes()==(X/'closed.json').read_bytes()
 o=members()
 manifest=raw([[k,len(v),sha(v)]for k,v in sorted(o.items())])
 o[DOC+'/MANIFEST.json']=manifest
 seal=raw(dict(inventory=fh(X/'closed.json'),light=sha(manifest),count=len(o)-1,bytes=sum(map(len,o.values())),project=PROJECT))
 o[DOC+'/SEAL.json']=seal
 f=io.BytesIO()
 with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED)as z:
  for k,v in sorted(o.items()):
   a=zipfile.ZipInfo(k,date_time=(2026,1,1,0,0,0));a.compress_type=zipfile.ZIP_DEFLATED
   z.writestr(a,v)
 data=f.getvalue()
 assert max(map(len,o.values()))<8_000_000 and len(data)<14_000_000
 with zipfile.ZipFile(io.BytesIO(data))as z:
  assert z.testzip()is None and len(z.filelist)==len(o)and all(z.read(k)==v for k,v in o.items())
 for k,v in o.items():
  p=R/k
  assert (R/DOC in p.resolve().parents or R/SRC in p.resolve().parents or p.resolve()==R/'docs/research-ledger/COMBAT-POR-1-NIGHT.md')and not p.is_symlink()
  if p.exists():assert p.read_bytes()==v,p
 for k,v in o.items():
  p=R/k
  if not p.exists():
   p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb')as out:out.write(v)
  assert p.read_bytes()==v
 for k,v in [(ARCHIVE,data),(X/(ARCHIVE.name+'.sha256'),(sha(data)+'  '+ARCHIVE.name+'\n').encode()),(X/'MANIFEST.json',manifest),(X/'SEAL.json',seal)]:
  if not k.exists():put(k,v)
  assert k.read_bytes()==v
 print('packed',len(o),len(data),sha(data))
def test():
 root=R/DOC
 d=read(root/'SEAL.json');m=root/'MANIFEST.json'
 assert d['inventory']==fh(HEAVY/'closed.json')==fh(root/'closed.json') and d['light']==fh(m)and d['count']==len(read(m))
 for k,n,h in read(m):
  p=R/k;assert p.stat().st_size==n and fh(p)==h,k
  if k.endswith('.py'):compile(p.read_text('utf-8'),k,'exec')
 for k,v in read(HEAVY/'identity.json')['pins'].items():
  p=(root/'handoff'/k.split('handoff/')[1])if k.startswith('COMBAT-POR-1-NIGHT/handoff/')else W/k
  assert fh(p)==v,k
 r=read(root/'closed.json')
 assert fh(resolve(r['inventory'],HEAVY))==r['inventory']['hash']
 assert r['audit']==fh(root/'audit.json')
 assert r['files']==len(read(HEAVY/'inventory.json.gz'))
 from poaccept import verify_plan
 verify_plan()
 print('verified',d['count'],d['light'])
def gate():
 verify()
 assert not paused()and read(X/'audit.json')['review']=='PASS'
 assert read(X/'audit.json')['jobs']['active_after']==0
 assert read(X/'audit.json')['history']==fh(U/'snapshots/n32768.gz')
 assert fh(X/'identity.json')==fh(Q/'identity.json')
 from poaccept import verify_plan
 plan=verify_plan()
 assert len(plan['steps'])==38 and all((Q/'review'/a['tag']/'done.json').exists()for a in plan['steps'])
 assert read(Q/'progress.json')['phase']=='reviewed'and read(Q/'progress.json')['audit']==fh(X/'audit.json')
 for p in (Q/'meter').glob('*.jsonl'):
  row=orjson.loads(p.read_bytes().splitlines()[-1])
  assert not row['active']and row['drained']
 with writer():pass
if __name__=='__main__':{'inventory':inventory,'package':package,'test':test}[sys.argv[1]]()
