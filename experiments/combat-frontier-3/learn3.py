"""Development evidence only. Includes all fixed-action counterfactuals."""
from score3 import *
from receipt3 import audit_path
from collections import Counter
def dev():
    population=roster('dev');paired=[];summary=[];results=[];allruns=[];extra=[]
    codes=['first','common1','depth1','many1','risk1','align1','common2','strong2','l','f','c','v','u','r','b','k','g','a']
    for j,r in enumerate(population):
        x={m:fac.old('anchor/'+m,r)for m in ('P','T')}
        for a in codes:
            if j>=12 and (len(a)>1 or a=='l'):continue
            folder=(f'{a}/{j}.gz'if len(a)>1 else f'screen/{a}-{j}.gz')
            p=W/folder;v=get(p);assert v['r']==r
            y=v['result'];checkdoc=get(HOST/'proof'/folder)
            assert checkdoc['input']==digest(p)
            z=checkdoc['result'];x[a]=z
            assert all(y[t]==z[t]for t in ['tape','settled','won'])
            allruns.append(dict(m=a,j=j,cell=r['cell'],id=r['id'],donor=r['donor'],hp=z['settled'],win=int(z['won']),paid=z['paid'],potion=z['drink'],n=len(z['tape']),
              online=y['online']/1e9,worker=y['worker']/1e9,whole=y['request']/1e9,peak=y['peak'],check=y['checks']))
            if a=='k':
                attest=audit_path(y,z)
                extra.append(dict(j=j,**attest['stats']))
        xs=dict(P=x['P'],T=x['T'],F=x['k'],U=x['g'],A=x['a'])
        results.append(dict(j=j,id=r['id'],cell=r['cell'],donor=r['donor'],**{m:z['settled']for m,z in xs.items()}))
        paired.append(xs)
    for m in codes:
        z=[t for t in allruns if t['m']==m]
        summary.append(dict(m=m,n=len(z),hp=sum(t['hp']for t in z),wins=sum(t['win']for t in z),paid=sum(t['paid']for t in z),potion=sum(t['potion']for t in z),
            moves=sum(t['n']for t in z),online=sum(t['online']for t in z),maximum=max(t['online']for t in z),query=sum(t['whole']for t in z),peak=max(t['peak']for t in z)))
    # Five normal entries are diagnostic only. No influence on four-category estimates.
    pairs,weighted=contrast(population,paired,'dev')
    for label,data in [('RUNS',allruns),('SCREEN',summary),('DEV',results),('DEV-STATS',extra),('DEV-GROUP',pairs),('DEV-WEIGHTED',weighted)]:
        table(label,data)
def interval(vals,seed):
    a=np.array(vals,dtype=float);rng=np.random.default_rng(seed)
    return list(map(float,np.percentile(a[rng.integers(len(a),size=(9999,len(a)))].mean(1),[2.5,97.5])))
def counterfact():
    plan=get(D/'OFFLINE-LOCK.json')['plan'];data=[];agg=[];pairs=[];long=[]
    for group in plan['groups']:
        j=group['j'];t=group['t'];f=group['f'];i=group['keys'].index(f)
        assert group['keys'][0]==t
        tickets=set()
        for k in range(16):
            for u,word in enumerate(group['paths']):
                rec={m:get(W/f'recheck/{j}-{k}-{u}-{m}.gz')for m in 'TF'}
                assert rec['T']['verified']==rec['F']['verified']and rec['T']['world']==rec['F']['world']
                tickets.add(rec['T']['world'])
                a,b=[rec[m]['result']for m in 'TF']
                assert a['fees'][:len(word)]==b['fees'][:len(word)]
                data.append(dict(j=j,k=k,u=u,option=group['keys'][u],t=t,f=f,ticket=rec['T']['world'],prefix=' '.join(map(str,word)),
                   fee=sum(a['fees'][:len(word)]),T=a['settled'],F=b['settled'],Ts=a['whole']/1e9,Fs=b['request']/1e9,turns=b['log'][-1]['turn']))
        assert len(tickets)==16
        a=np.array([[[q[m]for q in data if (q['j'],q['u'])==(j,u)]for u in range(3)]for m in 'TF'],dtype=float)
        for h,m in enumerate('TF'):
            candidates=a[h];select=int(np.argmax(candidates[:,:8].mean(1)))
            margin=candidates[i]-candidates[0];v=candidates[select,8:]-candidates[i,8:]
            lo,hi=interval(margin,903+j);bot,top=interval(v,307+j)
            agg.append(dict(j=j,m=m,f=i,same=int(i==0),base=st.mean(candidates[0]),choice=st.mean(candidates[i]),third=st.mean(candidates[2]),diff=st.mean(margin),lo=lo,hi=hi,
                first8best=select,last8gain=st.mean(v),low=bot,high=top))
        for u in [1,2]:
            x,y=a[:,u]-a[:,0]
            corr=np.corrcoef(x,y)[0,1]if np.std(x)*np.std(y)>0 else ''
            pairs.append(dict(j=j,u=u,meanT=x.mean(),meanF=y.mean(),corr=corr,varT=x.var(ddof=1),varF=y.var(ddof=1),varGap=(x-y).var(ddof=1)))
        for k in range(16):
            for u in [1,2]:
                x,y=a[:,u,k]-a[:,0,k]
                long.append(dict(j=j,k=k,u=u,deltaT=x,deltaF=y,gap=y-x))
    table('CONDITIONS',data);table('SWITCH',agg);table('PAIR-GAP',pairs);table('PAIRED',long)
if __name__=='__main__':
    if sys.argv[1]=='dev':dev()
    else:counterfact()
