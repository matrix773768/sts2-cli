"""Publish human-sized tables after the single locked analysis. All raw receipts stay external."""
from reader2 import *
docs=HERE.parents[1]/'docs/combat-kernel-2'
def tableout(name,rows):
    data=flat([{k:(round(float(v),7)if isinstance(v,(float,np.floating))else v)for k,v in r.items()}for r in rows])
    with (docs/name).open('xb')as f:f.write(data)
def time_tables():
    allrows=[];per=[];pair=[];order=[];counter=[];trials=[];extra=[]
    for tag in ('roots','archived','instrumentation','bare16','meter16','pilot','held'):
        p=K/tag;v=load(p/'review.json');s=load(p/'start.json')
        r=s['rounds']*(2 if s['mode']=='cut'else 1)
        for g,row in v['stats'].items():
            if s['mode']=='cut' and ' 'in g:continue
            for a in s['arms']:
                n=row['n'];d=row[a];base=dict(stage=tag,stratum=g,arm=a,entries=n,repeats=r)
                def avg(k):return d[k][0]/n
                cpu=('cpu','proposal','total','overhead')
                wall=('generation','prefix','init','advance','restore_node','queue','ordering','lookup','cwall','forward','contest')
                mean=base|{k:avg(k)for k in ('roots','moves','native','paths','candidates','bounds','traces','dup','end','reject','budget','crows','cbatches','conditional','cycles')}
                mean.update({k+'_ms':avg(k)/1e6 for k in cpu+wall})
                mean.update({k+'_ms':avg(k)*1000 for k in ('wall','service','tail_wall')})
                mean.update(proposal_per_decision_ms=avg('proposal')/avg('roots')/1e6,strategy_per_decision_ms=avg('cpu')/avg('roots')/1e6,native_per_decision=avg('native')/avg('roots'))
                for z in ('cpu','proposal','generation','total','wall','service','tail_wall'):
                    scale=1e3 if z in ('wall','service','tail_wall')else 1e-6
                    mean[z+'_p50_ms']=d[z][1]*scale;mean[z+'_p95_ms']=d[z][2]*scale
                mean.update(host_peak_B=int(d['host_peak'][3]),native_peak_B=int(d['native_peak'][3]))
                allrows.append(mean)
                if g=='all':per.append(mean)
                if a!='RC':
                    extra.append(dict(**base,cpu_ratio_to_RC=d['cpu'][0]/row['RC']['cpu'][0],proposal_fraction=d['proposal'][0]/row['RC']['proposal'][0]if row['RC']['proposal'][0]else ''))
        for comparison,bounds in v['intervals'].items():
            x,y=comparison.split('/')
            for j,name in enumerate(('cpu','proposal','cycles','generation')):
                pt,lo,hi,eq=[b[j]for b in bounds]
                pair.append(dict(stage=tag,arms=comparison,metric=name,first_sum=v['stats']['all'][x][name][0],second_sum=v['stats']['all'][y][name][0],ratio=pt,lower=lo,upper=hi,equal_cluster=eq,speed=1/pt))
        details=list(csv.DictReader(gzip.decompress((p/'details.csv.gz').read_bytes()).decode().splitlines()))
        for a in s['arms']:
            for col in ('rep','order'):
                for val in sorted({x[col]for x in details}):
                    rows=[x for x in details if x[col]==val and x['arm']==a]
                    if rows:order.append(dict(stage=tag,arm=a,group=col,value=val,n=len(rows),**{z+'_ms':statistics.fmean(int(x[z])for x in rows)/1e6 for z in ('cpu','proposal','generation')}))
        if 'H'in s['arms']:
            u=np.array(v['counts'])/r;seg=np.array(v['segments'])/r
            for a in ['RC','V','H']:
                steps=u[8]+u[9];h=a=='H'
                counter.append(dict(stage=tag,arm=a,roots=u[0],logical=steps,rule_calls=steps+(u[7]if h else 0),imports=u[0],
                    Driver_clones=(u[0]+u[3]+u[6])if h else (u[1]-u[0]+u[5]),active_copies=u[1]+u[5]if h else 0,active_moves=u[4]if h else 0,
                    FIFO_pops=u[2],sibling_pushes=u[15],dirty_reimport=u[3]if h else 0,fallback=u[6]if h else 0,prefix_steps=u[7]if h else 0,hot=u[8]if h else 0,native_after_fallback=u[9]if h else 0,
                    depth_injection=u[10],choice_injection=u[11],oversize=u[12],other=u[13],fallback_wall_ms=u[14]/1e6,
                    **{'segment_'+str(i):(z if h else '')for i,z in enumerate(seg)}))
        trials.append(dict(stage=tag,n=v['n'],clusters=v['groups'],samples=v['count'],comparisons=v['matches'],incomplete=len(v['unresolved']),workers=s['workers'],elapsed_s=v['seconds'],read_s=v['audit_seconds'],warm_min_s=min(v['warm']),warm_max_s=max(v['warm']),items_per_s=v['count']/v['seconds'],data_B=v['data_bytes'],heavy_at=v['heavy']))
    for name,rows in [('TIMING',per),('STRATA',allrows),('SENSITIVITY',extra),('RATIOS',pair),('ORDER',order),('WORK',counter),('BATCH',trials)]:tableout(name+'.csv',rows)
def backtable():
    cert=load(K/'certificates.json')['result'];records=[]
    for b,h,j,l in zip(*[load(K/t/'review.json')for t in ('bc','bh','bc2','bh2')],strict=True):
        name=b['case'];assert name==h['case']
        z=cert.get(name,{})
        rev=load(K/'reverse'/f'{name}.gz')['world']['search_log'][0]['enumeration']['order_checks']
        keys=('cold','live','cold2','live2')
        u=dict(origin=b['origin'],case=name,worlds=b['cases'],steps=b['edges'],codes=' '.join(map(str,b['fail'])),hit=z.get('hit',''),end_hp=z.get('hp',''),ratio=h['detail'][11]/b['detail'][11],order_tests=rev[1]+rev[2],reverse_tests=rev[5],same_public=rev[6])
        u.update(reverse_ratio=l['detail'][11]/j['detail'][11],both_ratio=(l['detail'][11]+h['detail'][11])/(j['detail'][11]+b['detail'][11]))
        for k,y in zip(keys,(b,h,j,l)):
            t=y['detail']
            u.update({k+'_'+a:v for a,v in zip(('reuse','reimport','guard_setup_ns','guard_rule_ns','physical_clone_ns','physical_rule_ns','physical_n','group_ns','group_n','depth_sum','max_depth','expansion_ns','cpu_ns','cycles'),t)})
            u[k+'_ticket_ms']=y['wall']*1e3
        records.append(u)
    tableout('BACK.csv',records)
def boundary():
    sums=np.zeros((3,10,6,18),dtype=np.int64)
    for row in load(K/'endings/pass.json'):
        u=load(K/'endings/proof'/f"{row['i']}-RC-0.gz")['world']['search_log'][0]['nplan']['micro']
        for repeat,k,values in u['matrix']:sums[k]+=values
    out=[]
    from edgeaudit2 import labels,returns
    for k,a in enumerate(['RC','V','H']):
        for i,t in enumerate(labels+['all']):
            for j,g in enumerate(returns+['all']):
                u=sums[k]
                if i!=10:u=u[i:i+1]
                if j!=6:u=u[:,j:j+1]
                x=u.sum((0,1))
                if not x[0]:continue
                z=dict(arm=a,action=t,result=g,n=int(x[0]//3))
                for y,ns in zip(('rule','advance','setup','fork_drop','queue'),x[1:6]):
                    z[y+'_us']=ns/x[0]/1000;z[y+'_per_s']=1e9*x[0]/ns if ns else ''
                z.update(allocations=x[6]/x[0],requested_B=x[7]/x[0])
                out.append(z)
    tableout('SETTLEMENT.csv',out)
    data=K/'edges/matrix.csv';assert digest(data)==load(K/'edges/audit.json')['csv']
    with (docs/'EDGE.csv').open('xb')as f:f.write(data.read_bytes())
if __name__=='__main__':
    time_tables();backtable();boundary()
    for k,src in [('LOCK.json','lock.json'),('LOCK.sha256','lock.sha'),('CONFIRM.json','confirmed.json')]:
        with (docs/k).open('xb')as f:f.write((K/src).read_bytes())
