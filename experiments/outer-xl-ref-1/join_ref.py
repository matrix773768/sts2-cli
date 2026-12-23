"""Join only committed predictions to physically verified suffixes. No simulations."""
from refbase import *
def one(args):
 j,v=args
 yy=[];ev=[];proof=[]
 for i,(path,h,sign)in enumerate(v['refs']):
  p=L/path;assert L in p.resolve().parents and fh(p)==h
  a=read(p);w=a['world'];t=v['step'];k=v['base']
  assert a['seed']==v['seed']and a['signature']==sign and a['verified']and a['verification']=='FULL'
  assert a['variant']==['Official','off','W']and a['arm']=='L'and not a['model']and a['network']=='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
  assert a['forced']==(None if i==k else [t,i,v['query']])
  r=next(r for r in w['rows']if r['step']==t);q=next(q for q in a['query']if q['step']==t)
  assert r['action']==w['tape'][t]==i and r['ov']['base']==k and q['hash']==v['query']
  assert sig([w['tape'][:t],r['menu'],r['offers'],r['ov_pre'],q])==v['prefix']
  ps=next(x['projection']for x in r['ov']['candidates']if x['id']==i)
  assert ps and all(r['ov_post'][f]==x for f,x in ps.items())
  assert all(m['choice']==m['base']and not m.get('forced') for m in a['model_requests']if m['kind']=='card'and m['step']!=t)
  b=a['proof'];c=b['counts']
  assert b['actual']and b['outside']and not a['result']['invalid']and b['boundary']['end']==w['ov_end']
  assert all(c.get(k+'_passed',0)==c.get(k+'_submitted',0)for k in ['b','c'])
  assert w['status']==a['status']in ('Death','Boss2Clear')and (w['status']=='Death')==b['boundary']['death']
  hit=w['act2_milestones'].get('boss1')
  first=next((x for x in w['settled']if x['room']=='Boss'),None)
  assert bool(hit)==bool(first and first['win'])
  if hit:assert hit['step']==first['actions'][-1][0]+1
  yy.append([int(bool(hit)),int(a['status']=='Boss2Clear')]);ev.append(bool(hit and hit['step']<=t));proof.append(sig(b))
  assert q['after']==ev[-1] or v['act']==2
 assert len(set(ev))==1
 return dict(root=alias(v['seed']),proof=proof,y1=[v[0]for v in yy],y2=[v[1]for v in yy],eligible=v['act']==1 and not ev[0],absorbed=ev[0])
def run(n=8192):
 k=Z/f'A{n}';f=k/'predictions.json';binding=read(f)
 for a in binding['files']:verify(a)
 r=panel();assert [alias(t['seed'])for t in r]==binding['root_order']
 g=Z/'baseline/suffixes.gz'
 if not g.exists():
  with ProcessPoolExecutor(max_workers=6)as ex:z=list(ex.map(one,enumerate(r),chunksize=8))
  put(g,z)
 z=read(g)
 for x,v in zip(z,read(Y/'menu/panel.gz'),strict=True):
  assert alias(v['seed'])==x['root']and x['y2']==v['y']and x['proof']==v['proof']
 import xlci
 nat=xlci.natural()
 rows=load(binding['files'][1]);labs=[]
 for a,s in zip(rows,nat,strict=True):
  i,t,h,w,y,m,act,floor,_,_,idx=s
  assert [i,t,h,w,act,floor,idx]==a['id']and (act==1 and bool(m[0]))==('raw'in a)
  labs.append([y,m])
 put(Z/'baseline/natural-truth.gz',labs)
 put(k/'aligned.json',dict(predictions=ref(f),labels=ref(g),dev=ref(Z/'baseline/natural-truth.gz'),code=fh(Path(__file__))))
 print('joined',len(z),sum(x['eligible']for x in z),len(labs),now())
if __name__=='__main__':
 with job('join'):run(*map(int,sys.argv[1:]))
