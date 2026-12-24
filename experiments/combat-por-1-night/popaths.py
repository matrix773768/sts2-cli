"""Read-only post-hoc attribution of matched fight traces. No rescore or action is executed.
Conditions on equal declared root *before* first divergence. Do not infer treatment effects
of a single mechanism from the group means. All menus here are native options, not forecasts.
"""
from pobase import *
from pojourney import divergence,fetch
from poresults import write_csv

def address(k,z):
 if 'chosen'not in z:return None
 ix=z['chosen'];o=z['options'][ix];assert o['actions']
 return dict(path=o['actions'],end=o['end'],score=z['scores'][ix]if z.get('scores')else None)
def choice(z):
 e=address(None,z)
 if not e:return None
 return dict(path=e['path'],score=e['score'],end=sig(e['end']),hp=e['end']['hp'])
def classify(u,v,g):
 if g['root']=='same':return dict(group='unchanged')
 if g['root']=='asynchronous':return dict(group='asynchronous')
 j=g['LStep'];assert j==g['WideStep']<=g['step']
 a,b=[next(y for y in d['world']['search_log']if y['step']==j)for d in (u,v)]
 assert a['legal']==b['legal']and a['turn']==b['turn']
 pathL=address('L',a);pathW=address('Wide',b)
 if g['L']!='plan' or g['Wide']!='plan':
  return dict(group='other',mechanism=g['L']+' / '+g['Wide'])
 assert pathL and pathW
 delta=g['step']-j
 assert pathL['path'][delta]==g['LAt']and pathW['path'][delta]==g['WideAt']
 assert pathL['path'][:delta]==pathW['path'][:delta]and g['LAt']!=g['WideAt']
 def check(t,m):
  return (any(y['actions']==t['path'] for y in m['options']),any(y['end']==t['end']for y in m['options']))
 old,oldEnd=check(pathL,b);new,newEnd=check(pathW,a)
 gap=None if None in (pathL['score'],pathW['score'])else pathW['score']-pathL['score']
 return dict(group='plan',old_in_wide=int(old),new_in_L=int(new),old_end=int(oldEnd),new_end=int(newEnd),
             same_end=int(pathL['end']==pathW['end']),margin=gap)
def describe(sample,g):
 a=sample['world'];f=a['settled'][0]
 assert g['step']==0
 h=a['audit_root_public']['board'];z=a['search_log'][0];k=f['actions'][0][2]
 item=next((t for t in a['por'].get('additional',[])if t['step']==0),None)
 info=dict(action=k,index=f['actions'][0][1],hand=[[c['kind'],c['cost'],c['level']]for c in h['hand']],startPotions=h['potions'],
        plan=choice(z),drank=f['potions'],drinks=[x for x in f['actions']if 'Potion'in x[2]],menu=z['count'],
        decision=z['baseline_binding'],hp=f['hp'],steps=len(a['tape']),tape=sig(a['tape']))
 if k.startswith('PlayCard'):info['card']=h['hand'][int(k.split('hand_idx: ')[1].split(',')[0])]['kind']
 if item:info.update(extra={key:item[key]for key in ('actions','chosen','keys','values','margin')},quotes=[[s.get('quote')for s in batch]for batch in item['samples']])
 return info
def run_one(t):
 tag,s,left,right,selected=t
 src=Q/'runs'/tag
 a,b=fetch(left,src),fetch(right,src)
 out=[];examples=[]
 for j,(u,v)in enumerate(zip(a['duels'],b['duels'],strict=True)):
  if not u['verified']or not v['verified']:continue
  g=divergence(u,v,s,j,tag)
  m=classify(u,v,g);out.append(dict(g,**m))
  if (s,j)in selected and g['step']==0:
   examples.append(dict(g,**m,source=[left,right],formal=describe(u,g),candidate=describe(v,g)))
 return out,examples
def tasks(limit):
 selected={(x['seed'],x['idx'])for x in read(X/'secondary.json')['selected']}
 for tag in ['Battle0','Battle1','Battle2']:
  base=Q/'runs'/tag;assert fh(base/'data.gz')==read(Q/'review'/tag/'done.json')['link']
  items=read(base/'data.gz');idx={(r['seed'],r['arm']):r['artifact']for r in items}
  for r in items:
   if r['arm']!='Wide' or r['id']>=limit:continue
   s=r['seed'];yield tag,s,idx[s,'L'],idx[s,'Wide'],selected
def summarize(rows):
 output=[]
 def emit(panel,kind,label,items):
  if not items:return
  z=dict(panel=panel,by=kind,key=label,n=len(items),ancestors=len({x['seed']for x in items}),
     better=sum(x['hp']>0 for x in items),worse=sum(x['hp']<0 for x in items),
     hp=sum(x['hp']for x in items),added=sum(x['won']==1 for x in items),lost=sum(x['won']==-1 for x in items),
     drinks=sum(x['pot']for x in items))
  output.append(z)
 for panel in ('all','A2Elite','A2Boss'):
  group=[x for x in rows if panel=='all'or panel=='A'+str(x['act'])+x['room']]
  emit(panel,'base','all',group)
  for key in sorted({x['group']for x in group}):emit(panel,'root',key,[x for x in group if x['group']==key])
  g=[x for x in group if x['group']=='plan']
  for var in ['old_in_wide','new_in_L','old_end','new_end','same_end']:
   for i in [0,1]:emit(panel,var,i,[x for x in g if x[var]==i])
  for i in [0,1]:
   for j in [0,1]:emit(panel,'old_end/new_end',str(i)+'/'+str(j),[x for x in g if x['old_end']==i and x['new_end']==j])
  def margin(x):
   y=x['margin']
   if y is None:return 'no paired scores'
   if abs(y)<1e-4:return 'near tie'
   if abs(y)<=1:return '0 to 1'if y>0 else '-1 to 0'
   return 'over 1' if y>0 else 'under -1'
  for name in sorted({margin(x)for x in g}):emit(panel,'score gap',name,[x for x in g if margin(x)==name])
  for arm in ['L','Wide']:
   for name in sorted({x[arm]for x in group}):emit(panel,arm,name,[x for x in group if x[arm]==name])
 return output
def main(limit=512):
 pool=ProcessPoolExecutor(max_workers=5);data=[];cases=[];t0=clock();t=0
 with pool:
  for rows,examples in pool.map(run_one,tasks(limit)):
   data.extend(rows);cases.extend(examples);t+=1
   if t%96==0:
    if not ARC:
     assert left()>750
     safe()
    print(now(),t,round(clock()-t0),flush=True)
 out=summarize(data)
 print(now(),len(data),len(cases),round(clock()-t0),out[0])
 if limit!=512:return
 assert len(data)==19148 and sum(x['hp']for x in data)==sum(x['sumHP']for x in read(X/'secondary.json')['divergence']if x['by']=='Wide')
 assert len({(x['seed'],x['idx'])for x in data})==len(data)
 assert len(cases)==sum(x['step']==0 for x in read(X/'secondary.json')['selected'])
 value=dict(rows=len(data),hash=sig(data),examples=cases)
 write_csv('paths',out)
 if ARC:
  assert read(X/'cases.json')==value
  assert (X/'cases.json').read_bytes()==raw(value)
  print('match rows + cases',value['hash'],sha(raw(value)))
 else:put(X/'cases.json',value)
if __name__=='__main__':main(*map(int,sys.argv[1:]))
