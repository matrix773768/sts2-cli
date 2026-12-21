"""Independent kit read-back for every arm and primary budget. No policy model imports."""
from rates import *
from machine import keybytes
from kit.check_pairs import score
def readback(blob):
 return [orjson.loads(r)for r in gzip.decompress(blob).splitlines()]
def run(arm):
 root=OUT/'long'/arm;res=[];raw=loadtest('primary');batch=Batch([z[:2]for z in raw])
 v=batch.visible(list(range(7)),arm[1]=='V')
 assert np.array_equal(v[:,::2],v[:,1::2])
 prefix=[]
 for j in range(7):
  tmp=[]
  for i in range(0,len(raw),2):
   a,b=[keybytes(batch,idx,j,arm[1]=='V',0,128)for idx in (i,i+1)]
   assert a==b
   tmp.append(sha(a+v[j,i].tobytes()))
  prefix.append(tmp)
 groups=[dict(id=g,category=CAT[g%4],family='min'if g%8>=4 else 'max',change=[r[2]for r in raw[4*g:4*g+2]],stable=[r[2]for r in raw[4*g+2:4*g+4]])for g in range(2048)]
 tasks=[('main/b'+str(k),k)for k in ([0]if arm[0]=='N'else BUD)]
 if arm[0]!='N':tasks.append(('ablate/disabled',64))
 for path,b in tasks:
  z=pred(arm,path)
  plan=dict(arm=arm,budget=b,seeds=IDS,groups=groups)
  stem=root/path
  put(stem.with_suffix('.json'),plan)
  lines=[]
  for j,s in enumerate(IDS):
   for k in range(4096):
    digest=sig([prefix[j][k],b,arm,'K0:no query'if b==0 else 'typed stack',128])
    for side in (0,1):
     i=k*2+side;err=int(z['status'][j,i])
     val=unpack(z['answer'][j,i])if not err else None
     lines.append(enc(dict(id=k//2,arm=arm,seed=s,pair=['change','stable'][k%2],side=side,status='failed'if err else 'ok',answer=val,visible=digest,budget=b,calls=int(z['cost'][j,i,0]))))
  file=stem.with_suffix('.jsonl.gz');put(file,b'\n'.join(lines)+b'\n')
  rows=readback(file.read_bytes());ref=score(read(stem.with_suffix('.json')),rows)
  est=paired(z,labels(raw)).mean((0,1))
  assert np.allclose(est,[ref[k]for k in ['change_lo','stable_lo','all4_lo']])
  assert all(ref[k+'_lo']==ref[k+'_hi']for k in ['change','stable','all4'])
  res.append(dict(arm=arm,key=path,K=b,**ref,sha=fh(file)))
  print(now(),arm,path,ref['all4_lo'],flush=True)
 tab('paircheck-'+arm,res)
if __name__=='__main__':
 with job('kit-'+sys.argv[1]):run(sys.argv[1])
