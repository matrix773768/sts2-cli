from brbase import *
from brplay import produce,result
from brold import query
def plans():
 import bv,public8
 a=[];jobs=[]
 for j,(r,d)in enumerate(result('parity')):
  s=r[0];p=U/r[2];assert fh(p)==r[3]and s==ids('pilot')[j]
  w=read(p);menus=list(public8.candidates(w));assert menus
  ix=rng('pilot',j).integers(len(menus));t=menus[ix]['step']
  q=query(w,t);base=q['decision']['base']
  a.append(dict(seed=s,step=t,base=base,path=r[2],source=r[3],parent='U',query=sig(q),section='pilot'))
  for i in range(4):
   if i!=base:jobs.append([f'branch/pilot/{i}',s,'L',[t,i,sig(q)]])
 put(U/'design/pilot.gz',a)
 print(len(a),len(jobs))
 produce('pilotbranches',jobs,workers=7)
if __name__=='__main__':
 with job():plans()
