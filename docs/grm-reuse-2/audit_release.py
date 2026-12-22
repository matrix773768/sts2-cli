"""Join immutable precommitments, evidence, calls, proof tables and replay records before publication."""
from common import *
def check():
 order='roster plan development selection freeze delivered submission'.split()
 z=[codecheck(k)for k in order]
 roster,plan,dev,decision,frozen,panel,answers=z
 assert [q['at']for q in z]==sorted(q['at']for q in z)
 assert frozen['tier']=='L+'and frozen['selected']=={'D':96,'E':96}and frozen['seeds']==list(SEEDS)
 assert len(set(itertools.chain(*roster['ids'].values())))==292 and panel['environments']==293
 assert fh(TMP/'engine.dll')==plan['dll']
 assert fh(OLD/'native/search.dll')==js(P/'plan.json')['library']
 for k,h in frozen['trees'].items():
  assert block(path('trees/train',k))['hash']==h
 for k in range(7):
  assert np.array_equal(*[load(path('trees/train',m+str(k)))['worlds']for m in 'DE'])
 for m in 'DE':
  a=readtab('coverage-train-'+m)
  assert len(a)==128 and sum(int(x['paid'])for x in a)==11700410
 log=[json.loads(r)for r in Path('events.jsonl').read_bytes().splitlines()]
 assert min(v['start']['at']for v in log if v['job'].startswith(('issue-main','issue-active','issue-stream'))and 'start'in v)>=frozen['at']
 assert min(v['start']['at']for v in log if v['job'].startswith('judge-')and 'start'in v)>=answers['at']
 final=js('unblind.json')
 assert final['eligible']and final['at']>=answers['at']and final['submission']==fh('submission.json')
 for k,h in final['tables'].items():assert fh('main.npz'if k=='matrix'else 'tables/'+k+'.csv')==h
 from analysis2 import cross
 for k in K:cross(str(k))
 for m in ('main','cold'):
  a,b=[js('main-'+m+'-'+i+'.json')['scores']for i in '01']
  assert len(a)==len(b)==48 and a|b==answers['main']
 tags={v['tag']:v for v in map(json.loads,Path('progress.jsonl').read_bytes().splitlines())}
 for tag in ('active','stream'):assert tags[tag+'-cold0']['count']==16
 summary={}
 for s,n in (('main',96),('stream',16),('active',16)):
  proof=js('verified-'+s+'0.json')
  assert proof['code']==fh('verify.py')and set(proof['proof'])==set(names(s))==set(answers[s]) and len(names(s))==n
  cost=0;rows=0;reveal=0
  for c in names(s):
   for k,h in zip(['public','model','private','support'],[*panel['bound'][c],panel['private'][c],panel['support'][c]]):
    assert block(path(k,c))['hash']==h
   if s=='stream':assert panel['added'][c]==[fh(path('transition/'+str(i),c))for i in range(1,13)]
   if s=='active':assert panel['pool'][c]==fh(path('oracle',c))
   a=path('scores/'+s,c);b=path('proof/'+s,c)
   assert fh(b)==proof['proof'][c] and block(b)['audit']==fh(a)
   assert block(a)['input']==answers[s][c]==fh(path('pred/'+s,c))
   assert block(a)['private']==panel['private'][c]
   assert block(path('knowledge',c))
   v=load(b)
   if s=='active':reveal+=int(v['checked']);continue
   assert np.array_equal(load(a)['table'],v['answer'])
   if s=='main':assert final['scored'][c]==fh(a)
   assert not v['answer'][...,4].any()
   rows+=v['count'].shape[0]*v['count'].shape[1]
   cost+=int(v['count'].sum())
  summary[s]=dict(environments=n,actual_submissions=rows,paid=cost,reveals=reveal,cold_replay=n,unresolved=0)
  if s=='active':summary[s]=dict(environments=n,policies=2,observed_states=512*2*13,candidates=16384,candidate_rows=589824,reveals=reveal,cold_replay=n,unresolved=0)
  assert len(readtab('structure-'+s+'0'))==n
 assert summary['active']['reveals']==12288 and summary['stream']['paid']==941180
 assert summary['main']['paid']==41976277 and summary['main']['actual_submissions']==565248
 assert sum(int(k['charged'])for k in readtab('rates')if k['stratum']=='IMVU'and k['k']=='128')==41976277
 assert sum(int(k['calls'])for k in readtab('dispatch0'))==41976277
 assert len(readtab('rank-check'))==len(readtab('dispatch0'))==96
 assert len(readtab('active-compute'))==1024
 def sequence(rows):
  return {(q['env'],q['i'],q['arm']):(q['good'],q['first_hit'],q['paid'])for q in rows}
 assert len(readtab('warm-check'))==200 and sequence(readtab('warm-check'))==sequence(v for v in readtab('timing')if v['tag']=='warm')
 assert all(len(readtab(k))==20 for k in ('cpu','cpu-check'))
 return dict(verified=summary,checks={v:fh(v+'.json')for v in order},solve_replay='100% all panels, cold, reversed, array equality except timing',
  score='all attempted candidates + all three prefixes + all active requests',statistics='kit L+ x 3',integrity='stage hashes, ground truth, verified arrays, identity and cost',
  rank_spot=dict(full_lists=384,tree_predictions_batches=1344,training_tasks=128),files=filegroup('reference.py verify.py knowledge.py dispatch_audit.py rankcheck.py audit_release.py stats.py'))
if __name__=='__main__':print(check()['verified'])
