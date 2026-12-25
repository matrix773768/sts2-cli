"""Donor-cluster uncertainty, method coverage, accounting, and new/omitted victory ledgers."""
from nbase import *
from ncp import csvtext
import numpy as np
from pathlib import Path
import statistics as st
MAIN=['cost','proposal','cycles','wall','gen']
SAVED=['roots','donors','found','exclusive','hit','target','first','lost','had','same_first_only','deployed',
 'has_c','near_any','near_cover','near_size','near_frac','gap','gap_n','band','unscored','new_better','plus_new',
 'w_win','win','lose_win','gain_win','better_win','worse_win','new_win','drop_p_win','had_p_win',
 'observed','reordered','fallback','truncated','proposed','matched','pure_hit','pure_exclusive','pure_win','pure_near',
 'paths','recalled','exposed_frac','exposed','bare','bare_keep','bare_same','only_lead','extra_reveal',
 'n_ref','n_common','n_new','n_end','prop_different','committed','chose_conserve','empty','invalid','saturated',
 'steps','native','light','crows','calls','bq','cq','more','target_step','target_step_n','first_win','first_win_n','proposal_ns']+[name+mod for name in MAIN for mod in ('_avg','_p50','_p95')]
Q=[('found','exclusive'),('hit','target'),('lost','had'),('near_any','has_c'),('lose_win','w_win'),('bare_keep','bare'),('bare_same','bare'),('cost','P.cost'),('proposal','P.proposal'),('cycles','P.cycles'),('cost','W.cost')]
def divide(a,b):return a/b if b else None
def line(tag,name,group,g,b):
    if group not in b:b0={}
    else:b0=b[group]
    values={k:g.get('nref' if k=='n_ref' else k)for k in SAVED}
    r=dict(study=tag,arm=name,stratum=group,
       policy_ratio=divide(g['cost'],b0.get('cost')),proposal_ratio=divide(g['proposal'],b0.get('proposal')),
       cycle_ratio=divide(g['cycles'],b0.get('cycles')),relative_wall=divide(g['wall_avg'],b0.get('wall_avg')),
       **values)
    return r
def boot(tag,scores,rep):
    ids=sorted({s['world']for s in scores['P']})
    ix={k:i for i,k in enumerate(ids)}
    n=len(ids);rows=[]
    for name in sorted(scores):
        # Bootstrap by original identity. Normal and derived rows use the same resample.
        x=np.zeros((n,len(Q),2))
        records=scores[name]
        for j,z in enumerate(records):
            assert z['id']==scores['P'][j]['id']==scores['W'][j]['id']
            assert z['world']==scores['P'][j]['world']==scores['W'][j]['world']
            i=ix[z['world']]
            for k,(a,b)in enumerate(Q):
                x[i,k,0]+=z[a]
                x[i,k,1]+=scores[b[0]][j][b[2:]]if '.'in b else z[b]
        seed=2212677
        r=np.random.default_rng(seed);arr=[]
        for off in range(0,rep,128):
            cnt=min(rep-off,128);b=r.integers(n,size=(cnt,n))
            w=np.bincount((np.arange(cnt)[:,None]*n+b).ravel(),minlength=n*cnt).astype('f8').reshape(cnt,n)
            arr.append((w@x.reshape(n,-1)).reshape(cnt,len(Q),2))
        draws=np.concatenate(arr)
        for j,(item,base)in enumerate(Q):
            v=x[:,j];num,den=v.sum(0)
            a,b=draws[:,j].T;mask=b>0
            good=v[:,1]>0;donors=int(good.sum())
            ratio=divide(num,den)
            if donors:
                lo,hi=np.quantile(a[mask]/b[mask],[.025,.975]);per=float((v[good,0]/v[good,1]).mean())
            else:lo=hi=per=None
            rows.append(dict(study=tag,arm=name,numerator=item,base=base,value=ratio,donor_mean=per,n=int(num),d=int(den),lo=lo,hi=hi,
                donors=n,contributing=donors,rep=rep,empty=int(rep-mask.sum()),seed=seed))
    return rows
def build(tag,rep=2048):
    d=T/'roots'/tag;path=d/'main';q=read(path/'second.gz')
    assert q['proof']==fh(d/'done.gz') and q['summary']==fh(path/'groups.gz') and q['rows']==fh(path/'roots.gz')
    s=read(path/'roots.gz');a=read(path/'groups.gz')
    cfg=read(d/'lock.json');o=T/'curves'/tag
    rows=[];cells=[];cases=[];pure=[];charge=defaultdict(Counter)
    front=[dict(study=tag,arm=k,min_block=t,**z)for k,t,z in read(path/'front.json')]
    for arm in cfg['order']:
        for key,k in a[arm].items():
            summary=line(tag,arm,key,k,a['P'])
            if key=='all':rows.append(summary)
            elif key[0]in '12' or key.startswith(('order/','kind/'))or key in ('single','multi','no_pot','has_pot','branching','p_horizon','p_closed'):
                cells.append(summary)
        for v in s[arm]:
            if v['lose_win']or v['gain_win']or v['drop_p_win']or v['worse_win']or v['better_win']:
                cases.append(dict(study=tag,arm=arm,**{k:v[k]for k in ['id','world','cell','enc','lose_win','gain_win','drop_p_win','worse_win','better_win','ref_hp','max_hp','pfree']}))
            pure.append(v['scope'])
        assert a[arm]['all']['hit']==a[arm]['all']['had']+a[arm]['all']['found']-a[arm]['all']['lost']
    # In particular, report neural work separately from projection and native fallback.
    for str_i,(h,*_)in read(d/'done.gz')['files'].items():
        i=int(str_i);f=d/f'items/{i//128:04d}/{i}.gz'
        assert fh(f)==h
        for name,item in read(f)['data'].items():
            details=item.get('student')or {}
            charge[name].update(dict(checked=1,scored=details.get('scored',0),pulled=details.get('pulled',0),
                    promoted=details.get('ranked',0),queue_ns=details.get('setup_ns',0),
                    roots_scored=int(bool(details.get('scored'))),roots_promoted=int(bool(details.get('ranked'))),
                    reachable_ends=len(item['outcomes']),planned=len({tuple(v[0])for v in item['outcomes']if v[5]}),
                    parent_only=sum(not v[5]for v in item['outcomes']),fallback_root=int(not any(v[5]for v in item['outcomes'])),
                    mechanism=int(item['scope']in('mechanism','reactive','chain')),reveals_draw=sum(a[1]=='unknown_draw'for a in item['reveals']),
                    reveals_other=sum(a[1]!='unknown_draw'for a in item['reveals'])))
    charges=[dict(study=tag,arm=name,**row)for name,row in sorted(charge.items())]
    results={'all':rows,'slices':cells,'queues':charges,'outliers':cases,'front':front,'bounds':boot(tag,s,rep)}
    idx={k:put(o/(k+'.csv'),csvtext(v)) for k,v in results.items()if v}
    put(o/'index.json',dict(sources=fh(path/'second.gz'),code=fh(Path(__file__)),files=idx))
    print(tag,len(s),len(rows),len(cells),len(cases),len(front),flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:build(k,4096 if k.startswith('late')else 2048)
