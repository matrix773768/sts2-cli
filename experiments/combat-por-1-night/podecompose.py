"""Explanatory accounting only. Never use these splits for selecting or dispatching a policy."""
from pobase import *
from statistics import fmean
from poresults import write_csv
def roots(plan):
 d=defaultdict(dict)
 for task in plan['steps']:
  if not task['tag'].startswith('Natural'):continue
  p=Q/'journey'/task['tag']
  for b in read(p/'done.json')['chunks']:
   for u in read(resolve(b,p)):
    key=u['seed'];m=u['arm']
    assert m not in d[key] and key==reg['confirmWorld'][task['start']+u['order']]['seed']
    d[key][m]=u
 assert len(d)==plan['n']and all(set(v)==set(plan['armOrder'])for v in d.values())
 return d
reg=read(X/'roster.gz')['worlds']
def run():
 plan=read(X/'protocol.json');summary=read(X/'results.json');p=read(X/'paired.gz')
 allr=roots(plan);per=[];paired=[]
 readouts=list(csv.DictReader((X/'tables/timing-blocks.csv').read_text('utf-8-sig').splitlines()))
 for model in p['armOrder'][1:]:
  idx=p['armOrder'].index(model)
  for i in range(8):
   sub={r['arm']:r for r in readouts if int(r['block'])==i}
   assert len(sub)==4
   a,b=sub['L'],sub[model]
   panel=p['worlds'][768*i:768*(i+1)]
   def total(j):return sum(bool(x[j])and x[j][1]for x in panel)
   base=total(2);alt=total(2+idx);assert base==int(a['wins'])and alt==int(b['wins'])
   per.append(dict(policy=model,block=i,first=768*i,last=768*(i+1)-1,positionL=int(a['position']),positionX=int(b['position']),
      winsL=base,winsX=alt,net=alt-base,pp=(alt-base)/7.68,speed=float(b['fullRate'])/float(a['fullRate'])))
  f=[(x['L'],x[model])for x in allr.values()if not x['L']['unresolved']and not x[model]['unresolved']]
  for act in (1,2):
   ent='entry'+str(act);boss='boss'+str(act);clear='clear'+str(act);hp='in'+str(act)
   names=sorted({x[boss]for q in f for x in q if x[ent]})
   assert all(not(a[ent]and b[ent])or a[boss]==b[boss]for a,b in f)
   net=0
   for name in names+['all']:
    both=[];single=[0,0];won=[0,0]
    for a,b in f:
     if not(a[ent]or b[ent]):continue
     if name!='all'and (a if a[ent]else b)[boss]!=name:continue
     if a[ent]and b[ent]:both.append((a,b))
     else:
      i=int(b[ent]);single[i]+=1;won[i]+=(a,b)[i][clear]
    x=sum(a[clear]for a,b in both);y=sum(b[clear]for a,b in both)
    aa=sum(a[clear]<b[clear]for a,b in both);bb=sum(a[clear]>b[clear]for a,b in both)
    assert y-x==aa-bb
    gap=y-x+won[1]-won[0]
    if name=='all':assert net==gap==sum(b[clear]-a[clear]for a,b in f)
    else:net+=gap
    donor=[(q[7],q[7+idx])for q in p['fights']if q[3]==act and q[4]=='Boss'and name in (q[5],'all')and q[7]and q[7+idx]]
    paired.append(dict(policy=model,act=act,name=name,pairs=len(f),reachedLonly=single[0],reachedXonly=single[1],wonLonly=won[0],wonXonly=won[1],
     both=len(both),winL=x,winX=y,added=aa,lost=bb,bothNet=y-x,singleNet=won[1]-won[0],totalNet=gap,
     entryHP=fmean(b[hp]-a[hp]for a,b in both),fixedN=len(donor),fixedHP=fmean(b[1]-a[1]for a,b in donor),
     fixedGain=sum(b[0]>a[0]for a,b in donor),fixedLoss=sum(b[0]<a[0]for a,b in donor),fixedNet=sum(b[0]-a[0]for a,b in donor)))
 for a in paired:
  if a['policy']=='Wide'and a['act']==2:print(a)
 write_csv('boss-account',paired);write_csv('blocks',per)
 print(now(),len(per))
if __name__=='__main__':run()
