"""Root-weighted causal summary, all registered treatments, independent streams."""
from activeenv import *
from tally import load,interval
from statistics import mean,median
import math
def smooth(x):
    return {k:round(v,8)if type(v)==float else v for k,v in x.items()}
def out(k,items):
    export(k+'.csv',[smooth(x)for x in items])
def pt(x,p):
    return sorted(x)[math.ceil(len(x)*p)-1]
def pack(x):return orjson.dumps(x).decode()
def orders(s):return (s.get('ss')or{}).get('orders',[])
def probes(prefix,s):
    for seq,rec in enumerate(orders(s)):
        bill,cost,unit,ns=rec.get('paid',(None,0,0,0))
        row=dict(prefix,probe=seq+1,work_in=rec['snap'][5],available=rec['size'],index=rec['order'],select_ms=rec['select_ns']/1.e6,
             committed=bill,expanded=cost,charged=unit,execute_ms=ns/1.e6,baseline=rec['snap'][7],leading=rec.get('leading'),
             action=None,child=None,kind='none',known=None,purchased=None,context=None,score=None,margin=None,weight=None,
             gap_first=None,gap_last=None,route_delta=None,located_delta=None,proxy_delta=None,erases=None,local_move=None,
             local_loss=None,predicted_loss=None,source_count=None,opposite=None,shallow=None,deep=None,work_out=None,
             net_physical=None,net_proxy=None,needs_proxy=None,old_proxy_price=None,new_owner_weight=None)
        if rec['order']is not None:
            _,j,k,(l,h),score,meta=next(z for z in rec['table']if z[0]==rec['order'])
            b=rec['before'][j];a=rec['after'][j]
            changes=[(a[i]-b[i])*.001 for i in [0,3,4]]
            row.update(action=j,child=k,kind='open'if h else 'menu',known=b[1],purchased=a[1]-b[1],context=meta[4]if not h else None,
               score=score,margin=meta[1],weight=meta[0],gap_first=l,gap_last=h,route_delta=changes[0],
               located_delta=changes[1],proxy_delta=changes[2],source_count=rec['records'][j][1],
               work_out=rec['snap'][5]+unit,opposite=int(changes[1]*changes[2]<-1.e-14))
            if bill:
                y=rec['hit']
                if not h:
                    row.update(local_move=int(y['first']!=y['chosen']),local_loss=y['bills'][y['first']]-y['deep'],
                            predicted_loss=meta[8],shallow=y['base'],deep=y['deep'])
                    dv=changes[1]
                else:
                    # Freshly opened node is at its initial price. Leave the
                    # residual priced by the old owner, moving only the hit.
                    assert y[4]>0 and abs(y[3]*(y[5]+y[6])-(a[3]-b[3]))<1.e-4
                    dv=changes[0]*y[3]/y[4]
                    row.update(shallow=y[6]*.001,new_owner_weight=y[4],old_proxy_price=(y[5]+y[6])*.001-changes[0]/y[4])
                row.update(net_physical=dv,net_proxy=changes[0]-dv)
                if rec['leading']!=rec['snap'][7]:
                    charges=[x[0]for x in rec['before']]
                    charges[j]+=a[3]-b[3]
                    row.update(erases=int(charges[rec['leading']]>min(charges)+1e-7))
                    charges[j]=b[0]+dv*1000
                    row.update(needs_proxy=int(charges[rec['leading']]>min(charges)+1e-7))
        yield row
def methodrow(t,study,m,v):
    s=v['s'];pre,post=t['pre'],t['post'];a=pre[m]!=pre['same'];b=post[m]!=post['same']
    note=s['ss']or{}
    os=orders(s)
    return dict(study=study,key=t['key'],donor=t['r']['donor'],cell=t['r']['cell'],method=m,pre=pre[m],final=post[m],
        path=pack(t['menu'][post[m]]),same_pre=pre['same'],same_final=post['same'],pre_diff=int(a),final_diff=int(b),
        lost=int(a and not b),created=int(b and not a),duel_anchor=note.get('anchor'),challenger=note.get('rival'),extra=len(note.get('extra',[])),
        candidates=len(s['menu']),columns=len(s['columns']),steps=s['steps'],risk=pack(s['risk']),fuel=s['fuel'],commits=s['commits'],nodes=s['nodes'],
        exact=s['exact'],approx=s['approx'],r12_entries=pack(sorted({idx for q in s['columns']for idx in q[2::2]})),
        pick=t['pick'][m],dU=t['delta'][m],wall_ms=v['wall']*1e-6,solve_ms=v['ns']*1e-6,nn_ms=s['work']['net_ns']*1e-6,
        select_ms=sum(o['select_ns']for o in os)*1.e-6,probes=sum('paid'in o for o in os),orders=pack([o['order']for o in os]))
def profile():
    rows=[]
    for k in get('pilot.json')['keys']:
        a=get(f'profile/{k}.gz')
        c=get(f'calibrate/{k}.gz')
        for m,y in a.items():
            s=y['s'];net=s['work']['net_ns'];elapsed,corr=s['audit_cx']
            rows.append(dict(key=k,method=m,wall=y['wall']/1.e6,engine=y['ns']/1.e6,menu=(elapsed-net)/1.e6,
                network=net/1.e6,other=(y['ns']-elapsed-corr)/1.e6,r12=corr/1.e6,
                direct=c['runs'][0][m]['wall']/1.e6,inverse=c['runs'][1][m]['wall']/1.e6))
    out('PROFILE',rows)
def report():
    rootrows=[];branch=[];prices=[];values=[];cost=[];chance=[];reversal=[];cens=[];stats=[]
    for study in ['medium','trial']:
        dataset=load(study);modes=get(study+'-bound.json')['modes'];tab=[]
        for t in dataset:
            r=t['r'];pre=t['pre'];post=t['post'];key=t['key'];diff=t['delta']
            sig=dict(study=study,key=key,donor=r['donor'],cell=r['cell'])
            trows=get(study+'/'+key+'.gz')['runs']
            base=trows['same']['s']
            rootrows.append(dict(sig,turn=r['turn'],prefix_actions=r['at'],decision=r['idx'],choices=len(t['menu']),
                single_pre=len(t['pre_single']),single_after=len(t['single']),any_outcome=len(set(post.values())),
                same=post['same'],joint4=post['joint4'],rank=post['rank'],mass4=post['mass4'],offline=post['offline'],
                du_vs_rank=diff['joint4']-diff['rank'],du_vs_same=diff['joint4'],du_mass4=diff['mass4'],du_rank=diff['rank'],du_offline=diff['offline'],
                select_optimism=t['pick']['offline'],same_score_choice=diff['optimistic']))
            if t['ids']:
                for j in t['ids']:
                    qa,qb=[x[j]for x in t['totals']]
                    values.append(dict(sig,j=j,plan=pack(t['menu'][j]),commit=t['bindings'][str(j)],
                        selected=mean(qa),measured=mean(qb),select=pack(qa),score=pack(qb)))
            o=orders(trows['restore']['s'])
            if o:
                row=o[0]
                for j,n,sh,term,ids,_ in row['records']:
                    p=row['before'][j];opts=[(v[3][1],v[-1])for v in row['table']if v[1]==j]
                    cens.append(dict(sig,action=j,n=n,shallow=sh,terminal_or_unlinked=term,p=p[1],gap=p[2],
                       known=sum(not b for b,x in opts),blank=sum(bool(b)for b,x in opts),
                       usable=sum(not b and bool(x[4])for b,x in opts),single=sum(not b and len(x[-1]['menu'])==1 for b,x in opts)))
            for m in modes:
                v=trows[m]
                if study=='medium'and m=='fit':
                    v=get(f'pure/{key}.gz')
                    assert t['menu'][post[m]]==t['menu'][v['s']['j']]
                    pre[m]=v['s']['risk'][0][0]if v['s']['risk']else v['s']['j']
                entry=methodrow(t,study,m,v);tab.append(entry)
                prices.extend(probes(dict(sig,method=m),v['s']))
            if study=='trial':
                inv=get(f'inverse/{key}.gz')['runs']
                for m,v in inv.items():
                    a=trows[m]
                    reversal.append(dict(sig,method=m,direct_ms=a['wall']/1.e6,inverse_ms=v['wall']/1.e6,
                        mean_ms=.5e-6*(v['wall']+a['wall']),ns1=a['ns'],ns2=v['ns']))
        branch+=tab
        for m in dataset[0]['post']:
            entries=[r for r in tab if r['method']==m]
            d=[t['delta'][m]for t in dataset]
            vs=[v-t['delta']['rank']for v,t in zip(d,dataset)]
            paired=interval(dataset,d)
            other=interval(dataset,vs)
            rates={x:sum(z[x]for z in entries)for x in ['pre_diff','final_diff','lost','created','extra','probes']}
            times=[r for r in reversal if r['method']==m]
            bill=dict(direct=mean(z['wall_ms']for z in entries)if entries else None,
                reverse=mean(t['inverse_ms']for t in times)if times else None,
                two_way=mean(t['mean_ms']for t in times)if times else None,
                charge=mean(z['select_ms']for z in entries)if entries else None)
            stats.append(dict(study=study,method=m,**rates,**paired,**bill,vs_rank=other['mean'],rank_lo=other['lo'],rank_hi=other['hi']))
        for rivals in [('joint4','rank'),('joint4','mass4'),('joint4','shuffle4'),('joint4','mask4'),('joint4','same'),('rank','same'),('open4','same')]:
            a,b=rivals
            vals=[t['delta'][a]-t['delta'][b]for t in dataset]
            counts=dict(pre=sum(t['pre'][a]!=t['pre'][b]for t in dataset),post=sum(t['post'][a]!=t['post'][b]for t in dataset))
            chance.append(dict(study=study,arm=a,against=b,**counts,**interval(dataset,vals)))
    for name,zz in [('ROOTS',rootrows),('BRANCHES',branch),('QUERIES',prices),('PAYOFF',values),('CLOCKS',reversal),
                     ('COMPARISONS',chance),('CENSUS',cens),('RESULTS',stats)]:
        out(name,zz);info(name,len(zz))
    profile()
if __name__=='__main__':report()
