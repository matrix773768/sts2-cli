"""Locked fixed-root comparisons joined directly to raw, paired, physical labels."""
from study_f10 import measurements,groups,gap,avg
from net_f10 import *
def main():
    verify('PREDICT')
    arms=get(D/'PREDICT.json')['plan']['arms']
    probe=subprocess.check_output([sys.executable,'-B',str(W/'brief/f10_pair_check.py'),str(D),'--arms',','.join(arms),
        '--seeds','0,1,2','--worlds','16','--repeat','10000'])
    result=json.loads(probe);log(D/'READER.json',result)
    choices={(t['root'],t['arm'],int(t['seed'])):int(t['candidate']) for t in rows(D/'picks.csv')}
    observed=measurements('fixed');roots=get(W/'fixed.gz')
    values=get(W/'choices.gz')
    arr=[];resolved=[];period=[]
    for r in roots:
        k=r['root'];v=observed[k];ranked=values[k]
        for a,b in itertools.combinations(sorted(v),2):
            z=v[a]-v[b];both=(v[a]>0)&(v[b]>0)
            resolved.append(dict(root=k,a=a,b=b,diff=avg(z),se=round(np.std(z,ddof=1)/4,5),sameWin=int(both.sum()),
                survivor=avg(z[both])if both.any()else '',saves=int(((v[a]>0)&(v[b]==0)).sum()),drops=int(((v[b]>0)&(v[a]==0)).sum())))
        for arm in arms:
            for s in range(3):
                i=choices[k,arm,s]
                if arm+str(s)in ranked:
                    score=ranked[arm+str(s)];assert choose(r['words'],score)==i
                    second=sorted(range(len(score)),key=lambda a:(-round(score[a],5),r['words'][a]))[1]
                    period.append(dict(root=k,arm=arm,seed=s,first=i,second=second,estimate=round(score[i]-score[second],5),
                        measured=gap(v,i,second)if second in v else '',se=round(np.std(v[i]-v[second],ddof=1)/4,5)if second in v else ''))
                else:assert r['methods'][arm]==i
    table('PAIRS',resolved);table('MARGIN',period)
    summary=[];detail=[];bounds=[];breakdown=[];lefts=[]
    for (l,b),out in zip(itertools.combinations(arms,2),result['contrasts'],strict=True):
        assert out['contrast']==l+' minus '+b
        by=defaultdict(list);sub=defaultdict(list);data=[]
        for r in roots:
            k=r['root'];v=observed[k];raw=[];same=0;ps=[]
            for s in range(3):
                i,j=[choices[k,u,s]for u in (l,b)];same+=i==j
                x=v[i];y=v[j];diff=x-y;raw.append(diff)
                ps.append([gap(v,i,j),np.sum((x!=0)&(y==0)),np.sum((x==0)&(y!=0))])
            delta,save,drop=[float(z)for z in np.mean(ps,0)]
            se=np.std(np.mean(raw,0),ddof=1)/4
            score=[delta,(3-same)/3,save/16,drop/16];data.append(score)
            by[r['donor']].append(delta)
            for part in groups(r):sub[part].append(score)
            if l=='N2' or (l,b)==('N0','Half'):
                detail.append(dict(left=l,right=b,root=k,delta=round(delta,6),se=round(se,6),same=same,
                    seed0=ps[0][0],seed1=ps[1][0],seed2=ps[2][0],saves=int(round(save*3)),drops=int(round(drop*3))))
        a,c,p,q=np.mean(data,0);z=[sum(x)for x in by.values()]
        assert abs(out['mean_hp']-a)<1e-8 and abs(out['rescue_rate']-p)<1e-8 and abs(out['reverse_loss_rate']-q)<1e-8
        assert abs(288*c-out['changed_root_seed'])<1e-6
        lo=[]
        for key,g in by.items():
            val=(sum(z)-sum(g))/(len(data)-len(g));lo.append(val)
            if l=='N2':lefts.append(dict(left=l,right=b,drop=key,n=len(g),omitted=round(val,6),local=avg(g)))
        assert abs(min(lo)-out['min_leave_one_donor_out_hp'])<1e-7
        for part,d in sub.items():
            aa,cc,pp,qq=np.mean(d,0)
            if l=='N2'or b=='Half':breakdown.append(dict(left=l,right=b,part=part,roots=len(d),mean=round(aa,6),
                changes=round(len(d)*3*cc),rescue=round(pp,7),drop=round(qq,7)))
        summary.append(dict(left=l,right=b,mean=round(a,6),low=round(out['ci95'][0],6),high=round(out['ci95'][1],6),
            changed=int(round(c*288)),conditional=round(a/c,6)if c else '',saves=int(round(4608*p)),drops=int(round(4608*q)),
            worst=round(min(t[0]for t in data),6),equalDonor=avg(st.fmean(v)for v in by.values()),
            omitMin=round(min(lo),6),omitMax=round(max(lo),6),concentration=round(max(map(abs,z))/(sum(map(abs,z))or 1),5)))
    table('EFFECTS',summary);table('PERROOT',detail);table('OMIT',lefts);table('FIXED-BY',breakdown)
    alt=measurements('plan');sense=[]
    for k,x in alt.items():
        i,j=[choices[k,u,0]for u in ['N2','Plan']]
        assert i!=j
        d,g=gap(x,i,j),gap(observed[k],i,j)
        sense.append(dict(root=k,neural=i,plan=j,tree=g,alternate=d,reversal=int(d*g<0)))
    table('SENSITIVITY',sense)
    print('Root primary',summary[0],flush=True)
if __name__=='__main__':main()
