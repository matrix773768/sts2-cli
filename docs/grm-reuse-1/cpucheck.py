"""Support replay for CPU accounting and checksum of the timing blocks. No decisions or model selection."""
from rank import *
def run():
 import scipy.special,sklearn.neural_network
 codecheck('freeze');codecheck('delivery')
 spans=[];result=[]
 for label in ['test','deep']:
  deep=label=='deep'
  peers=MULTI if deep else MAINS
  cols=MULTI if deep else (*BASE,'S','A','M','full')
  matches={};times={}
  for c in names(label)[:4 if deep else 8]:
   pub=load(file('public',c));p=file('models/strong',c);ref=load(p)
   start=time.process_time()
   tmp,_=local_fit(pub['lx'],pub['ly'],int(pub['nonce'][0]))
   t=time.process_time()
   if deep:nested_fit(pub['mx'],pub['my'],tmp,int(pub['nonce'][0]))
   end=time.process_time()
   assert tmp.keys()==ref.keys()and all(np.array_equal(tmp[k],ref[k])for k in tmp)
   if deep:deep_ties(pub)
   else:classify(tmp['lib']);ties(pub)
   last=time.process_time()
   spans.append(dict(env=c,label=label,first=t-start,second=end-t,keys=last-end,hash=fh(p)))
   times[c]=spans[-1]
   matches[c]=load(file('proof/strong',c))['proof']
  for family in cols:
   def select(name,key):
    return [v for v in readtab(name)if v['panel']==label and v[key].rstrip('01234')==family]
   a=select('timing','arm');b=select('accounting','method')
   reps=len(a)//(len(times)*12)
   assert len(b)==reps*len(times)and len(b)*12==len(a)
   cpu=sum(float(x['cpu'])for x in b)
   wall=sum(float(x['wall'])for x in b)
   total=np.array([int(x['total_ns'])/1e6 for x in a])
   mean=float(total.mean());n=len(a)
   warm=total[[x['env']!=next(iter(times))or x['index']!='0'for x in a]]
   admission=sum(t['keys']+t['first']+(0. if family=='one' else t['second'])for t in times.values())*reps
   row=dict(panel=label,method=family,n=n,cpu=cpu,block_wall=wall,cpu_ms=cpu*1000/n,mean_ms=mean,median_ms=np.median(total),without_first_pair_ms=warm.mean(),max_ms=total.max(),calls=np.mean([int(x['calls'])for x in a]))
   for k in ('feature','network','sort','summary','dispatch_ns','execution_ns','kernel_ns'):
    row[k.removesuffix('_ns')+'_ms']=np.mean([float(v[k])for v in a])*(1e-6 if k.endswith('ns') else 1000.)
   if family!='full':
    ct=0
    for unit in a:
     p=matches[unit['env']][int(unit['index']),peers.index(unit['arm'])]
     assert int(unit['calls'])==min(int(p[0])or 32,32)
     ct+=int(0<p[0]<=32 and p[2]==1)
    row.update(hit=ct,online_per_cpu=ct/cpu,teaching_and_setup=admission,including_support_per_cpu=ct/(cpu+admission),
     amortized_per_cpu=ct/(cpu+admission*(12/(128 if deep else 144))))
   result.append(row)
 table('support-cpu',spans);table('runtime',result)
if __name__=='__main__':
 with job('cost-replay'):run()
