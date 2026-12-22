"""Cross receipts after all solvers and blind inspectors exit. Read-only, no training or reselection."""
from base import *
import offline
def add(rows,k):return sum(int(x[k])for x in rows)
def independent():
 reg=codecheck('streams')
 for j,k in [('keys','roots'),('generic','functions')]:
  p=D/('private/'+k+'.gz');assert reg[j]==fh(p)
  raw0=unpack(p)
  assert len(raw0)==len(set(raw0.values()))and {l:sha(raw(v))for l,v in raw0.items()}==reg['commit'if k=='roots'else'general']
 assert fh(X/'analysis24.npz')
 q=get_np(X/'main.npz');issued=codecheck('issued-main');gate=codecheck('submission')
 roster=js(X/'exports.json');judged=js(X/'judged-main.json')['scores']
 assert fh(D/'private/roster-main.csv')==issued['roster']==roster['roster']
 for k,v in roster['files'].items():assert fh(D/('scores/scores-K'+k+'.csv'))==v
 verdict=js('unblind.json');assert verdict['submission']==fh('submission.json') and verdict['scores']==fh('judged-main.json')
 for k,h in verdict['tables'].items():assert fh('main.npz'if k=='matrix'else 'tables/'+k+'.csv')==h
 cfg=codecheck('freeze');assert list(gate['main'])==cfg['expected']and len(cfg['models'])==84
 for k,h in cfg['models'].items():assert fh(D/k)==h
 for mode in ['main','cold']:
  h={}
  for k in range(4):
   a=js(f'cpu-main-{mode}-{k}.json')['items']
   assert not h.keys()&a.keys()
   h.update(a)
  assert h==gate['main']
 f0=js('roles-main.json')['files'];assert f0==js('roles-replay.json')['files']
 assert js('generic-main.json')['files']==gate['qa']==js('generic-cold.json')['files']
 assert len(gate['qa'])==45
 for k,h in gate['qa'].items():assert block(path('outputs/analysis',k))['hash']==h
 base=0;cost=0;check=0
 for i,c in enumerate(q['env']):
  for k,h in issued['world'][c].items():assert fh(path(k,c))==h
  p=path('pred/main',c);r=path('roles/main',c);v=path('scores/main',c)
  assert fh(p)==gate['main'][c]==block(v)['submission'] and fh(r)==f0[c]==block(p)['roles']
  g=path('verification/main',c);assert fh(v)==judged[c]==block(g)['score']
  a=load(g);s=load(v);t=load(path('trace/main',c))
  assert np.array_equal(a['answers'],s['table'])and np.array_equal(t['table'],s['table'])
  for k in ['id','sub','layer','parent']:assert np.array_equal(q[k][i],s[k])
  assert np.array_equal(q['data'][i],s['table'][:,:,[0,2,3,4]].reshape(q['data'][i].shape))
  assert np.all(np.bincount(s['layer'][t['audit'][:,0]>0])==2)
  base+=len(s['id']);cost+=int(a['charged'].sum());check+=int(t['audit'][:,0].sum())
 aud=sum([readtab('audit-main'+str(i))for i in range(2)],[])
 traces=sum([readtab('trace-main'+str(i))for i in range(2)],[])
 assert len(aud)==len(traces)==len(q['env'])==48
 assert cost==add(aud,'charged')==add(readtab('cpu-cost'),'paid')==add(readtab('shared-cost'),'checks')
 assert check==add(traces,'invitations')
 assert add(aud,'answers')==12*base and base==9216 and not q['data'][...,3].any()
 assert add(traces,'sample')==384
 assert [add([r for r in readtab('rates')if r['layer']=='IMVU'and int(r['k'])==k],'unknown')for k in K]==[0]*3
 tests=readtab('symmetry');visible=readtab('prefix-audit')
 assert len(tests)==6*3*5*5 and len(visible)==225 and add(visible,'n')==2048*45
 errs={k:max(float(x[k])for x in tests)for k in ('row','column','direction')}
 assert max(errs.values())<.0002
 assumed=readtab('checkpoints')
 assert len(assumed)==81 and all(r['digest']in cfg['models'].values()for r in assumed)
 assert add(readtab('pretraining-cost'),'n')==1572864
 labels=sum([readtab('labels-pretrain'+str(i))for i in range(3)],[])
 assert add(labels,'selected')==98304 and add(labels,'total')==1572864
 assert add([r for r in readtab('target-book')if r['tag']=='train'],'questions')==1024
 assert len(readtab('roles-exam'))==48*9*6
 return dict(environment=len(aud),questions=base,answers=base*12,policy_checks=cost,invited_questions=add(traces,'sample'),
  offline_invited_checks=check,unresolved=0,cold_cpu=base*12,cold_target_logits=base*9,conditions=45,generic=2048,
  generic_cold_views=2048*45*6,permutation=errs,sampled_training=add(labels,'selected'),states=len(assumed),midpoint_replays=6)
def check():
 caps={p.stem:codecheck(p.stem)['at']for p in X.glob('*.sha256')}
 seq=[caps[k]for k in ['streams','issued-pilot','plan','selection','freeze','issued-main','submission']]+[js('judged-main.json')['at'],js('unblind.json')['at']]
 assert seq==sorted(seq)and caps['freeze']<=caps['analysis-gate']<=caps['submission']
 assert all(caps['plan']<=caps['issued-'+k]<=caps['selection']for k in ('train','dev'))
 assert all(v['start']['at']>=caps['submission']for v in log('events')if 'start'in v and v['job']in ['analysis-score','judge-main','aggregate','lineage-overlap','case-study'])
 for k in ['dev','train','main','pilot']:assert codecheck('issued-'+k)['roster']==fh(D/f'private/roster-{k}.csv')
 for k,h in js('baseline.json')['files'].items():assert fh(k)==h
 work=independent()
 proofs=list(D.rglob('*.ok'))
 for m in proofs:
  p=m.with_suffix('')
  assert p.is_file()and fh(p)==js(m)['hash']
 for p in D.rglob('*'):
  if p.suffix in ('.npz','.pt')and p.parent!=D/'native':assert p.with_suffix(p.suffix+'.ok').exists(),p
 offline.summary();offline.emit()
 print('verified',work,len(proofs))
 return dict(checked=now(),metrics=work,block_receipts=len(proofs),timestamp=caps,kit={str(k):fh(f'paired-K{k}.json')for k in K},kit_recomputed=True,
  parent=HEAD,archive_sha=js('baseline.json')['package'],handed_off=js('baseline.json')['files'],remaining_seconds=remaining())
if __name__=='__main__':check()
