"""Stage gates. Development uses the common-grid rule fixed before main issue."""
from base import *
def dev():
 p=codecheck('plan');n=p['ns'];chosen=[]
 assert all(not path('public',c).exists()for c in roster('main'))
 gate=codecheck('issued-dev');dev=names('dev');data=[];hashes={}
 for c in dev:
  f=path('scores/dev',c);h=path('pred/dev',c);a=load(f)
  assert block(f)['submission']==fh(h)
  hashes[c]=[fh(f),fh(h)]
  data.append(a)
 keys=data[0]['arms'].tolist();assert len(keys)==n*(1+len(p['doses'])*len(p['levels'])*3)
 assert all(i['arms'].tolist()==keys for i in data)
 hist=np.concatenate([v['table']for v in data]);layer=np.concatenate([v['layer']for v in data])
 r=hist[:,:,0]
 wins=(r>0)&(r<=32)&(hist[:,:,2]==128)
 def by(g,arm,dose):
  return [keys.index('E'+str(j)if arm=='E'else f'{arm}{j}-{dose}-{g:.2f}')for j in range(n)]
 for v in p['levels']:
  ix=sum([by(v,s,1024)for s in 'DFG'],[])
  chosen.append(dict(scale=v,hit=wins[:,ix].sum().item(),n=wins[:,ix].size,rate=wins[:,ix].mean().item()))
 scale=max(chosen,key=lambda x:(x['hit'],-x['scale']))['scale']
 per=[];rows=[]
 for dose in p['doses']:
  for m in ARMS:
   ix=by(scale,m,dose)
   for group in ['IMVU','MV',*LAYERS]:
    select=np.isin(layer,[LAYERS.index(k)for k in group])
    y=wins[select][:,ix];cost=r[select][:,ix];cost=np.where((cost>0)&(cost<=32),cost,32)
    rows.append(dict(arm=m,dose=dose,layer=group,scale=scale,n=y.size,hit=y.sum(),rate=y.mean(),paid=cost.sum()))
    for j in range(n):
     per.append(dict(arm=m,dose=dose,layer=group,seed=SEEDS[j],hit=y[:,j].sum(),n=len(y),rate=y[:,j].mean()))
 table('development',rows);table('development-seed',per);table('development-choice',chosen)
 signed('selection',dict(at=now(),scale=scale,options=chosen,dev=hashes,files=filegroup('plan.json freeze3.py issued-dev.json judged-dev.json tables/development.csv tables/development-choice.csv tables/development-seed.csv')))
 print('selected',scale,chosen)
def commit():
 p=codecheck('plan');d=codecheck('selection');t=codecheck('issued-train')
 assert len(t['targets'])==16
 assert all(not path('public',c).exists()for c in roster('main'))
 assert not path('generic-public','analysis').exists()
 assert protect()==js('baseline.json')['protection']
 assert not (D/'scores/main').exists()
 models={}
 for i in range(p['ns']):
  A0=readtab('adapt-pretrain'+str(i))
  for q in p['doses']:
   if not q:continue
   ab=[v for v in A0 if int(v['dose'])==q]
   assert len(ab)==3 and len({x['order']for x in ab})==1 and all(x['end_base']==x['start_base']for x in ab if x['arm']!='D')
  z=js('pre-pretrain'+str(i)+'.json')
  for a in 'FG':
   assert sum(b['generated']for b in z[a]['log'])==p['npre']
   assert z[a]['log'][-1]['step']==p['npre']//256
   for stage in range(9):
    f=D/f'pre/pretrain/{i}/{a}/{stage}.pt';models[f.relative_to(D).as_posix()]=block(f)['hash']
  for a in 'DFG':
   for q in p['doses']:
    if not q:continue
    f=D/f'adapt/pretrain/{i}/{a}/{q}.pt';models[f.relative_to(D).as_posix()]=block(f)['hash']
  f=path('native','E'+str(i));models[f.relative_to(D).as_posix()]=fh(f)
 assert fh(D/'native/engine.dll')==js('baseline.json')['parent_dll']
 libs=p['files']|filegroup('inference.py weights.py freeze3.py selectstats.py plan.json issued-train.json issued-dev.json selection.json')
 signed('freeze',dict(at=now(),models=models,files=libs,scale=d['scale'],ns=p['ns'],seeds=p['seeds'],tier=p['tier'],expected=names('main'),
    modes=['R','I','M','I0','M0'],primary='K32 G-D average MV; G-E on I and U > -3 pp at lower 95%, 10000 blocks',main_dose=1024))
 print('frozen',now(),p['tier'],len(models),fh('freeze.json'))
def panel():
 f=codecheck('freeze')
 a=path('generic-public','analysis');b=path('generic-private','analysis')
 assert block(b)['input']==fh(a)and not (D/'outputs/analysis').exists()
 signed('analysis-gate',dict(at=now(),public=fh(a),private=fh(b),files=filegroup('freeze.json synth.py')))
def close():
 f=codecheck('freeze');m=codecheck('issued-main');qa=codecheck('analysis-gate')
 for k,h in f['models'].items():assert fh(D/k)==h
 assert not (D/'scores/main').exists()and not (X/'unblind.json').exists()
 assert fh(path('generic-private','analysis'))==qa['private']
 q=js(X/'generic-main.json');role=js(X/'roles-main.json')
 assert len(q['files'])==45
 for k,h in q['files'].items():assert block(path('outputs/analysis',k))['hash']==h
 a={}
 for c in names('main'):
  roles=path('roles/main',c)
  assert role['files'][c]==fh(roles)and block(roles)['input']==m['world'][c]['public']
  k=block(path('pred/main',c))
  assert k['public']==m['world'][c]['public']and k['roles']==fh(roles)
  a[c]=k['hash']
 assert len(a)==len(f['expected'])and list(a)==f['expected']
 assert fh(D/'private/roster-main.csv')==m['roster']
 signed('submission',dict(at=now(),main=a,qa=q['files'],files=filegroup('roles-main.json generic-main.json issued-main.json analysis-gate.json freeze.json')))
 print('all submissions',len(a),len(q['files']),now())
if __name__=='__main__':
 with job('gate-'+sys.argv[1]):{'dev':dev,'freeze':commit,'analysis':panel,'close':close}[sys.argv[1]]()
