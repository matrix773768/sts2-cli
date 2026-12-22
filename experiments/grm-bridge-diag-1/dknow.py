"""A priori local events, trained only on FULL history. Diagnostic, not a deployment gate."""
from db import *
import dfeature as ft,brmath
from dscore import ci
def config():
 tag('knowledge-plan',dict(at=now(),measure=['openingPower','openingDamage','openingBlock','playedBlock','started'],human=dict(openingPower=['power','position'],openingDamage=['damage'],openingBlock=['block'],playedBlock=['block','greedyBlock','pFeasible'],started=['power','position','absent']),auto='one per event, smallest history-only univariate Brier across O/S/T first 8, stable order ties. No tuning on second training stratum or independent.',baseline='history 128 intercept vs univariate linear clipped predictions. Paired gain for same absolute Brier. First actual key skip only.',conditional='secondary position and power restricting decks containing powers. Censor unplayed at tape end. First attack and first Power are different probes.',labels='Power actual PlayCard, event by end of recorded fight. playedBlock = played a printed positive block card on turn 1, not realized block.',status='replicated endpoint needs positive gain in other training source and positive lower 95% in independent. Secondary exploratory.',files=files('dknow.py dlocal.py')))
def measure():
 plan=lock('knowledge-plan');z=ft.auto();pool={p['id']:p for k in ['O','S','T']for p in z[k][:8]}
 rows=[];vs=[]
 for domain in ['fit','menu']:
  for r in read(U/f'events/{domain}.gz'):
   if r.get('failure')or not r['complete']:continue
   i=r['slot'];view=read((P if domain=='fit'else U)/f'tasks/{domain}/{i:05d}.gz')['summary']['view']
   assert view['pre']['deck']==view['states'][3]['deck']
   rows.append({k:v for k,v in r.items()if k!='actions'});vs.append(view)
 a,b,c=ft.block(vs,pool);names=[*pool,*ft.h.NAMES]
 x=np.c_[a[:,3,:,1],b[:,3,:,1]].astype(float)
 ns={k:j for j,k in enumerate(names)}
 region=np.array([r['cohort']for r in rows]);out=[];cases=[]
 for v in rows:
  v['first']=v.get('first')or ''
 tab('events',rows)
 for event in plan['measure']:
  for restrict in ([0,1]if event in ('started','openingPower') else [0]):
   mask=x[:,ns['absent']]==0 if restrict else np.ones(len(rows),bool)
   fit=(region=='history')&mask;y=np.array([r[event]for r in rows])
   mu=np.nanmean(x[fit],0);xx=np.nan_to_num(x-mu);p0=y[fit].mean();w=xx[fit].T@(y[fit]-p0)/(xx[fit]**2).sum(0).clip(1e-9)
   pred=(p0+xx*w).clip(0,1);gain=(y[:,None]-p0)**2-(y[:,None]-pred)**2
   best=names[int(np.argmax(gain[fit,:len(pool)].mean(0)))]
   for name in [*plan['human'][event],best]:
    j=ns[name]
    for label in ['history','new','independent']:
     ix=(region==label)&mask;d=ci(gain[ix,j]);q=pred[:,j]
     out.append(dict(event=event,restrict=restrict,program=name,cohort=label,events=int(y[ix].sum()),missing=int(np.isnan(x[ix,j]).sum()),baseline=np.mean((y[ix]-p0)**2),brier=np.mean((y[ix]-q[ix])**2),slope=w[j],baseRate=p0,**d))
     if label=='independent':
      k=np.flatnonzero(ix)[np.argmax(abs(y[ix]-q[ix]))]
      cases.append(dict(event=event,restrict=restrict,program=name,seed=rows[k]['seed'],slot=rows[k]['slot'],value=x[k,j],prediction=q[k],actual=y[k]))
 tab('knowledge',out);tab('counterexamples',cases)
 print(len(rows),len(out),[(r['event'],r['program'][:10],r['improvement'])for r in out if r['cohort']=='independent'and not r['restrict']and r['low95']>0])
if __name__=='__main__':
 with job():
  if sys.argv[1]=='lock':config()
  else:measure()
