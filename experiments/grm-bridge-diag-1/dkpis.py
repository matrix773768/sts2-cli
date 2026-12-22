"""Descriptive effects and compression checks. No model selection."""
from db import *
from dscore import ci
def kpis():
 branch={r['model']:r for r in readtab('branch')};scores={r['model']:r for r in readtab('independent')}
 dims={r['model']:r for r in readtab('dimensions')};gr={(r['model'],r['target']):r for r in readtab('growth')}
 q=[];all0=[]
 for m,v in scores.items():
  base=m[2:]if m.startswith('X+')else m;u=dims.get(base,{});b=branch[m]
  all0.append(dict(model=m,dim=b['dims'],active=b['effective'],effective=u.get('effective'),pc1=u.get('pc1'),devBrier=b['brier'],flip=b['nonTie'],tie=b['tie'],one=b['takenSuccess'],mae=v['mae'],pick=v['fixedNet'],given=v['givenNet'],growth=gr[m,'growth']['mae'],opportunity=gr.get((m,'opportunity'),{}).get('mae')))
 rows={r['model']:r for r in all0}
 for prefix in ['','X+']:
  for w in [8,16,48,96]:
   a=[rows[f'{prefix}Q{i}_{w}']for i in range(5)]
   for k in 'effective pc1 devBrier flip one mae pick given growth opportunity'.split():
    v=[float(r[k])for r in a];q.append(dict(model=f'{prefix}Q_{w}',metric=k,mean=np.mean(v),low=min(v),high=max(v)))
 tab('random',q);tab('summary',all0)
 t=readtab('trace_ast');errs=readtab('world_errors')
 for k in ['position','absent','demand','extraDamage','pFeasible','conditionalDamage','strength']:
  t.append(dict(mode='extended',h=k,syntax='see extra-grammar' if k in ('position','absent')else 'no direct operator' if k!='strength'else 'local native only'))
 out=[]
 for r in t:
  k=r['h'];m='X+one_'+k;l='X+without_'+k
  if m in scores:
   d=ci([float(x['X'])-float(x[m])for x in errs if x['X']])
   r.update(singleMAE=scores[m]['mae'],singleGain=d['improvement'],low95=d['low95'],high95=d['high95'])
  if l in scores:r['addLastGain']=float(scores[l]['mae'])-float(scores['X+H0_8']['mae'])
  out.append(r)
 tab('program_trace',out)
 s0=readtab('parents');raw0=readtab('roster')
 p={r['seed']:r for r in s0};assert len(p)==2816 and not set(p).intersection(v['seed'] for v in raw0)
 copy0=old_summary();put(X/'natural-context.json',copy0)
def old_summary():
 return {k:old.readtab('256-natural-'+k)for k in ['summary','pairs']}
if __name__=='__main__':
 with job():kpis()
