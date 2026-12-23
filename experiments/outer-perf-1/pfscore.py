"""Second arithmetic path, includes the handoff's offline scorer. No work is started."""
from pfdesign import *
import importlib.util
from pfcheck import job,meter
def native():
 root=E/'combat-explore-0/results/manifest.json'
 old={x['path']:x['sha256']for x in read(root)['engines']}
 extra=[x for x in old if Path(x).name in ('rep22_act2_proof.exe','retracer.exe')]
 assert len(extra)==2
 meta=read(X/'identity.json');expected={W/k:v for k,v in meta['pins'].items()if k.endswith('.exe')}
 expected.update({A/k:old[k]for k in extra})
 manifests=Counter()
 for d in (Q/'arms').iterdir():
  for p in (d/'slots').glob('*/*.json'):
   if p.name=='worker.json':continue
   row=read(p)
   if row['exe']=='ver':continue
   f=Path(row['exe']);assert f in expected,f
   manifests[f]+=1
 assert all(A/key in manifests for key in extra)
 for f in expected:assert fh(f)==expected[f],f
 xl=list((Y/'fits').glob('n*/*/result.json'));assert len(xl)==66,len(xl)
 return dict(traced={p.relative_to(W).as_posix():dict(hash=h,starts=manifests[p])for p,h in expected.items()},
    additional=bind(root,W),XL=66,BV9=read(B/'status.json')['state'])
def score():
 a=read(Q/'design/paired.json');assert a['code']==code() and a['ids']==fh(X/'roster.gz')
 order=a['reason']['order'];assert order==['BC','CB','CB','BC']
 entries=[(i,arm)for i,k in enumerate(order,1)for arm in k]
 assert [x[0]for x in a['sequence']]==[arm+str(i)for i,arm in entries]
 times=defaultdict(list);seq=[];prev=0;used=set()
 for i,k in enumerate(order,1):
  ab={g:audited(g+str(i))for g in k}
  ratio=pairs(ab['B'],ab['C'])
  panel=plans()['pair'+str(i)]
  assert len(panel)==len(set(panel))==256 and not used.intersection(panel)
  used.update(panel)
  for g in k:
   tag=g+str(i);z=ab[g]['summary'];b=read(run_path(tag)/'start.json')
   assert b['design']==fh(Q/'design/paired.json')and b['keys']==panel and b['sequence']==z['source']==sig(panel)
   assert [v['seed']for v in ab[g]['worlds']]==panel
   assert b['config']==next(x[2]for x in a['sequence']if x[0]==tag)
   m,=ab[g]['jobs']
   assert m==job(meter(tag)[0])and m['start']>prev;prev=m['end']
   times[g].append(z)
   blocks=ab[g]['blocks'];assert len(blocks)==2
   t=blocks[-1]['end']-blocks[0]['first'];assert t==z['seconds']
   assert sum(x['ok']for x in blocks)==z['n']
   seq.append(dict(pair=str(i),order=k,arm=g,panel=z['source'],config=z['digest'],semantics=z['semantics'],issued=z['issued'],qualified=z['n'],unresolved=z['unresolved'],seconds=t,audit='PASS'))
 def ratio(mask,column):
  b,c=[sum(z[column]for i,z in enumerate(times[g])if order[i]in mask)for g in 'BC']
  return 100*(b/c-1)
 f=X/'tables/measured.csv'
 if not ARC:table(f,seq)
 spec=importlib.util.spec_from_file_location('pf_arithmetic',X/'handoff/paired.py')
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 with f.open(encoding='utf-8-sig',newline='')as stream:rep=mod.summarize(csv.DictReader(stream))
 for k in ('BC','CB'):
  assert abs(rep['by_order'][k]['speedup_pct']-ratio([k],'seconds'))<1e-8
 assert abs(rep['overall']['speedup_pct']-ratio(order,'seconds'))<1e-8
 d=compare('P','repeat')['ratio'];noise=100*(max(d,1/d)-1)
 eligible=all(ratio([x],'seconds')>0 for x in set(order))and ratio(order,'seconds')>noise
 pick='C'if eligible else 'B'
 return dict(report=rep,noise_pct=noise,full_gain=ratio(order,'full'),cost_gain=ratio(order,'cpu'),eligible=eligible,choice=pick,
  config=times[pick][0]['config'],worst={g:max(times[g],key=lambda z:z['seconds'])['tag']for g in 'BC'},source=fh(Q/'design/paired.json'))
def main(cmd):
 if cmd=='read':
  a=score()
  assert a==read(X/'selection.json')
  print(a);return
 with writer():
  verify()
  if cmd=='verify':
   z=native();put(Q/'design/children.json',z)
   print('native',len(z['traced']),'XL',z['XL']);return
  assert cmd=='lock'
  a=score();put(X/'selection.json',a)
  print('paired decision',a)
  plan([('steady','steady',a['config'])],'sustain','2176 roots, delivery after actual 16-block recycle. Eligibility is provisional pending long run, reverse cold replay and recovery.',dict(result=fh(X/'selection.json'),children=native()))
if __name__=='__main__':main(sys.argv[1])
