"""Decompose FULL HP by survival pattern. No new moves or changes to acceptance.
All rows are post hoc. For a source-only stratum report entry weights, not a reweight to missing rooms.
"""
from nbase import *
from ncp import csvtext
import numpy as np,csv
KINDS=('both','rescue','lost','neither')
ARMS={'f6':[('P','N256m29'),('P','N256m36b96'),('P','N384m10'),('N256m36b96','N384m10')],
      'f5':[('P','W'),('P','N2048m29'),('W','N2048m29')]}
def piece(ftag,tag,left,right,rows):
    clusters=sorted(set(x['master']for x,y in rows));group={v:i for i,v in enumerate(clusters)}
    data=np.zeros((len(group),8));counts=Counter();total=Counter();pot=0;cpu=0
    for x,y in rows:
        a=x['end'];b=y['end'];assert x['win']==(a>0)and y['win']==(b>0)
        role=('both' if a else 'rescue')if b else ('lost'if a else'neither')
        counts[role]+=1;total[role]+=b-a
        pot+=x['drink']-y['drink'];cpu+=y['cost']-x['cost']
        data[group[x['master']]]+=[1,b-a,(b>0)-(a>0),x['drink']-y['drink'],*((b-a)*(kind==role) for kind in KINDS)]
    raw=data.sum(0);assert raw[0]==len(rows)and raw[1]==sum(total.values())and raw[2]==counts['rescue']-counts['lost']
    assert data[:,7].max()==data[:,7].min()==0 and total['neither']==0
    trial=np.random.default_rng(24122801);draws=[]
    # Draw clusters. Each selected master supplies all member fights in the named slice.
    for pos in range(0,4096,64):
        w=trial.integers(len(group),size=(64,len(group)))
        freq=np.bincount((w+len(group)*np.arange(64)[:,None]).ravel(),minlength=64*len(group))
        b=freq.reshape((64,-1))@data
        draws.extend(b[:,1:]/b[:,:1])
    low,high=np.quantile(draws,[.025,.975],axis=0)
    row=dict(study=ftag,base=left,test=right,group=tag,entries=len(rows),donors=len(group),extra_cpu_ms=cpu/1e6/len(rows))
    for j,key in enumerate(('hp','survival','saved',*KINDS)):
        if key in KINDS:row[key+'_n']=counts[key];row[key+'_sum']=total[key]
        row[key]=raw[j+1]/raw[0];row[key+'_lo']=low[j];row[key+'_hi']=high[j]
    return {k:float(v) if isinstance(v,np.generic)else v for k,v in row.items()}
def restoration():
    p=T/'fixed';idx=read(D/'PANEL-INDEX.json');maximum=defaultdict(int);unique=Counter();receipt=Counter();paths=[]
    for tag in ('f4','f5','f6'):
        m=read(p/tag/'matrix.gz')
        assert fh(p/tag/'matrix.gz')==read(p/tag/'verified.json')['results']
        fresh=Counter();groups=defaultdict(list);seen=set()
        for x in m:
            if tag=='f6'and x['arm']=='P':
                master=x['master'];maximum[master]=max(maximum[master],x['source_steps']);unique[master]+=x['source_steps']
            if x['origin_run']!=tag:continue
            assert x['full']
            groups[x['master']].append(x);seen.add(x['rank'])
        for k,raw_rows in groups.items():
            cursor=0
            for r in sorted(raw_rows,key=lambda y:(y['j'],y['order'])):
                to=r['source_steps'];prior,t,cpu,cycles=r['restore']
                assert cursor==prior and to>=cursor
                fresh.update(issued=1,fully_reused=int(prior==to),extended=int(0<prior<to),
                             cold=int(prior==0),raw_steps=to,executed=to-prior,wall_ns=t,thread_ns=cpu,cycles=cycles)
                cursor=to
        assert fresh['issued']==read(p/tag/'verified.json')['new']
        paths.append(dict(study=tag,masters=len(groups),entries=len(seen),**fresh))
    assert len(maximum)==6265 and sum(unique.values())==idx['summary']['summed_prefix']
    assert sum(maximum.values())==idx['summary']['single_prefix']
    tally=dict(one_pass=sum(maximum.values()),cold_per_entry=sum(unique.values()),masters=len(maximum),schedule=paths,
               all=sum(q['executed']for q in paths),replayed=sum(q['executed']for q in paths)-sum(maximum.values()))
    print(tally)
    return tally
def run():
    sources={};output=[]
    with (D/'FIXED-DELTA.csv').open(encoding='utf-8-sig')as stream:
        current={(x['study'],x['base'],x['test']):x for x in csv.DictReader(stream)}
    for tag,pairs in ARMS.items():
        path=T/'fixed'/tag
        meta=read(path/'verified.json');assert meta['results']==fh(path/'matrix.gz')and not meta['unresolved']
        sources[tag]=fh(path/'paired/independent.json');d=defaultdict(dict)
        for v in read(path/'matrix.gz'):
            assert v['full']and v['arm']not in d[v['rank']]
            d[v['rank']][v['arm']]=v
        assert len(d)==meta['entries']
        for a,b in pairs:
            groups=defaultdict(list)
            for i,r in d.items():
                x,y=r[a],r[b]
                assert all(x[k]==y[k]for k in ['master','entry','cell','seed','j','donor_win','origin'])
                names=['all','prior_win'if x['donor_win']else'prior_defeat']
                if x['cell']=='2.Boss':names.append('boss2');names.append('boss2_prior_win'if x['donor_win']else'boss2_prior_defeat')
                for name in names:groups[name].append((x,y))
            for name,rows in groups.items():
                rec=piece(tag,name,a,b,rows);output.append(rec)
                if name!='all':continue
                if (tag,a,b)in current:
                    old=current[tag,a,b]
                    assert int(old['n'])==len(rows)
                    for col,target in [('hp','delta'),('survival','win'),('saved','saved')]:
                        assert abs(rec[col]-float(old[target]))<1e-8
                print(tag,a,b,*[round(rec[x],5)for x in ('hp','hp_lo','hp_hi','both','rescue','lost','survival','survival_lo','survival_hi')])
    print(put(D/'SURVIVAL.json',dict(source=sources,restore=restoration(),reader=fh(Path(__file__)),table=put(D/'SURVIVAL.csv',csvtext(output)),
       definition='HP saved per entry from shared wins, rescues, lost wins and shared defeats. Entry-weighted per stratum. 4096 original-donor paired draws, post-hoc breakdown, no change to official research criteria.')))
if __name__=='__main__':run()
