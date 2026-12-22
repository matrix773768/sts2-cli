"""Post-hoc mechanisms, never used for tuning. First unused case by environment, question and seed."""
from base import *
parent()
from reference import shape,A,T,L
def fmt(k,n):
 i,j,op=shape(k,n)
 a='x'+str(i+1)if k=='A'else fmt('A'if k in ('Q','T')else 'T',i)
 b=fmt('A',j)if k in ('Q','L')else 'x'+str(j+1)
 return (f'({a} + {b})',f'({a} × {b})',f'min({a}, {b})',f'正差({a}, {b})',f'正差({b}, {a})')[op]


def decode(t,m):
 if t<0:return None
 return dict(index=t,text=fmt('T',t),votes=m['votes'][t],contexts=m['contexts'][t],support=m['confidence'][t])
def pick():
 rules=['恢复来源且改对','改写入围且改对','挤出生成搭配','错误相容抢先','已有解未取用','异式通过','来源改变仍未解','主对照改对','主对照改错']
 choices=defaultdict(list)
 for c in names('main'):
  t=load(path('trace/main',c))
  view=lambda k:t[k].reshape(len(t['id']),-1,4)
  e,d,b,g=[view('valid')[:,:,i].astype(bool)for i in range(4)]
  edit=np.isin(t['layer'],[1,2])[:,None]
  q=lambda k,i=3:view(k)[:,:,i].astype(bool)
  changed=q('rederived')
  conditions=[g&~e&changed&q('source_match'),g&~e&~q('admitted',0)&q('admitted'),
      ~g&e&q('admitted',0)&~q('admitted'),q('early_miss')&(e|d|b),
      ~g&q('any_found')&~q('selected')&(e|d|b),g&q('other')&~e,
      ~g&changed&~e,g&~d,~g&d]
  for label,u in zip(rules,conditions):
   for i,j in np.argwhere(edit&u):choices[label].append((c,int(i),int(j)))
 used=set();picked=[]
 for label in rules:
  for c,i,j in choices[label]:
   if (c,i)not in used:
    used.add((c,i));picked.append((label,c,i,j,len(choices[label])));break
 table('case-pool',[dict(pattern=k,eligible=len(choices[k]))for k in rules])
 return picked
def example(label,c,i,j,n):
 t=load(path('trace/main',c));z=load(path('pred/main',c));m=load(path('model',c))
 v=load(path('private',c));p=load(path('public',c))
 target=int(v['gold'][i]);u=target//250;orig=int(v['origin'][i]);key=int(v['id'][i])
 assert key==p['id'][i]==t['id'][i]and t['layer'][i]in (1,2)
 y=dict(pattern=label,eligible=n,env=c,index=i,id=key,layer=LAYERS[t['layer'][i]],sub=v['sub'][i],seed=SEEDS[j],
     gold=target,text=fmt('L',target),goal=decode(u,m),source=decode(orig,m),audit=t['audit'][i].tolist(),
     given=np.c_[p['x'][i].T,p['y'][i]].tolist(),held=np.c_[v['vx'][i].T,v['vy'][i]].tolist(),arms={})
 a=[]
 for r,k in enumerate(ARMS,start=4*j):
  assert z['arms'][r][0]==k
  rank,item,held,match,bad=map(int,t['table'][i,r]);assert not bad
  paid=rank or 128;owner=int(z['owner'][i,r,u]);q=decode(owner,m);vec=t['pathinfo'][i,r].tolist()
  h=dict(arm=k,rank=rank,chosen=item if rank else -1,private=held,check32=min(32,paid),success=int(t['valid'][i,r]),
     formula=fmt('L',item)if rank else '',source=owner,path_position=vec[2],kind=int(z['kind'][i,r,u]),admitted=int(t['admitted'][i,r]),
     route=int(t['used_route'][i,r]),changed=int(t['owner_changed'][i,r]),replaced=int(t['new_pairs'][i,r]),
     any_solution=int(t['any_found'][i,r])if t['audit'][i,0]>0 else '')
  a.append(dict(case=label,env=c,id=key,layer=y['layer'],seed=y['seed'],goal=target,origin=orig,**h))
  y['arms'][k]=dict(**h,owner=q,position=vec,short=z['short'][i,r].tolist(),ordered=z['ordered'][i,r].tolist(),
    ids=z['ids'][i,r,:paid].tolist(),routes=z['route'][i,r,:paid].tolist(),slots=z['slot'][i,r,:paid].tolist())
 return y,a
def run():
 codecheck('submission');assert (X/'unblind.json').exists()
 out=[];brief=[]
 for row in pick():
  y,a=example(*row);out.append(y);brief.extend(a)
 table('cases',brief);put('cases.json.gz',out)
 print(now(),len(out))
if __name__=='__main__':
 with job('case-study'):run()
