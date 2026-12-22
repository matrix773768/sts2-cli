"""Strict bound ancestor exception for histories captured on the original runtime."""
from brbase import *
from brplay import produce,result
from brv2 import enable
def bound(k,s):
 tasks=[j for j in read(U/f'plan/{k}.gz')if j[1]==s]
 assert len(tasks)==3
 name=f'anchor-{k}-{s}'
 produce(name,tasks,workers=3,readers=1)
 origin=read(V/f'training/{s}-L.gz')
 r=[]
 for f,d in result(name):
  a=read(U/f[2]);t=a['forced'][0]
  assert a['world']['tape'][:t]==origin['world']['tape'][:t]
  r.append(f)
 put(U/f'{name}.json',dict(refs=r,ancestor=fh(V/f'training/{s}-L.gz')))
 enable()
 produce(name+'-check',[['v2-history',s,'L',None]],workers=1,readers=1)
 x=read(U/f'v2-history/{s}-L.gz')
 z=origin['world'];b=x['world']
 first=next(i for i,(m,n)in enumerate(zip(z['tape'],b['tape']))if m!=n)
 def where(w):return [(y['entry_step'],y['enc'])for y in w['settled']if y['entry_step']<=first][-1]
 put(X/f'{name}.json',dict(original=where(z),revision=where(b),divergence=first,assigned=tasks[0][3][0],paths=[v[:4]for v in r],matched=True))
 print('bound',s,first,where(z))
if __name__=='__main__':
 with job():bound(sys.argv[1],int(sys.argv[2]))
