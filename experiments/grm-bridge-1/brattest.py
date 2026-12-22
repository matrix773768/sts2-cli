"""Independent evidence consumer. No experiment scoring/training import."""
from brbase import *
def ledger(k):
 out={}
 for p in sorted((U/'accepted'/k).glob('*.gz')):
  b=read(p)
  for j,r,t in zip(b['tasks'],b['refs'],b['reads'],strict=True):
   assert j[1:3]==r[:2]==[t['seed'],t['arm']]
   assert r[2]==t['path']and r[3]==t['hash']and t['verification']in ['FULL','FULL-prefix']
   assert r[2]not in out
   out[r[2]]=t
 return out
def check_masks(w):
 assert w['steps']==len(w['tape'])and all(v['mask']!=v['action']==w['tape'][v['step']]for v in w['rows'])
def proof(a):
 w=a['world'];check_masks(w)
 assert a['verified']and a['verification']=='FULL'and a['proof']['actual']and a['proof']['outside']
 ct=a['proof']['counts']
 for k in 'bc':assert ct.get(k+'_submitted',0)==ct.get(k+'_passed',0)
 for k,i,limit,n in w['hard']:
  assert i==26121911 and limit==96 and n<=96
 ref=w['act2_milestones']
 for i in (1,2):
  f=[v for v in w['settled']if v['room']=='Boss'and v['boss']==i]
  if f:assert bool(ref[f'boss{i}'])==bool(f[-1]['win'])
 if w['status']=='Truncated':
  assert a['status']=='ActionLimit' and w['steps']==2500
  return None
 won=bool(ref['boss2'])
 assert (a['status']=='Boss2Clear')==won
 assert won or a['status']=='Death'
 return int(won)
def branch_one(p):
 z=read(U/p)
 if 'blocked'in z['r']:return None
 s=z['r']['seed'];t=z['r']['step'];v=z['view'];out=[];events=0;prev=None;bs=[]
 for i,(rel0,h,key)in enumerate(z['refs']):
  file=ROOT/rel0;assert fh(file)==h
  a=read(file);assert a['seed']==s and a['arm']=='L'and a['signature']==key
  y=proof(a);w=a['world'];assert w['tape'][t]==i and sig(w['tape'][:t])==z['prefix']
  r=next(x for x in w['rows']if x['step']==t);d=r['ov']
  if prev is None:prev=[r['ov_pre'],d]
  assert [r['ov_pre'],d]==prev and d['base']==z['r']['base']
  projection=d['candidates'][i]['projection']
  for name,val in projection.items():assert r['ov_post'][name]==v['states'][i][name]==val
  for m in a['model_requests']:
   if m['kind']=='card'and m['step']!=t:assert m['base']==m['choice']
  assert z['labels'][i]['win']==y and z['mask'][i]==(y is not None)
  if U in file.parents:bs.append([rel(file),h])
  out.append(y);events+=len(w['settled'])
 return dict(world=s,prefix=z['prefix'],observed=sum(y is not None for y in out),events=events,y=out,refs=bs)
def sources():
 allseeds=set();summary=[]
 for k in ['fit','discovery','spare','development']:
  verified=ledger(k+'branches');p=U/f'data/{k}.json';index=read(p)
  items=[f'data/{k}/{i:05d}.gz'for i in range(index['rows'])]
  assert [fh(U/f)for f in items]==index['hashes']
  if (U/f'attest/{k}.gz').exists():review=read(U/f'attest/{k}.gz')
  else:
   with ProcessPoolExecutor(3)as pool:review=list(pool.map(branch_one,items,chunksize=4))
   put(U/f'attest/{k}.gz',review)
  good=[v for v in review if v]
  keys={v['world']for v in good}
  assert len(keys)==len(good)and not allseeds.intersection(keys)
  allseeds.update(keys)
  assert {ref:h for v in good for ref,h in v['refs']}=={name:t['hash']for name,t in verified.items()}
  count=Counter(''.join('?'if v is None else str(v)for v in a['y'])for a in good)
  summary.append(dict(section=k,worlds=len(good),legacy=sum(not v['refs']for v in good),visible=sum(v['observed']for v in good),allKnown=sum(v['observed']==4 for v in good),mixed=sum('1'in k0 and '0'in k0 and '?'not in k0 for k0 in count.elements()),allWin=count['1111'],allLost=count['0000'],executed=len(verified),battles=sum(v['events']for v in good)))
  print(summary[-1],now())
 assert len(allseeds)==2816 and not allseeds.intersection(ids('pilot')+ids('practice')+ids('natural')+ids('menu')+ids('growth'))
 tab('branch-reaudit',summary)
def reassemble_plan(k,i):
 pr=read(U/f'proof/{k}/{i:05d}.gz');p=U/f'tasks/{k}/{i:05d}.gz'
 f=U/f'fights/{k}/{i:05d}.gz';assert bind(f)==pr['ref']and fh(p)==pr['plan']
 d=read(p);track=read(f)
 assert track['plan']==pr['plan']and len(track['rows'])==len(pr['receipts'])==pr['total']
 obs={};all0=set();mask=Counter()
 for r,entry in zip(track['rows'],pr['receipts']):
  g,j=r['g'],r['k'];group=d['groups'][g];t=group['targets'][j]
  assert r['proof']=='FULL'and len(r['actual'])==len(r['proofs'])==64
  for ty in 'bc':assert r['counts'].get(ty+'_passed',0)==r['counts'].get(ty+'_submitted',0)
  assert [r['req'],r['boundary']]==entry[:2]
  win,end,spent=entry[2];assert win==(end>0)and end==r['end']and win==r['win']and spent==r['spent']
  for name in r['n']:
   assert (g,j,name)not in obs
   target,=[a for a in group['styles']if a['name']==name]
   prefix=target['base'];it=prefix['rp6']['items']
   assert prefix['origin']==d['summary']['source']['seed']and it[0]['step']==len(prefix['prefix'])
   seed0,key0=t['key']
   query=dict(**prefix,bv8=True,act2_standard=it[0]['act']==2,seed=seed0,key=key0,enc=t['enc'],hp=t['hp'])
   assert sig(query)==r['req']
   loss=target['state']['hp'if t['hp']=='actual'else'max']-end
   assert r['net']==loss
   blocked=t['hp']=='full'and spent>0
   assert bool(r['mask'])==blocked
   obs[g,j,name]=None if blocked else (loss,int(not win))
   mask[r['mask']]+=1
   all0.add(tuple(t['key']))
 assert len(obs)==sum(len(g['targets'])*len(g['styles'])for g in d['groups'])
 return d,obs,len(track['rows']),all0,mask
def validate_panels(ks):
 keys=set();summary=[]
 for k,n in ks:
  use=0;neg=0;logical=0;missing=0;mask=Counter();begin=time.monotonic()
  rows=[]
  for i in range(n):
   d,obs,count,ids0,c=reassemble_plan(k,i)
   assert not keys.intersection(ids0);keys.update(ids0)
   neg+=sum(w is not None and w[0]<0 for w in obs.values())
   mask.update(c);missing+=int(not count);logical+=len(obs);use+=count
   if k.endswith('Growth'):
    z=d['summary']['source'];assert len(d['groups'])==len(z['suffixes'])==4
    for g,v in enumerate(d['groups']):
     ii={x['name']:x['base']['rp6']['items']for x in v['styles']}
     for a in ['A0','S0','Ah','Sh','Ar','Sr']:assert ii[a][0]['pick']==(3 if a[0]=='S'else z['take'])
     assert ii['Ar'][1]['pick']==ii['Sr'][1]['pick']==z['opportunity'][g]
     for a in ['Ah','Sh']:
      assert [x['step']for x in ii[a][1:]]==z['suffixes'][g]
     if k=='growthGrowth'and g==0:
      assert all([x['step']for x in ii[arm][1:]]==z['suffixes'][0]for arm in ARMS)
     for x in v['styles']:
      for ix,(_,ptr)in zip(x['base']['rp6']['items'],x['evidence']):
       if ptr is not None:assert d['moves'][ptr]['choice']==ix['pick']
   rows.append(dict(index=i,seed=d['summary']['source']['seed'],labels=[[g,j,name,val]for (g,j,name),val in sorted(obs.items())]))
  put(U/f'attest/{k}-labels.gz',rows)
  summary.append(dict(section=k,n=n,physical=use,logical=logical,negative=neg,blocked=missing,censored=sum(c for key,c in mask.items()if key),seconds=time.monotonic()-begin))
  print(summary[-1],now())
 tab('reaudit-'+ks[0][0],summary)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='branches':sources()
  elif sys.argv[1]=='training':validate_panels([('fit',2048),('fitGrowth',512)])
  elif sys.argv[1]=='held':validate_panels([('menu',1024),('growthGrowth',512)])
  else:raise ValueError('scope')
