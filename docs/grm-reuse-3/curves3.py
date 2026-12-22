"""Clock, course history, exact costs and independent task accounting."""
from base import *
def growth():
 plan=codecheck('plan');hist=[];tot=[];ad=[];records=log('measure')
 for j in range(plan['ns']):
  r=js(f'pre-pretrain{j}.json')
  assert r['F']['history'][0]==r['G']['history'][0]
  ad.extend(readtab('adapt-pretrain'+str(j)))
  for arm,u in r.items():
   costs=Counter()
   for i in range(9):
    if i:
     row=u['log'][i-1]
     for key in ['observations','discarded','corners','compare','comparable','mix0','mix1','mix2','train','labels','wait_s','restore','eval_s']:costs[key]+=row[key]
    for panel in ('history','dev'):
     a=np.array(u[panel][i])
     for g in [0,1,2,'all']:
      b=a[g]if g!='all'else a.mean(0)
      hist.append(dict(seed=SEEDS[j],arm=arm,family=g,split='monitor'if panel=='history'else 'dev',phase=i,step=i*plan['npre']//2048,
        tasks=i*plan['npre']//8,brier=b[0],interaction_log_mae=b[1],mix0=costs['mix0'],mix1=costs['mix1'],mix2=costs['mix2'],
        train_s=costs['train'],labels_s=costs['labels'],blocking_s=costs['wait_s']))
   assert sum(costs['mix'+str(j1)]for j1 in range(3))==plan['npre']
   assert costs['observations']+costs['discarded']==plan['npre']*128
   tot.append(dict(seed=SEEDS[j],arm=arm,n=plan['npre'],batch=256,params=u['trainable'],**costs,
     measured_vram=u['gpu']['max_allocated'],base_hash=u['model_hash'],step_replay=u['repeat']))
 for k,data in [('pretraining-curve',hist),('pretraining-cost',tot),('transfer-cost',ad)]:table(k,data)
 print('cost',[(k,round(sum(v[k]for v in tot),3))for k in ['observations','discarded','corners','compare','comparable','train','labels']])
def clock():
 cfg=codecheck('freeze')
 rows=[];teach=[];lat=[];times=[];ledger=[]
 for tag in ['pilot','train','dev','main']:
  items=names(tag)
  for c in items:
   costs=block(path('model',c))['seconds']
   teach.append(dict(tag=tag,env=c,binary=costs[0],local_fit=costs[1],evidence=costs[2],total=costs[3],lessons=296,labels=296*56,
     unary_scan=200*4200,chain_scan=96*105000))
   if tag=='train'or(tag=='pilot'and c==items[0]):continue
   v=load(path('roles/'+tag,c));z=load(path('pred/'+tag,c));n=len(z['id'])
   used=(np.where(z['rank']>0,z['rank'],128)).sum()
   if tag!='main':
    ledger.append(dict(tag=tag,env=c,n=n,arms=len(z['arms']),checks=used,seconds=float(z['wall'])))
    continue
   for j,name in enumerate(v['labels']):
    dose,identity,arm=name.split('/')
    lat.append(dict(env=c,arm=arm,seed=SEEDS[int(identity)],n=n,s=v['timing'][j],ms=v['timing'][j]*1000/n))
   r=z['costs'].sum(0)/1e9
   rows.append(dict(env=c,n=n,seconds=z['wall'].item(),setup=z['setup'].item()/1e9,subexpr_s=r[0],network_s=r[1],prep_s=r[2],parent_selection_s=r[3],
     rank_and_residual_s=z['timing'].sum()/1e9,static_slots=3*210000*n,edge_index=int(z['edgecount']),leaf_rows=n*24*140,triple_rows=n*24*4200,checks=int(used)))
   for j,name in enumerate(z['arms']):
    rank=z['rank'][:,j]
    v0=z['timing'][:,j].sum(0)/1e9
    times.append(dict(env=c,arm=name[0],seed=SEEDS[int(name[1])],n=n,all_edges=int(z['edgecount'])*n if name[0]!='E'else 0,
      scored_triples=4200*n if name[0]!='E'else 0,extra_scan=2*210000*n if name[0]!='E'else 0,
      proposals=int(z['length'][:,j].sum()),skips=z['dups'][:,j].sum(),paid=np.where(rank>0,rank,128).sum(),
      path_s=v0[0],prepare_s=v0[1],propose_s=v0[2],reorder_s=v0[3],verify_s=v0[4]))
 for k,v in [('teaching',teach),('inference',lat),('shared-cost',rows),('cpu-cost',times),('prior-calls',ledger)]:table(k,v)
 print('all',sum(v['paid']for v in times),sum(v['seconds']for v in rows))
if __name__=='__main__':
 with job('curves-'+sys.argv[1]):(growth if sys.argv[1]=='learn'else clock)()
