"""Cross-file integrity and regression checks. Never train, score or alter submitted decisions."""
from common import *
from syntax import file,names,SEEDS
import offline,check_examples
def check():
 for p in X.glob('*.sha256'):codecheck(p.stem)
 assert js('plan.json')['library']==fh(TMP/'search.dll')
 base=js('baseline.json')
 for k,h in base['files'].items():assert fh(X/k)==h
 assert fh(Path.home()/'Downloads/GRM-REUSE-1-handoff.zip')==base['package']
 for j,(q,n)in enumerate([('first',10752),('second',13824)]):
  path=P/q/'runs.csv';log=(X/(q+'-order.txt')).read_text()
  assert (TMP/('reference'+str(j))/'runs.csv').read_bytes()==path.read_bytes()
  assert len(path.read_bytes().splitlines())==n+1
  assert fh(path)in log and 'different rows 0'in log
 assert 'Ran 10 tests'in (X/'replay-check.txt').read_text()
 assert js('guards.json')['matched_first']==20
 assert all(x in (X/'replay-paired.txt').read_text()for x in ('669','802','203','70'))
 files=js('unblind.json')['hashes']
 for k,h in files.items():
  path=X/(k+'.npz')if k in ('B','standard','weak')else X/'tables'/(k+'.csv')
  assert fh(path)==h
 roster=js('roster.json')
 secret=D/'private/seed.gz';key=unpack(secret)
 assert fh(secret)==roster['private']and len(key)==len(set(key.values()))==220
 assert {c:sha(raw(i))for c,i in key.items()}==roster['commit']
 delivery=js('delivery.json');freeze=js('freeze.json');selection=js('selection.json')
 assert len(delivery['weights'])==160 and delivery['unique_problems']==72288
 assert len(freeze['trees'])==10
 for k,h in freeze['trees'].items():assert fh(file('schedulers',k))==h
 for group in roster['ids']:
  issue=js('issued-'+group+'.json');assert issue['roster']==fh('roster.json')
  for c in names(group):
   assert issue['hashes'][c]==[fh(file(key,c)) for key in ('public','private')]
 for prefix,tag in [('train','coverage'),('curves','learning'),('trace','development')]:
  assert selection[prefix]==fh(X/'tables'/(tag+'.csv'))
 n=0
 for label,panel in [('test','strong'),('test','weak'),('deep','strong')]:
  tag=label+'-'+panel
  a,b=[js(k+'-'+tag+'-0.json')for k in ('main','cold')]
  assert a==b and b['freeze']==fh('freeze.json')and list(a['hashes'])==names(label)
  assert list(b['hashes'])==names(label)[::-1]
  hashes=js('verify-'+tag+'.json')
  assert hashes['check']==fh('audit_answers.py')
  for c in names(label):
   item=file('submission/'+panel,c)
   assert block(item)['identity']==fh('delivery.json')
   assert fh(item)==a['hashes'][c]==js('submitted.json')['hashes'][c+'@'+panel]
   assert fh(file('models/'+panel,c))==delivery['weights'][panel+'@'+c]
   assert fh(file('proof/'+panel,c))==hashes['hashes'][c]
   assert fh(D/'scores'/panel/(c+'.gz'))==js('scored.json')['hashes'][c+'@'+panel]
   n+=1
 for f in D.rglob('*.npz'):assert block(f)
 assert not list(D.rglob('*.partial'))
 assert n==160 and js('scored.json')['rows']==366592
 steps=sum(int(x['calls'])for x in readtab('proof'));assert steps==60609526
 assert sum(int(x['checks'])for x in readtab('rank-audit'))==5120
 assert len(readtab('runtime'))==12 and len(readtab('accounting'))==176 and len(readtab('timing'))==2112
 assert js('second.json')['estimator']==fh('unblind.json')
 assert not js('scored.json')['invalid'] and not js('scored.json')['technical']
 assert js('scored.json')['submission']==fh('submitted.json')
 for u in readtab('opportunity'):
  cond={k:u[k]for k in ('panel','layer','k')}
  item=next(q for q in readtab('rates')if q['arm']=='A'and all(q[k]==v for k,v in cond.items()))
  assert item['hit']==u['won'] and item['n']==u['pairs'] and item['false_match']==u['false_match']
  assert sum(int(u[k])for k in ['tried2','tried1','tried0'])==int(item['calls'])
  assert int(u['won'])+int(u['false_with_option'])+int(u['no_match_but_option'])==int(u['ceiling'])
  if u['layer']=='all':
   e=next(t for t in readtab('effects')if t['panel']==u['panel']and t['k']==u['k']and t['relative']=='M')
   assert (e['gain'],e['loss'])==(u['more'],u['less'])
 for u in readtab('transfer'):
  e=next(q for q in readtab('rates')if q['panel']=='B' and q['arm']=='true'and q['layer']==u['layer']and q['k']==u['k'])
  assert (u['solved'],u['paid'])==(e['hit'],e['calls'])
 report=(X/'REPORT.md').read_text(encoding='utf8').splitlines()
 def fields(s):return next(t for t in report if t.startswith('|'+s+'|')).split('|')[2:-1]
 for p,l in [('standard',['N 全局网络排序','H 优先耗尽熟悉队','R 平均轮换','W 开发集加权轮换','S 静态预排','A 允许读取残差','M 同权重遮蔽残差']),('B',['仅一级','真实二级','同规模匹配随机库','屏蔽二级加分'])]:
  for m,s in zip('NHRWSAM'if p=='standard'else ('one','true','random','mask'),l,strict=True):
   r=[t for t in readtab('rates')if t['k']=='32'and t['panel']==p and t['arm']==m]
   marks=[f"{float(t['rate']):.2%}" for t in r]
   cost=f"{float(r[0]['mean']):.2f}";wrong=r[0]['false_match']
   exp=marks+[cost,wrong]if p=='standard'else [f"{int(r[0]['hit']):,}"]+marks+[wrong,cost]
   assert fields(s)==exp,(s,fields(s),exp)
 out=dict(rows=offline.summary(),examples=check_examples.check(),scored=fh('scored.json'),replays=n,charged=steps,rank_checks=5120,private_keys=len(key),anchor=HEAD)
 print('PASS',out)
 return out
if __name__=='__main__':check()
