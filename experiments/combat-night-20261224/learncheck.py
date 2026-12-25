"""Cold independent reader for the queue model. Raw teacher paths, not packed arrays.
Validate selected epoch, donors, isolation, observed choices and top fifth capture.
"""
from nbase import *
import math,numpy as np,itertools
def original(groups,s,w,spec):
    # Replay recorded CPU fp32, including the exact batching. Teacher paths are
    # loaded from raw receipts with a separate reader. No training code or labels.
    import torch
    assert spec['device']=='cpu'
    torch.set_num_threads(2)
    frames=[];ids={};start=0
    for i in range(0,len(groups),7):
        t='t0'if i<224 else 't1'
        p=s/t/'labels'/str(i//128)/f'{i}.gz'
        for q in read(p):
            if q['step']is None or not q['teacher']:continue
            x=np.clip(np.asarray([v[2]for v in q['teacher']],dtype='f4'),-2000,2000)
            ids[q['ref']]=slice(start,start+len(x));start+=len(x)
            frames.append(x)
    x=torch.from_numpy(np.concatenate(frames));del frames
    tens={k:torch.from_numpy(v)for k,v in w.items()}
    affine=torch.nn.functional.linear
    out=[]
    for a in x.split(65536):
        v=((a-tens['mu'])*tens['scale']).clamp_(-6,6)
        out.append(affine(torch.relu(affine(v,tens['w1'],tens['b1'])),tens['w2'],tens['b2']).numpy())
    margin=np.concatenate(out)@np.array([.57,.30,.09,.04],dtype='f4')
    return {k:margin[v]for k,v in ids.items()}
def verify():
    s=T/'student';m=s/'models/M0';spec=read(m/'args.json');curve=read(m/'curve.json')
    assert curve['args']==fh(m/'args.json') and spec['source']==fh(H/'sibling.rs')
    h=curve['history']
    best=max(h,key=lambda x:x['metrics']['pick_metric'])
    assert best['epoch']==curve['chosen']
    f=m/f"e{best['epoch']:02d}.gz"
    assert fh(f)==best['weights'] and fh(m/'student.rs')==curve['head']
    w={k:np.asarray(v,dtype='f4')for k,v in read(f).items()}
    assert all(np.isfinite(v).all()for v in w.values())
    lock=read(s/'fit-lock.json');assert lock['chosen']==fh(s/'fit.gz')
    roster=read(s/'fit.gz');groups=[list(v)for k,v in itertools.groupby(roster,key=lambda r:r['master'])]
    assert len(set(z[0]['master']for z in groups))==len(groups)==7168
    assert all(len(z)==2 and z[0]['binding']!=z[1]['binding'] and all(r['rank']==j and r['fold']==('monitor'if not j%7 else'fit')for r in z)for j,z in enumerate(groups))
    unseen={v[3]for v in read(T/'roles.gz')['late_roots_only']}
    import csv
    panel=set()
    with (T/'pool/b2/bound-v12/bound-32768.csv').open(encoding='utf-8-sig')as rd:
        for r in csv.DictReader(rd):panel.add(r['world_key'])
    assert not panel&unseen and not (unseen|panel)&{z[0]['master']for z in groups}
    raw_conf=original(groups,s,w,spec)
    crossed=[];worst=0.;alt=defaultdict(float)
    sums=defaultdict(Counter);nums=Counter();cnt=Counter();samples=set();exa=Counter()
    for tag,sh in spec['inputs'].items():
        d=s/tag;manifest=read(d/'complete.gz')
        assert fh(d/'packed.json')==sh and fh(d/'complete.gz')==read(d/'packed.json')['source']
        for i,sha0,legs,count,matched in manifest['ledger']:
            assert i not in samples;samples.add(i)
            fold='fit' if i%7 else 'monitor'
            exa[fold]+=count
            p=d/'labels'/str(i//128)/f'{i}.gz'
            if i%7 and not matched:continue
            assert fh(p)==sha0
            roots=read(p);assert len(roots)==legs==2
            if i%7:continue
            cnt['monitor_donors']+=1
            for ref,q in zip(groups[i],roots,strict=True):
                assert q['ref']==sig(ref)
                if q['step']is None:cnt['missing']+=1;continue
                assert ref['enc']==q['enc']and ref['master']==q['world']and ref['j']==q['i']
                l=q['teacher'];cnt['roots']+=1;cnt['steps']+=len(l)
                if not l or q['stats']['steps']<=192:continue
                cnt['monitored']+=1
                a,p,x=zip(*l);x=np.clip(np.asarray(x,'f4'),-2000,2000)
                x=np.clip((x-w['mu'])*w['scale'],-6,6)
                y=(np.maximum(x@w['w1'].T+w['b1'],0)@w['w2'].T)+w['b2']
                conf=y@np.asarray([.57,.30,.09,.04],'f4')
                n=min(len(l),max(4,len(l)//5));cpu=set(np.lexsort((np.arange(len(l)),-conf))[:n].tolist())
                old=raw_conf[q['ref']]
                worst=max(worst,float(np.max(abs(old-conf))))
                sel=set(np.lexsort((np.arange(len(l)),-old))[:n].tolist())
                if cpu!=sel:
                    a0=np.asarray(sorted(cpu^sel))
                    margin=float(np.max(old[a0])-np.min(old[a0]))
                    assert margin<1e-4
                    crossed.append([i,q['i'],len(cpu^sel),margin])
                keys={tuple(u):j for j,u in enumerate(p)}
                assert len(keys)==len(l)
                gt=defaultdict(set)
                t=q['targets'];high=max((v for _,b,v,hp in t if b=='C'and v is not None),default=math.inf)
                most=max((hp for _,b,v,hp in t if b=='win'),default=math.inf)
                for ix,(path,kind,v,hp)in enumerate(t):
                    visit={keys[tuple(path[:k])]for k in range(2,len(path)+1)if tuple(path[:k]) in keys}
                    if ix==q['choice']:
                        gt['chosen']|=visit;gt['late']|={j for j in visit if a[j]>=192}
                    if kind=='win':gt['win']|=visit
                    if (kind=='win'and hp==most)or(kind=='C'and v is not None and v>=high-.5):gt['near']|=visit
                for label,indices in gt.items():
                    if not indices:continue
                    nums[label]+=1;alt[label]+=len(indices&cpu)/len(indices)
                    sums[label].update(dict(actual=len(indices&sel)/len(indices),fifo=sum(j<n for j in indices)/len(indices),
                                            some=len(indices&sel)>0,all=indices<=sel))
    assert sorted(samples)==list(range(7168))
    assert [sum(exa.values()),exa['fit'],exa['monitor']]==spec['sizes'] and cnt['steps']==exa['monitor']
    metrics={};err=[]
    for k,v in sums.items():
        assert best['metrics']['n_'+k]==nums[k]
        metrics[k]={t:z/nums[k]for t,z in v.items()}
        for t,hdr in [('actual',''),('fifo','_fifo'),('some','_any'),('all','_all')]:
            err.append(abs(metrics[k][t]-best['metrics'][k+hdr]))
    assert max(err)<1e-10 and worst<1e-4
    out=dict(at=now(),tiny_rank_changes=crossed,max_logit_diff=worst,numpy={k:v/nums[k] for k,v in alt.items()},reader=fh(Path(__file__)),proof=fh(m/'curve.json'),fold_counts=exa,monitor=cnt,
        rows=nums,reader_metrics=metrics,max_abs_error=max(err))
    put(m/'cold-metrics.json',out);print(out)
if __name__=='__main__':verify()
