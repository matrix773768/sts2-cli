"""Cost and impact at the first divergent menu. Exploratory fractions, never post-select the final strategy."""
from readout2 import *
from menus2 import cn
from rarity2 import CORE,OPEN
def singles(name,peek):
 v=paired(name,not peek)
 cfg=lock(name);arm=cfg['arm']
 rows=[];allrows=[]
 for x in v:
  s=x['seed'];t=x['first'];new=old='';stage=0;group='same';menu='';f=0;stack=0;upgrade=0;visible=None
  if t is not None:
   p=U/f'race/{name}/{s}-{arm}.gz';assert fh(p)==x['hashC'];a=read(p)
   y=next(y for y in a['world']['rows']if y['step']==t);q=next(y for y in a['query']if y['step']==t)
   opts=[cn(c['projection']['deck'][-1])for c in y['ov']['candidates'][:3]]+['~']
   old=opts[y['ov']['base']];new=opts[y['action']];f=y['ov_pre']['floor'];menu='|'.join(opts[:3]);stage=3 if q['after']else y['ov_pre']['act'];visible=q['boss']
   stack=sum(k['kind']==new.rstrip('+')for k in y['ov_pre']['deck'])
   upgrade=int(new.endswith('+'))
   if stage==3:group='core'if new.rstrip('+')in CORE else 'open'if new.rstrip('+')in OPEN else 'other'
   else:group='ordinary'+str(stage)
  r=dict(seed=s,step=t,stage=stage,floor=f,group=group,menu=menu,base=old,new=new,copy=stack,upgraded=upgrade,boss=visible,yL=x['clear2L'],yC=x['clear2C'])
  rows.append(r)
  allrows.append((r,x))
 g=defaultdict(list)
 for r,x in allrows:
  if x['changed']:
   g['changed'].append(x);g['group-'+r['group']].append(x);g['in-'+r['new'].rstrip('+')].append(x);g['out-'+r['base'].rstrip('+')].append(x)
  else:g['same'].append(x)
 stats=[]
 for k,vs in g.items():
  if k.startswith(('in-','out-'))and len(vs)<10:continue
  stats.append(dict(part=k,**stat(vs,name=name+k)))
 if not peek:
  tab('changes-'+name,rows);tab('first-'+name,stats)
 print(name,len(rows),[(r['part'],r['n'],r.get('saved'),r.get('lost'),round(100*r.get('delta',0),1))for r in stats if not r['part'].startswith('out-')])
if __name__=='__main__':
 singles(sys.argv[1],len(sys.argv)>2)
