"""Exploratory confound check of an observed auto association. No re-selection."""
from db import *
import brmath as bm
from dscore import ci
def main():
 a=readtab('events');vs=[]
 for r in a:
  path=(U/'tasks/menu'if r['cohort']=='independent'else P/'tasks/fit')/f"{int(r['slot']):05d}.gz"
  vs.append(read(path)['summary']['view'])
 prog=unbind(lock('auto')['programs'])['S'][7];assert prog['id'].startswith('6f25c16039')
 z=bm.Engine(vs).result(prog)[:,3,1];decks=[v['states'][3]['deck'] for v in vs]
 has=np.array([any(c['card_type']=='Power'for c in d)for d in decks]);y=np.array([int(r['started'])for r in a])
 role=np.array([r['cohort']for r in a]);act=np.array([v['pre']['act']for v in vs]);length=np.array(list(map(len,decks)))
 out=[];one=np.ones(len(a))
 for case,b in [('constant',[one]),('presence',[one,has]),('presence_act_size',[one,has,act,length]),('among_power',[one])]:
  ok=has if case=='among_power'else np.ones(len(a),bool)
  tr=(role=='history')&ok
  def pred(cols):
   x=np.stack(cols,1);w=np.linalg.lstsq(x[tr],y[tr],rcond=None)[0]
   return np.clip(x@w,0.,1.)
  gain=(y-pred(b))**2-(y-pred([*b,z]))**2
  for k in ['history','new','independent']:
   ix=(role==k)&ok
   out.append(dict(program=prog['id'],case=case,role=k,events=y[ix].sum(),**ci(gain[ix])))
 tab('exploratory-control',out)
 print([(r['case'],r['n'],r['improvement'],r['low95'],r['high95'])for r in out if r['role']=='independent'])
if __name__=='__main__':
 with job():main()
