"""Independent fixed-menu settlement reader. No value functions or policy imports."""
from lab8 import *
import numpy as np
def ci(d,val):
    donors=sorted({x['donor']for x in d});b=np.array([[sum(val(x)for x in d if x['donor']==t),sum(1 for x in d if x['donor']==t)]for t in donors])
    res=b[np.random.default_rng(835122).integers(len(donors),size=(10000,len(donors)))].sum(axis=1)
    return np.quantile(res[:,0]/res[:,1],[.025,.975])
def local():
    verify('PAIRS');summary=[];obs=[];tags=Counter();invoices=[];picks=[]
    for family in ('T','T48','F'):
        pooled=Counter();dur=[];n=0
        for path in sorted((W/'paired'/family).glob('*.gz'),key=lambda p:int(p.stem)):
            pay=get(path);m=pay['plan'];o=m['o'];data=pay['trials'];n+=1
            proof=get(W/'observed'/family/path.name)
            assert proof['source']==digest(path)
            assert len(data)==len(proof['sample'])
            dur.extend(t['s']for t in data)
            record=get(W/'fixed'/path.name);best=m['best']
            if family=='T':
                raw=get(W/'measure/Plan'/(o['id']+'.gz'))
                a=next(z['f6']['result7']for z in raw['doc']['result']['world']['search_log']if z['step']==o['step'])
                for idx in o['ix']:
                    v={k:u[idx]for k,u in (record['price']|record['prices']).items()}
                    sim=a['steps'][1]
                    v['sim']=sim['values'][sim['job']['indices'].index(idx)]
                    picks.append(dict(n=o['n'],id=o['id'],j=o['step'],idx=idx,path=' '.join(map(str,o['words'][idx])),**v,
                               comparable=int(m['ok']),nominated=int(idx in m['test'])))
                tags['offers']+=len(o['ix']);tags['witnessed']+=len(m['test'])
                tags['different']+=int(len(m['test'])>1)
                tags['ok']+=m['ok']
                tags['rawleader']+=int(m['ok']and m['best']['fast']!=m['best']['full'])
                for k in ('old','full','shared','blur'):
                    tags['complete_'+k]+=record['use'][k]
                    for row in record['results'][k]:
                        for u in row:
                            if u['score']is None:tags[k+'_'+u['reason']]+=1
                tags['sameafterblur']+=int(record['price']['blur']==record['price']['full'])
            grouped=defaultdict(dict)
            for t,u in zip(data,proof['sample']):
                assert t['a']==u['idx']and t['u']==u['u']
                grouped[t['a']][t['u']]=t['hp']
            for k,i in best.items():
                hps=grouped[i];win=sum(y>0 for y in hps.values())
                for base in ['fast']+(['old','shared','blur','plan']if k=='full'else []):
                    if k==base:continue
                    j=best[base];ref=grouped[j]
                    diff=[hps[t]-ref[t]for t in hps]
                    d=dict(family=family,n=o['n'],donor=o['donor'],id=o['id'],cell=o['cell'],j=o['step'],turn=o['turn'],ok=int(m['ok']),
                        arm=k,base=base,idx=i,ref=j,switched=int(i!=j),avg=st.mean(diff),se=st.stdev(diff)/math.sqrt(len(diff)),
                        fps=st.mean(hps.values()),bps=st.mean(ref.values()),rescue=sum(hps[t]>0==ref[t]for t in hps),
                        lost=sum(ref[t]>0==hps[t]for t in hps),severe=int(st.mean(diff)<=-5))
                    invoices.append(d)
        for k,b in sorted({(x['arm'],x['base'])for x in invoices if x['family']==family}):
            x=[r for r in invoices if (r['family'],r['arm'],r['base'])==(family,k,b)]
            lo,hi=ci(x,lambda r:r['avg'])
            summary.append(dict(family=family,arm=k,base=b,n=len(x),switch=sum(t['switched']for t in x),delta=st.fmean(t['avg']for t in x),
                low=lo,high=hi,rescue=sum(t['rescue']for t in x),lost=sum(t['lost']for t in x),severe=sum(t['severe']for t in x),
                worst=min(t['avg']for t in x),best=max(t['avg']for t in x)))
        obs.append(dict(family=family,n=n,records=len(dur),seconds=sum(dur),mean=st.fmean(dur)))
    table('PROPOSALS',picks);table('LOCAL',summary);table('DELTA',invoices);table('CONTINUATIONS',obs)
    log(D/'SUPPORT.json',tags)
    print(tags,obs)
    for d in summary:
        if d['arm']=='full':print(d['family'],d['base'],[round(d[k],3)for k in ('delta','low','high','rescue','lost','severe')])
if __name__=='__main__':local()
