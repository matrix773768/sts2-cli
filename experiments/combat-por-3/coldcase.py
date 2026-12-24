"""Worker-only import surface. Avoid shadowing the native host's panel module."""
from work import *
import pocold
def link(d,j,q):
 f=d['world']['settled'][j];w=q['world'];n=f['entry_step'];a,=w['settled'];p=q['proof'];t=p['trace'];s=p['settlement']
 assert q['seed']==d['seed']==w['world']==t['world']and q['offset']==n and s['status']=='verified'
 assert all(a[k]==f[k]for k in ('entry','before','enc','room','floor','boss'))
 assert all(a[k]==s[k]for k in ('entry','after','potions','hp','win','cs'))
 assert w['ov_fights'][0]['entry']==d['world']['ov_fights'][j]['entry']
 assert t['entries']==[[u['entry_step'],u['floor'],u['enc'],u['room'],u['boss'],u['entry']]for u in d['world']['settled'][:j+1]]
 assert t['actions']==[[v[0],v[1]]for z in d['world']['settled'][:j]for v in z['actions']]+[[n+b,i]for b,i,_ in a['actions']]
 assert s['actions']==[x[2]for x in a['actions']]
 return sig([d['seed'],d['world']['tape'][:n],w['audit_root_public']])
def recover(v):
 tag,i,j,k,trace=v;p=Q/'runs'/tag
 obj=get(p,i,k);b=read(p/'plan.json')['base'];natural=b in ['root','fight']
 cfg=obj['configs'][j];q=obj['data'][j];assert q['verified']
 if natural:
  new=polab.full(obj['seed'],cfg)
 else:
  d,role=retrieve(b,i);sel=obj['row']['sample'];ix=sel[0]if sel else j
  if trace:cfg=dict(cfg,trace=True,detail2=True)
  new=poentry.battle(poentry.encounter(d,ix),cfg)
  assert link(d,ix,new)==link(d,ix,q)
 checkall(new,cfg,not natural)
 # Compare the same wire types as the original private receipt (tuple -> JSON array).
 new=orjson.loads(polab.encode(new))
 a=tone(q,not trace,trace);b0=tone(new,not trace,trace)
 assert a==b0,(v,pocold.field_diff(a,b0))
 if trace:
  assert all(all(g[l]==u[l]for l in g if l not in ['ns','labels','dups','ranking'])for g,u in zip(q['world']['por']['light']['routes'],new['world']['por']['light']['routes'],strict=True))
 key=f'{tag}-{i}-{j}-{k}';digest=dump(polab.base/(key+'.br'),new)
 return dict(job=v,path=key,sha=digest[0],semantic=sig(a),cpu=new['cpu'],roots=len(new['world']['search_log']))
