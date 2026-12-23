"""Independent event-to-count bridge, operating only on closed development decisions."""
from base2 import *
from readout2 import ci
def observe(b):
 e=b['events'];z=Counter()
 z.update(attacks=0,vuln=0)
 for k,u in enumerate(e):
  if u[5]=='Tremble':
   z['plays']+=1
   if u[13]!=None and u[11]<u[13]:z['up']+=1
  if u[6]=='Attack'and u[10]==1:
   z['attacks']+=1;z['vuln']+=int(u[11]>0)
  if u[5]and u[2]==1:
   z['turn1']+=1;z['attack1']+=int(u[6]=='Attack')
 return z
def run():
 a={int(v['seed']):v for v in readtab('next-encounter')};r={int(v['s']):v for v in readtab('worlds-tremble')}
 groups=defaultdict(list);out=[];skips=0
 for file in sorted((U/'observed').glob('*.gz')):
  guard()
  for u in read(file):
   j=u['z'];s=j['s'];x=r[s];y=a.get(s);m,n=u['T'],u['A']
   assert m['seed']==n['seed']==s
   assert {x['hashL'],x['hashC']}=={m['hash'],n['hash']}
   f=m['fights'][0];g=n['fights'][0]
   if not y:
    assert any(f[k]!=g[k]for k in ['floor','act','enc']);skips+=1;continue
   assert f['enc']==g['enc']==y['enc'] and int(y['step'])==m['t']==n['t']
   data={}
   for tag,p in [('T',f),('A',g)]:
    z=observe(p)
    for k,h in dict(attacks=z['attacks'],vuln=z['vuln'],played=int(z['plays']>0),pluses=int(z['up']>0),entry=p['entry'],end=p['end'],win=int(p['win'])).items():assert (int(y[tag+k]=='True')if k=='win'else int(y[tag+k]))==h
    data[tag+'turn1']=z['turn1'];data[tag+'attack1']=z['attack1']
   delta=f['end']-f['entry']-g['end']+g['entry']
   assert delta==int(y['swing'])
   if int(y['kept']):continue
   p=U/'race/opportunities'/f'{s}-L.gz';assert fh(p)==x['hashL']
   w=read(p)['world'];q=next(q for q in w['rows']if q['step']==j['step'])
   assert q['action']==j['other']
   i=q['action'];alt=q['ov']['candidates'][i]['projection']['deck'][-1]if i!=3 else None
   typ=alt['card_type']if alt else 'skip'
   assert not alt or alt['kind']==j['name'].rstrip('+')
   row=dict(seed=s,step=j['step'],card=j['name'],type=typ,hp=delta,sameHP=f['entry']==g['entry'],room=f['room'],L=x['L'],T=x['T'],**data)
   out.append(row)
   for k in ['all',typ,'room-'+f['room'],'equal'if row['sameHP']else 'unequal']:groups[k].append(row)
 assert len(a)+skips==len(r)
 tab('opportunity-cost',out)
 stats=[]
 for tag,vs in groups.items():
  h=np.array([u['hp']for u in vs]);d=np.array([u['Tattack1']-u['Aattack1'] for u in vs])
  b=ci([int(v['L'])if v['L']!='?'else '?'for v in vs],[int(v['T'])if v['T']!='?'else '?' for v in vs],tag)
  def se(x):return x.std(ddof=1)/math.sqrt(len(x))if len(x)>1 else 0.
  stats.append(dict(group=tag,encounters=len(h),hp=h.mean(),error=se(h),same=sum(h==0),better=sum(h>0),worse=sum(h<0),first_attacks=d.mean(),att_se=se(d),**b))
 tab('alternative-type',stats)
 put(X/'audit-events.json',dict(events=len(a),skipped=skips,eligible=len(out),digest=sig(out)))
 print([(q['group'],q['encounters'],round(q['hp'],2),q.get('net'))for q in stats])
if __name__=='__main__':
 with job():run()
