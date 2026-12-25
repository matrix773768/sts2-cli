"""Opportunity-conditional summaries only. Donor-cluster intervals average conditions inside each root.
Price controls come from depth-only records locked before the independent keyed FULL run."""
from nbase import *
from ncp import csvtext
import deep_eval as ev
import numpy as np
from statistics import fmean
V=('hp','net','saved','now','next','finish','steps','qcpu','turnkill')
def point(r):
    return np.array([-r['loss'],r['win'],-r['resource'],-r['now'],-r['next'],r['finish'],r['physical'],r['price']/1e6,r['same_turn_win']])
def weighted(table):
    donors=sorted({x['master']for x in table})
    ids={x:k for k,x in enumerate(donors)}
    col=['hp','vs_w','net','saved','now','next','ahead','miss']
    arr=np.zeros((len(ids),len(col)+1))
    for x in table:arr[ids[x['master']]]+=[1]+[x[k]for k in col]
    mean=arr.sum(0)[1:]/len(table)
    rng=np.random.default_rng(241229)
    z=rng.integers(len(ids),size=(4096,len(ids)))
    tot=arr[z].sum(1);both=tot[:,1:]/tot[:,:1]
    lo,hi=np.quantile(both,[.025,.975],axis=0,method='linear')
    return {k+t:v for k,a,b,c in zip(col,mean,lo,hi)for t,v in [('',float(a)),('_lo',float(b)),('_hi',float(c))]}
def frame(s,r,index):
    pre=s['pub']['board'];high=len(pre['hand']);bag=sum(q for a,q in pre['bag'])
    valid=[v for v in r if all(q is not None for q in v)]
    assert valid,(s['root'],s['i'])
    y=np.array([[point(v)for v in q]for q in valid])
    avg=y.mean(0);base=avg[0];w=avg[1];draw=avg[2]
    assert all(np.isclose(arm[0]-base[0],arm[5]-base[5])for arm in avg)
    # Labels describe visible changes; no assumption that the last N cards are simple draws after a trigger.
    shift=sum(v[2]['after1']is not None and v[2]['after1']['discard']<len(pre['discard'])for v in valid)
    c=dict(index=index,role=s['role'],source=s['root'],id=s['i'],cell=s['row']['cell'],master=s['row']['master'],enc=s['row']['enc'],
        saturated=int(s['saturated']),eligible_w=s['w_access'],protected=int(s['protected']),turn=pre['round'],starting=pre['hp'],
        n=len(valid),expected=len(r),draw=s['paths']['draw']['witness']['card'],hand=high,unknown=bag,
        known_top=len(pre['top']),known_bottom=len(pre['bottom']),discard=len(pre['discard']),discard_decrease=shift,
        root_changed=int(s['paths']['P']['path']!=s['paths']['W']['path']),opts=len({v[2]['observed']for v in valid}),
        plans=len({tuple(v[2]['action'])for v in valid}),next_views=len({sig(v[2]['next_hand']) for v in valid}),
        pos=int(np.sum(y[:,2,0]>y[:,0,0])),neg=int(np.sum(y[:,2,0]<y[:,0,0])),
        P_end=base[5],W_end=w[5],draw_end=draw[5],width_net=float(w[1]-base[1]),full=float(draw[0]-base[0]),
        vs_W=float(draw[0]-w[0]),lift=float(w[0]-base[0]),flip=float(draw[1]-base[1]),immediate=float(draw[3]-base[3]),
        next=float(draw[4]-base[4]),drinks=float(draw[2]-base[2]),P_win=base[1],W_win=w[1],new_win=draw[1])
    return {k:(float(v)if isinstance(v,np.generic)else v)for k,v in c.items()},y
def metrics(tag):
    p=ev.cc.CH/tag;d=ev.YARD/tag
    evidence=read(p/'physical.json');assert evidence['observations']==fh(p/'observations.gz')
    lock=read(d/'locked.json')
    assert evidence['lock']==fh(d/'locked.json') and lock['frozen']==fh(d/'decisions.gz')
    raw=read(p/'observations.gz');dec=read(d/'decisions.gz')
    samples=read(p/'spec.gz')['roots']
    each=[];worlds=[];selections=[];index=defaultdict(list)
    for i,(s,y)in enumerate(zip(samples,raw,strict=True)):
        x,z=frame(s,y,i);each.append(dict(study=tag,**x));worlds.append(z)
    for line in dec:
        k=line['i'];s=samples[k];r=each[k];y=worlds[k];a=line['arm'];dose=line['dose']
        start=0 if a=='P'else 1
        assert a in ('P','W','width')
        for rule in (['base']if dose=='base'else['D1','D2','zero']):
            changed=0 if rule=='base'else line[dict(D1='choose1',D2='choose2',zero='loose')[rule]]
            sel=2 if changed else start
            mean=y.mean(0);x=mean[sel];src=mean[start];delta=x-mean[0]
            w=dict(tag=tag,frame=r['role'],arm=a,dose=dose,rule=rule,index=k,master=r['master'],
                n=r['n'],changed=changed,proved=line['incomplete']==0,eligible=line['eligible'],
                paid=line['paid_k'],flips=int(line['choose1']!=line['choose2']),overturn=int(line['choose2'] and not line['choose1']),
                advice=float(mean[2,0]-src[0]),first_c=line['one'],next_c=line['two'],cpu=line['paired_cpu']/1e6,
                extra=line['side_cpu']/1e6,width=line['width_cpu']/1e6,cells=line['cells'],steps_extra=line['moves'],charges=line['bcd'],
                direct=int(r['root_changed']),vs_w=float(x[0]-mean[1,0]),ahead=float(x[0]-src[0]),miss=float(max(mean[:,0])-x[0]),
                rescued=int(np.sum(y[:,sel,1]>y[:,0,1])),lost=int(np.sum(y[:,sel,1]<y[:,0,1])),
                rescued_w=int(np.sum(y[:,sel,1]>y[:,1,1])),lost_w=int(np.sum(y[:,sel,1]<y[:,1,1])),
                **{v:float(b)for v,b in zip(V,delta)})
            index[r['role'],a,dose,rule].append(w);selections.append(w)
    result=[]
    for (group,a,dose,rule),rows in index.items():
        assert len(rows)==sum(q['role']==group for q in each)
        def total(k):return sum(x[k]for x in rows)
        hit=[x for x in rows if x['changed']]
        n=len(rows)
        result.append(dict(tag=tag,frame=group,arm=a,dose=dose,rule=rule,n=n,donors=len({x['master']for x in rows}),
           pairs=total('n'),eligible=total('eligible'),incomplete=n-total('proved'),mean_k=total('paid')/n,
           cpu=total('cpu')/n,extra=total('extra')/n,vs_width=total('cpu')/total('width')if total('width')else None,
           moves=total('steps_extra')/n,cells=total('cells'),inner_quotes=total('charges'),change=len(hit),flips=total('flips'),
           deeper_only=total('overturn'),change_hp=fmean(q['ahead']for q in hit)if hit else None,
           right=sum(v['ahead']>0 for v in hit),worse=sum(v['ahead']<0 for v in hit),rescued=total('rescued'),lost=total('lost'),
           rescued_w=total('rescued_w'),lost_w=total('lost_w'),follow_extra_ms=total('qcpu')/n,
           **weighted(rows)))
    result.sort(key=lambda q:(q['frame'],q['cpu'],q['miss'],q['dose'],q['rule']))
    return each,result,selections
def main(*tags):
    primary=[];values=[];record=[];paths=[];checks=[]
    for tag in tags:
        each,table,picks=metrics(tag)
        on=ev.YARD/tag
        doc=read(on/'locked.json')
        proof=read(ev.cc.CH/tag/'physical.json')
        info=read(on/'replay/readback.gz')
        artifact=put(on/'tables.gz',dict(series=each,summary=table,detail=picks))
        checks.append(dict(tag=tag,series=artifact,method=doc,proof=proof,certificates=info['counts'],maximum=info['max_c_diff'],
           eval=read(ev.cc.CH/tag/'done.gz')['bill'],planning=read(on/'done.gz')['bill'],cpu_verifier=info['bill']))
        primary+=each;values+=table
        record+=[q for q in picks if q['rule']=='D2'and q['dose']in('calibrated','bill','k1','k4','k8')]
        focus={q['index']for q in each if q['source']=='ah1'and q['id']in(74,226,306)}
        screen=[q for q in picks if q['rule']=='D2'and q['dose']in('calibrated','bill','k4')and q['changed']]
        if screen:
            # Only illustration, not used to choose or rerun any configuration.
            focus|={pick(screen,key=lambda q:q['ahead'])['index']for pick in(min,max)}
        for i in sorted(focus):paths+=ev.path(tag,i,0,['P','W','draw'])
        for v in table:
            if v['rule']in('base','D2')and v['dose']in('calibrated','base','bill','k1','k4','k8'):
                print(tag,v['frame'],v['arm'],v['dose'],v['n'],v['change'],*[round(v[n],3)for n in ['vs_width','hp','vs_w','ahead','miss']])
    outputs={name:put(D/('DEEP-'+name+'.csv'),csvtext(data))for name,data in [('OPPORTUNITIES',primary),('COST',values),
        ('CHANGES',record),('PATHS',paths)]}
    put(D/'DEEP-INDEX.json',dict(recheck=fh(Path(__file__)),runs=checks,tables=outputs))
if __name__=='__main__':main(*sys.argv[1:])
