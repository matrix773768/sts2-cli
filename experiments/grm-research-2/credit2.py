"""An outcome at the first disagreement includes the effects of all later decisions. Isolate both."""
from base2 import *
from pilot2 import block,result
from readout2 import ci
import arena3,arena4,safety2
NAME='credit'
def prepare():
 from shadow2 import pick
 from opportunities2 import offers
 from menus2 import historic
 cfg=lock('card');a=list(result('card'));b=list(result('opportunities'))
 assert len(a)==4096 and len(b)==6144
 main={int(z['seed']):z for z in readtab('changes-card')if z['new'].rstrip('+')=='Tremble'}
 def first(u,past=False):
  for x in u['offers']:
   if x['a']!=1:continue
   if 'Tremble'in [j.rstrip('+')for j in x['deck']]:continue
   if 'Tremble'in [j.rstrip('+')for j in x['card']]:return x['t']
  return None
 out=[]
 for x,(ref,_),(alt,_)in zip(historic(2048),a[::2],a[1::2],strict=True):
  s=x['s'];assert s==ref[0]==alt[0]
  if s not in main:continue
  t=int(main[s]['step']);m=next(u for u in x['offers']if u['t']==t)
  g=read(U/alt[2]);j=g['world']['tape'][t];h=next(q['hash']for q in g['query']if q['step']==t)
  assert m['card'][j].rstrip('+')=='Tremble'and j!=m['base']
  out.append(dict(s=s,t=t,pick=j,hash=h,L=ref,C=alt,H=first(x)==t))
 z={x['s']:x for x in read(U/'singles.gz')if x['base']!=x['target']}
 d=list(result('alternatives'))
 for u,(ref,_)in zip(offers(),b,strict=True):
  s=u['s'];assert s==ref[0]
  if s not in z:continue
  x=z[s]
  for r in u['offers']:
   j=pick(r,cfg['plans'],cfg['coefficients'])
   if j==r['base']:continue
   if r['t']==x['step']and j==x['target']:
    alt=d[x['record']][0]
    assert first(u)==r['t']and alt[0]==s
    out.append(dict(s=s,t=r['t'],pick=j,hash=r['hash'],L=ref,S=alt,H=True))
   break
 assert Counter('C'in r for r in out)=={True:460,False:781}and len(set(r['s']for r in out))==len(out)
 p=U/'credit.gz';put(p,out)
 tag(NAME,dict(at=now(),data=bind(p),files=files('credit2.py CREDIT.md card.json arena3.py safety2.py'),n=len(out)))
 print(len(out),sum(v['H']for v in out))
def launch(z):
 from od_models import qualify
 s=z['s'];pfx='race/'+NAME
 if 'S'in z:return arena4.launch([pfx,s,'R',None])
 w=arena3.ww;w.loaded=None;w.qualify=qualify
 j=[pfx,s,'L',[z['t'],z['pick'],z['hash']]]
 return safety2.check(j,w,w.one,j)
def triple(z,ref):
 l=z['L'];c=z.get('C',ref);s=z.get('S',ref)
 return l,s,c
def verify(z,ref):
 v=arena4.independent(ref)
 if v['status']=='NativeFailure':return v
 a=[]
 for r in triple(z,ref):
  p=(V if r[2].startswith('training/')else U)/r[2]
  assert fh(p)==r[3]and r[0]==z['s']
  if r[2].startswith('technical/'):return v
  a.append(read(p))
 l,s,c=a;t=z['t']
 assert not l['model']and not l['forced']and not s['model']and not c['forced']and c['model']==fh(X/'card.json')
 assert s['forced']==[t,z['pick'],z['hash']]
 assert all(x['world']['tape'][:t]==l['world']['tape'][:t]for x in a)
 assert s['world']['tape'][t]==c['world']['tape'][t]==z['pick']!=l['world']['tape'][t]
 assert all(next(q for q in x['query']if q['step']==t)['hash']==z['hash']for x in a)
 assert next(g for g in s['world']['rows']if g['step']==t)['ov_post']==next(g for g in c['world']['rows']if g['step']==t)['ov_post']
 assert [m['step']for m in s['model_requests']if m['kind']=='card'and m['choice']!=m['base']]==[t]
 assert next(m['step']for m in c['model_requests']if m['kind']=='card'and m['choice']!=m['base'])==t
 return v
def play():
 c=lock(NAME);a=unbind(c['data']);t=time.monotonic()
 with ProcessPoolExecutor(10,initializer=arena3.boot,initargs=('card',))as pp,ProcessPoolExecutor(2,initializer=arena3.replay,initargs=('card',))as rp:
  for i in range(0,len(a),64):
   guard();work=a[i:i+64];p=block(NAME,i//64)
   if p.exists():assert read(p)['tasks']==work;continue
   assert left()>9800 and not (X/'confirm.json').exists()
   f={pp.submit(launch,z):j for j,z in enumerate(work)}
   refs=[None]*len(work);out=refs.copy()
   for job0 in as_completed(f):
    j=f[job0];refs[j]=job0.result();out[j]=rp.submit(verify,work[j],refs[j])
   vals=[q.result()for q in out]
   put(p,dict(tasks=work,refs=refs,reads=vals))
   update(NAME,i+len(work),len(a),t,battles=sum(v['battles']for v in vals))
def independent():
 import audit2
 c=lock(NAME);a=unbind(c['data']);rows=[];cost=Counter()
 for i,(x,(ref,v))in enumerate(zip(a,result(NAME),strict=True)):
  if i%128==0:guard()
  q=dict(seed=x['s'],step=x['t'],panel='old'if 'C'in x else 'new',common=x['H'])
  for tag,r in zip('LSC',triple(x,ref),strict=True):
   y,d,m,ed=audit2.inspect_path(r)
   if r==ref:assert y==v['metrics']and ed==v['changed'];cost.update(d);cost['reader_ns']+=v['reader_cpu']
   if m['status']!='NativeFailure':
    if tag=='L':assert not ed
    if tag=='S':assert ed==[q['step']]
    if tag=='C':assert ed[0]==q['step']
   q[tag]=y['clear2'];q['status'+tag]=m['status'];q['hash'+tag]=r[3]
   if tag=='C':q['edits']=len(ed)
  rows.append(q)
 tab('worlds-credit',rows)
 agg=[]
 for part in ['old','common','new']:
  x=[q for q in rows if q['panel']==part or (part=='common'and q['panel']=='old'and q['common'])]
  k=[q for q in x if '?'not in [q['L'],q['C'],q['S']]]
  for a0,a1 in ['LS','SC','LC']:
   st=ci([q[a0]for q in k],[q[a1]for q in k],'credit'+part+a0+a1)
   agg.append(dict(part=part,base=a0,treatment=a1,assigned3=len(x),missing3=len(x)-len(k),additional=sum(q['edits']>1 for q in k),**st))
 tab('credit',agg)
 put(X/('audit-'+NAME+'.json'),dict(cost=cost,rows=sig(rows),n=len(rows)))
 print([(u['part'],u['base']+u['treatment'],u['n'],u['saved'],u['lost'])for u in agg])
if __name__=='__main__':
 with job():
  if sys.argv[1]=='audit':independent()
  else:
   if not (X/'credit.json').exists():prepare()
   if sys.argv[1]=='run':safety2.recycle(play)
