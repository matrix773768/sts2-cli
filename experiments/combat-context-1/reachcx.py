"""Post-lock mechanisms. Do not use these bins or thresholds for election."""
from tablecx import *
def main():
    a=result('locked');book=get('orders/h.gz')
    sample={k for r in get('sample.json')['check']for k in r['keys']}
    donors={q['key']:q['donor']for q in rows('h','rows')}
    world={q['key']:q['k']for q in rows('h','rows')}
    labels={};sparse=[]
    for x in a['sparse']:
        if x[2]!=3:continue
        if x[3]not in ('oracle','V4','V0','fit'):continue
        labels[x[0],x[1],x[3],x[4]]=x
    for key,mask,m,dest in labels:
        if (m,dest)!=('V0','p') or key not in sample:continue
        out=dict(key=key,donor=donors[key],mask=mask)
        for y in ('V0','fit','V4','oracle'):
            for d in ['p','g','all']:
                z=labels[key,mask,y,d]
                out[y+'_'+d]=z[9]
                out['pick_'+y+'_'+d]=int(z[9]>1.e-8)
        sparse.append(out)
    assert len(sparse)==252
    report('FRONTIER',sparse)
    # Separate world composition from agreement due to overlapping integration points.
    ref={}
    for k in sample:
        if not (OUT/f'grid/ref/{k}.gz').is_file():continue
        arms=get(f'grid/ref/{k}.gz')['s']['arms']
        ab=[sum(w*(y['deep']+y['via'])for _,_,w,_,y in side['rows'])for side in arms]
        ref[k]=ab[0]-ab[1]
    shifts=[]
    for m in ['V0','fit','V4','oracle']:
        for label in ['p','all']:
            subset=[v for v in a['sparse']if v[2:5]==[3,m,label]and v[0]in ref]
            assert len(subset)==252
            for scope in ['same48','new96']:
                def loss(y,pred):
                    if abs(y)<1.e-8:return 0.
                    return max(0.,-y if pred>1.e-8 else y)
                dist=[loss(z[5]if scope=='same48'else ref[z[0]],z[9])for z in subset]
                shifts.append(dict(m=m,dest=label,scope=scope,regret=mean(dist),miss=sum(q>1.e-8 for q in dist)/len(dist),
                  abs=mean(abs((z[5]if scope=='same48'else ref[z[0]])-z[9])for z in subset)))
    report('REFERENCE',shifts)
    info('reference disagreement',sum((labels[k,0,'V0','p'][5]>1e-8)!=(v>1e-8)for k,v in ref.items()))
    statuses=[]
    for dest in ['p','g','all']:
        for m in ('fit','V4','oracle'):
            pick='pick_'+m+'_'+dest;other='pick_oracle_'+dest
            statuses.append(dict(scope=dest,m=m,n=len(sparse),changed=sum(q[pick]!=q['pick_V0_p']for q in sparse),
              disagree=sum(q[pick]!=q[other]for q in sparse),mean_shift=mean(abs(q[m+'_'+dest]-q['V0_p'])for q in sparse)))
    report('PRESSURE',statuses)
    signals=[]
    for key,n in world.items():
        if n<3:continue
        pair=source('h',key)['data']['arms']
        for side,rot,mode,k,s,t in book[key]:
            if (rot,mode,k)!=(0,0,3):continue
            a1=pair[side]
            for i in s:
                b=a1['rows'][i][-1]
                scal={name:b[name]for name in ['pub','base','via','deep']}
                basic=dict(scal,menu=b['menu'],first=b['first'])
                extended=dict(basic,chosen=b['chosen'],bills=b['bills'])
                signals.append([len(orjson.dumps(x))for x in (scal,basic,extended)])
    info('bytes',len(signals),[mean(q)for q in zip(*signals)])
    report('PAYLOAD',[dict(encoding='minified UTF-8 JSON',records=len(signals),**dict(zip(['scalar','with_menu','with_action'],map(mean,zip(*signals)))) )])
    probe=[]
    for k,limit in [(1,2),(2,4),(3,4),(4,8),(8,16),(16,32)]:
        data=defaultdict(dict)
        for q in a['dense']:
            if world[q['key']]<limit or (q['m'],q['k'])not in [('V4',k),('fit',limit)]:continue
            data[q['key']].setdefault(q['m'],[]).append(q['mae'])
        assert all(len(q['fit'])==len(q['V4'])==2 for q in data.values())
        probe.append(dict(k=k,ref=limit,model=mean(mean(q['V4'])for q in data.values()),simple=mean(mean(q['fit'])for q in data.values()),
            **paired([dict(donor=donors[key],diff=mean(q['V4'])-mean(q['fit']))for key,q in data.items()],'diff')))
    report('BUDGET',probe)
    risk=[]
    for method in ['V3','V4','V4D','fit']:
        X=[q for q in a['witness']if q[3]==method]
        for cap in [0,1,3,8,16,1000000]:
            rows1=[];coverage=[]
            for (key,j),sr in groupby(X,lambda q:(q[0],q[1])).items():
                den=sum(x[-1]for x in sr)
                rows1.append(sum(x[-1]*abs(x[5]+(x[4]if abs(x[4])<=cap else 0)-x[6])for x in sr)/den)
                coverage.append(sum(x[-1]for x in sr if abs(x[4])<=cap)/den)
            risk.append(dict(m=method,threshold=cap,retain=mean(coverage),mae=mean(rows1)))
    report('ABSTAIN',risk)
if __name__=='__main__':main()
