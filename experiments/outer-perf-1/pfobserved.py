"""Trace-only upper bounds when instrumentation emits no counters."""
from pfbase import *
def inspect():
 d=Q/'shadow/a/diag/base'
 panels=read(d/'done.json');rows=[]
 assert len(panels)==8
 for v in panels:
  a=read(d/v['raw'][2]);w=a['world'];e=load(v['evidence'],d);t=Counter()
  index={j[0]:(i,j[1])for i,b in enumerate(w['settled'])for j in b['actions']}
  last=None
  for r in e['search']:
   u,act=index[r['step']];assert act==w['tape'][r['step']]
   tok=(u,r['turn']);s=r['stats']
   if tok!=last:history=set();norm=set();last=tok
   start=clock()
   current=set();fold=set()
   for x in r['options']:
    end=x['end']
    if 'discard'not in end:continue
    q=raw(end)
    c=raw(dict(end,discard=sorted(end['discard'],key=raw)))
    t['endpoints']+=1
    t['same_root_public']+=int(q in current)
    t['previous_public']+=int(q in history and q not in current)
    t['discard_add']+=int(q not in history and q not in current and (c in norm or c in fold))
    current.add(q);fold.add(c)
   history.update(current);norm.update(fold)
   t['keying_s']+=clock()-start
   t['steps']+=s['steps'];t['attempts']+=s['attempts'];t['invalid']+=s['invalid']
   t['exact_duplicates']+=s['duplicates'];t['uncertain_kept']+=s['uncertain_kept']
   if not s['invalid']:t['branch_forwards']+=s['steps']-s['attempts']
   else:t['unresolved_steps']+=s['steps']
   t['roots']+=1;t['roots_empty']+=int(not r['options'])
   t['search_s']+=r['generation_ns']/1e9
  t['actions']=len(index);t['nonroot_actions']=len(index)-t['roots']
  t['direct_actor_calls']=e['profile']['actor_calls']
  t['cpu']=v['cpu'];t['compress']=v['store']['compress'];t['save']=v['store']['save'];t['elapsed']=v['elapsed']
  rows.append(dict(seed=v['seed'],**t))
 return rows
if __name__=='__main__':print(sum((Counter({k:v for k,v in row.items()if k!='seed'})for row in inspect()),Counter()))
