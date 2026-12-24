"""Small-hand exhaustive audit. Read FULL actual evidence only. No engine or C labels."""
from pobase import *
from itertools import permutations
def elementary(b):
 return not b['choice'] and len(b['enemies'])==1 and not b['powers'] and all(c['kind'] in (
     'StrikeIronclad','DefendIronclad','AscendersBane','Bash','Dazed','Wound') and not c['cost_modifiers'] and c['affliction']=='None'and not c['enchantments'] for c in b['hand']) and \
     all(k=='Vulnerable' for k,v in b['enemies'][0]['powers']) and not any(n is not None for k,n in b['relics']) and not b['play']
def exhaustive(b,record):
 h=b['hand'];e=b['enemies'][0]
 d,n=e['attack'] or [0,0];gap=max(0,d*n-b['block']);price=5 if gap>=b['hp']else 6
 ix=[j for j,c in enumerate(h)if c['kind']in ('StrikeIronclad','DefendIronclad','Bash')]
 out={};count=0
 for length in range(0,len(ix)+1):
  for line in permutations(ix,length):
   vun=dict(e['powers']).get('Vulnerable',0)
   base=vun
   cost=b['energy'];total=0;guard=0;hp=e['hp']+e['block'];valid=True
   for j in line:
    c=h[j];cost-=c['cost']
    if cost<0 or total>=hp:valid=False;break
    total+=c['damage']*(3 if vun else 2)//2;guard+=c['block']
    if c['kind']=='Bash':vun+=2+int(c['level']>0)
   if not valid:continue
   count+=1
   if total>=hp:q=6000+2*cost
   else:q=price*total+12*min(gap,guard)+500*int(gap>=b['hp']>max(0,gap-guard))+min(8,guard)+min(cost,3)+min(3,vun-base)*5
   k=line[0] if line else 254
   out[k]=max(out.get(k,-100000),q)
 agreements=total=0;wrong=[]
 for idx,p,key,q,line,f,calls in record[2]:
  if key[0]not in out or q==-2147483648:continue
  total+=1;agreements+=q==out[key[0]]
  if q!=out[key[0]]:wrong.append([idx,q,out[key[0]]])
 return [count,total,agreements,wrong]
def results(tag):
 path=Q/'test'/tag
 logs=read(path/'done.json')
 data=[];d=Counter()
 for group in logs:
  p=read(resolve(group[0]['file'],path))['world']['por']
  audit=iter(x for x in p['light']['audit'] if x[0]==1)
  for r in p['public']:
   b=r['board'];n=len(r['legal'])-int(r['masked']is not None)
   if n<2 or b['choice'] is not None or b['play']or not b['enemies'] or len(b['enemies'])>8 or len(b['hand'])>10:continue
   t=next(audit);assert n==len(t[2])
   if elementary(b):data.append([group[0]['i'],r['step'],*exhaustive(b,t)])
  assert next(audit,None)is None
  for x in p['light']['audit']:
   if x[0]=='check':
    _,name,strict,wrong,b,z,i=x
    d['edge']+=1
    if elementary(b)and name in ('StrikeIronclad','DefendIronclad','Bash'):
     d['core']+=1
     d['miss']+=any(wrong)
     if any(wrong):print('diff',wrong,name,b['relics'])
 assert d['miss']==0
 return dict(tag=tag,rows=data,core=d,totals=[sum(x[j]for x in data)for j in (2,3,4)])
if __name__=='__main__':
 for tag in sys.argv[1:]:
  r=results(tag);print(tag,len(r['rows']),r['totals'],r['core'])
  put(Q/'test'/tag/'small.json',r)
