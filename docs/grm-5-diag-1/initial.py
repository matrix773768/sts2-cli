from core import *
def run():
 assert not D.exists()
 base=protected();assert base['head']=='2b2da61c0902f83154bf0908c451bab19f0922d4'
 assert all(Path('initial-'+k+'.log').exists()for k in ['verify','test_kit','audit','panels'])
 for k in ('audit','panels'):assert Path('initial-'+k+'.log').read_text('utf8').strip()==Path(k+'.txt').read_text('utf8').strip()
 local=['world.py','machine.py','mentor.py','driver.py','policy.py','train5.py','split.json','dedup.json','weights.json']+['tables/'+v+'.csv'for v in ['learning','by_group','primary-curve','paired-retention','symbolic','old-checks']]
 ext=['parent.npz','sealed/primary.gz','curriculum/dev2.gz']+[f'curriculum/train{j}.gz'for j in range(4)]
 for a in ARMS:
  ext.extend([f'train/{a}/{s}.pt'for s in STAGES+['L3/u00000']]+[f'test/{a}/main/b64.npz'])
  for stage in STAGES:
   l,u=stage.split('/u');ext.append(f'test/{a}/curve/{l[1:]}_{int(u)}_primary_64.npz')
 results=build(source)
 assert results['old']==unpack(parent('sealed/primary.gz'))
 for k,r in results.items():assert k+' '+sig(r)in Path('panels.txt').read_text('utf8').splitlines()
 results['dev']=unpack(parent('curriculum/dev2.gz'))[:384]
 p=controller()
 D.mkdir(parents=True)
 dig={k:put(D/(k+'.json.gz'),v)for k,v in results.items()}
 put(D/'ops.json',p.OPS)
 put('inputs.json',dict(base=base,start=START.isoformat(),health=safety(),zip='7ec4641513c592568c839b11352b90c4eb54a13aa1c17cb2b4bccc6df8d1f0f0',python=sys.version,platform=platform.platform(),numpy=np.__version__,torch=p.torch.__version__,threads=p.torch.get_num_threads(),panels=dig,source={k:fh(source(k))for k in local},external={k:fh(parent(k))for k in ext}))
 anchor(p,results)
def anchor(p,results):
 prior=[]
 def weights(n):return sha(b''.join(w.detach().numpy().tobytes()for w in n.parameters()))
 for a in ARMS:
  x=weights(loadnet(p,a,'L3/u00000'))
  for i,s in enumerate(STAGES):
   net=loadnet(p,a,s);h=weights(net)
   if not i:assert h==x
   z=evaluate(p,net,results['old'][:128]);oldcheck(a,s,z)
   prior.append(dict(arm=a,stage=s,param=h,L3start=x if i==0 else '',matched=896,correct4=z['hit'].reshape(7,32,4).all(2).sum()))
  print(now(),a,'old OK')
 table('prior',prior)
if __name__=='__main__':
 with job('anchor'):
  if D.exists():
   assert Path('inputs.json').exists()
   inputs();old=frozen('old');assert old==unpack(parent('sealed/primary.gz'))
   anchor(controller(),dict(old=old))
  else:run()
