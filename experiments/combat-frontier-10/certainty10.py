"""Exploratory independent batch covering every N2 top two, preserving the locked primary."""
from lab10 import *
import numpy as np
def prepare():
    from menus_f10 import jobs,request
    verify('PREDICT');assert not (W/'labels/diagnose').exists()
    margin=rows(D/'MARGIN.csv');candidates=defaultdict(set)
    for t in margin:
        if t['arm']=='N2':candidates[t['root']].update([int(t['first']),int(t['second'])])
        elif t['arm']=='N1':candidates[t['root']].add(int(t['first']))
    pack=[request(r,sorted(candidates[r['root']]),16)for r in get(W/'fixed.gz')]
    assert len(pack)==96
    pin('EXTRA',dict(cause='All 6 N2 large margins >=5 on two roots lack a measured runner-up. Preserve the original table; separate all-root top-two diagnostic.',
        rule='N2 first and second and N1 first, all seeds, every fixed root. Separate 16 TREE-10 worlds. No pooled estimation or model changes.',
        source=sig(pack)),[D/'MARGIN.csv',D/'PREDICT.json',D/'READER.json',E/'certainty10.py'])
    jobs('diagnose',pack)
def check():
    from study_f10 import measurements
    lock=verify('EXTRA');verify('DIAGNOSEJOB');pack=get(W/'jobs/diagnose.gz')
    assert lock['source']==sig(pack)
    donors={r['root']:r['donor']for r in get(W/'fixed.gz')}
    first={(r['root'],r['arm'],r['seed']):int(r['candidate'])for r in rows(D/'picks.csv')}
    vals=measurements('diagnose');main=measurements('fixed')
    records=[];samples=[];time0=0
    for i,r in enumerate(pack):
        k=r['root'];file=get(W/'labels/diagnose'/(k+'.gz'));time0+=file['times']
        assert file['index']==i and len(file['records'])==16*len(r['indices'])
        for t in file['records']:
            w=r['words'][t['a']]
            assert t['key']==857*10**12+i*800003+t['u']*7877 and t['tape'][:len(w)]==w
            assert t['won']==int(t['hp']>0) and t['board']==r['base'] and t['paid']>=0
            samples.append((k,t['a'],t['u'],t['hp'],t['paid']))
    assert len(set((r,a,u)for r,a,u,_,_ in samples))==len(samples)
    for r in rows(D/'MARGIN.csv'):
        if r['arm']!='N2':continue
        k=r['root'];x=vals[k];a=int(r['first']);b=int(r['second']);j=first[k,'N1',r['seed']]
        assert a==first[k,'N2',r['seed']]
        d=x[a]-x[b];old=main[k][a]-main[k][j];new=x[a]-x[j];margin=float(r['estimate'])
        records.append(dict(root=k,donor=donors[k],seed=r['seed'],first=a,runner=b,scalar=j,confidence=margin,
            hp=np.mean(d),se=round(np.std(d,ddof=1)/4,6),wrong=int(d.mean()<=-5),high=int(margin>=5),
            original=np.mean(old),fresh=np.mean(new),positive=int(new.mean()>0),negative=int(new.mean()<0),
            lost=int(((x[a]==0)&(x[b]>0)).sum()),saved=int(((x[a]>0)&(x[b]==0)).sum())))
    table('TOP-TWO',records)
    donors=sorted(set(donors.values()))
    xs=[r for r in records if r['first']!=r['scalar']]
    def interval(field):
        num=np.array([[sum(r[field] for r in records if r['donor']==d),sum(r['donor']==d for r in records)]for d in donors])
        w=np.random.default_rng(66107).multinomial(len(donors),[1/len(donors)]*len(donors),10000)
        stat=w@num
        return [np.mean([r[field]for r in records]),*np.quantile(stat[:,0]/stat[:,1],[.025,.975])]
    assert len(xs)==18
    z=dict(tickets=len(samples),costWorker=time0,primaryRepeat=interval('fresh'),marginRepeat=interval('hp'),opposite=sum(r['fresh']*r['original']<0 for r in xs),
        sameDirection=sum(r['fresh']*r['original']>0 for r in xs),severe=sum(t['wrong']for t in records),highSevere=sum(t['wrong']*t['high']for t in records),
        highMean=st.fmean(t['hp']for t in records if t['high']),highN=sum(t['high']for t in records))
    log(D/'CONFIDENCE.json',z);print(z)
    log(W/'extra_outcomes.gz',samples)
if __name__=='__main__':prepare()if sys.argv[1]=='prepare'else check()
