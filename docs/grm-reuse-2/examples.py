"""Mechanistic examples selected after the locked scores. Preserve full numeric trails."""
from reference import *
def fmt(k,n):
 i,j,op=shape(k,n)
 a='x'+str(i+1)if k=='A'else fmt('A'if k in ('Q','T')else 'T',i)
 b=fmt('A',j)if k in ('Q','L')else 'x'+str(j+1)
 return (f'({a} + {b})',f'({a} × {b})',f'min({a}, {b})',f'正差({a}, {b})',f'正差({b}, {a})')[op]

def get(tag,c):
 return load(path('scores/'+tag,c)),load(path('pred/'+tag,c)),load(path('public',c)),load(path('model',c))
def public(p,v,i):
 return dict(index=int(i),key=str(p['id'][i]),type=LAYERS[int(v['layer'][i])],sub=int(v['sub'][i]),source=int(v['origin'][i]),
  parent=str(v['parent'][i]),formula=fmt('L',v['gold'][i]),gold=int(v['gold'][i]),stage=int(v['stage'][i]),
  given=np.c_[p['x'][i].T,p['y'][i]].tolist(),held=np.c_[v['vx'][i].T,v['vy'][i]].tolist())
def record(m,s,p,extra=False):
 if extra:
  x=np.concatenate([p['mx'],p['ax']]);y=np.concatenate([p['my'],p['ay']])
 else:x,y=p['mx'],p['my']
 a,b,k=T[s];u,v,op=A[a]
 d=dict(source=int(s),text=fmt('T',s),binary=fmt('A',a),variables=[u+1,v+1,b+1],ops=[op,k],
  votes=int(m['votes'][s]),contexts=int(m['contexts'][s]),accepted=bool(s in m['real']),examples=[])
 for i,vote in enumerate(m['big_vote']):
  lo,hi=m['big_offset'][i:i+2];survived=m['big_verified'][lo:hi]
  if not np.any(survived//25==s):continue
  d['examples'].append(dict(index=i,block=0 if i<96 else 1+(i-96)//16,fit=m['big_fit'][i],ids=survived.tolist(),vote=vote,
   rows=np.c_[x[i].T,y[i]].tolist(),forms=[fmt('C',q) for q in survived]))
 return d
def dump(c,tag,a,z,p,i,m):
 v=load(path('private',c));d=public(p,v,i);d['env']=c
 if d['source']>=0:d['evidence']=record(m,d['source'],load(path('support',c)),tag=='stream')
 d['answers']={}
 arms=z['arms'].tolist()[:5]if tag=='main'else ['C0','C1']
 for j,name in enumerate(arms):
  r,item,correct,match,bad=a['table'][i,j]
  charged=int(r)or 128;ids=z['ids'][i,j,:charged]
  nums=z['route'][i,j,:charged];slot=z['slot'][i,j,:charged]
  answer=dict(selected=item,rank=r,held=correct,form=fmt('L',item)if r else '',path=ids.tolist(),
    route=nums.tolist(),slot=slot.tolist(),removed=z['dups'][i,j].tolist())
  if r and nums[-1]==2:
   t=item//250;src=m['owner'][t]
   answer.update(derived=int(t),changed=int(m['operation'][t]),inferred_from=int(src),source_formula=fmt('T',src),
    edited=fmt('T',t),other_contexts=m['multiplicity'][t].tolist())
  d['answers'][name]=answer
 return d
def selected():
 c=names('main')[0];a,z,p,m=get('main',c)
 v=load(path('private',c))
 t=a['table'];r=t[:,:,0];ok=(r<=32)&(t[:,:,2]==128)
 paid=z['route'][np.arange(256),3,np.maximum(0,r[:,3]-1)]
 e=ok[:,3]&~ok[:,2]&(paid==2)&(m['owner'][a['gold']//250]==a['origin'])&(t[:,3,3]>0)&np.isin(a['origin'],m['real'])
 parent=next(j for j in sorted(set(a['parent'][e]))if (a['parent'][e]==j).sum()==2)
 cases={LAYERS[int(a['layer'][i])]:dump(c,'main',a,z,p,i,m)for i in np.flatnonzero(a['parent']==parent)}
 for name,cond in [('U',(a['layer']==3)&(t[:,0,2]==128)&(t[:,3,2]!=128)&(r[:,0]>32)),
    ('loss',ok[:,2]&~ok[:,3]&(a['layer']==0))]:
  ix=np.flatnonzero(cond)
  if len(ix):cases[name]=dump(c,'main',a,z,p,int(ix[0]),m)
 records=[]
 for s in m['real']:
  d=record(m,s,load(path('support',c)))
  d['examples']=[{k:v for k,v in r.items()if k!='rows'}for r in d['examples']]
  records.append(d)
 put('library.json',dict(env=c,verified=records,binary=m['lib'].tolist(),tentative=np.flatnonzero((m['plausible']>0)&(m['contexts']<2)).tolist()))
 for c in names('active'):
  a,z,p,m=get('active',c);v=load(path('private',c))
  ix=z['out'][:,:,1,0];win=(a['exact'][np.arange(len(ix))[:,None],ix]==128)&(ix>=0)
  item=np.flatnonzero(win[:,1]&~win[:,0])
  if len(item):
   i=item[0];d=public(p,v,i);d.update(env=c,ids=z['ids'][i,0].tolist(),matrix=z['matrix'][i].tolist(),
    tie=z['tie'][i].tolist(),order=z['choice'][i].tolist(),observed=z['revealed'][i].tolist(),pool=p['pool'][i].T.tolist(),
    travel=z['out'][i].tolist(),held_count=a['exact'][i].tolist())
   cases['observe']=d;break
 for c in names('stream'):
  a,z,p,orig=get('stream',c)
  t=a['table'];solved=(t[:,:,0]<=32)&(t[:,:,2]==128)
  for i in np.flatnonzero(solved[:,1]&~solved[:,0]&(a['late']==1)&np.isin(a['layer'],[1,2])&(t[:,1,3]==1)):
   s=a['origin'][i];stage=int(a['stage'][i]);m=orig|load(path('transition/'+str(stage),c))
   if s not in m['real']or z['route'][i,1,t[i,1,0]-1]!=2 or m['owner'][a['gold'][i]//250]!=s:continue
   d=dump(c,'stream',a,z,p,i,m);d['before']=record(orig,s,load(path('support',c)))
   d['contexts_by_block']=[int(load(path('transition/'+str(h),c))['contexts'][s])for h in range(1,stage+1)]
   cases['teach']=d;break
  if 'teach'in cases:break
 assert {'I','M','V','teach','observe'}<=cases.keys()
 put('examples.json',cases)
 for name,x in cases.items():
  print(name,x['env'],x['index'],x['formula'],[(s,t['rank'],t['held']) for s,t in x.get('answers',{}).items()])
if __name__=='__main__':
 codecheck('submission')
 with job('cases'):selected()
