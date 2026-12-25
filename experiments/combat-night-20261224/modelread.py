"""Read-only cold assessment of M1 and D0. No import of optimizer, teacher or production."""
from nbase import *
from ncp import csvtext
import numpy as np,csv,io
from dosecheck import open_table,decide,LEVELS
Z=T/'student'
def ranker(which):
    path=Z/'models'/which;curve=read(path/'curve.json');fields=[]
    assert fh(path/'args.json')==curve['args'] and fh(path/'student.rs')==curve['head']
    for e in curve['history']:
        i=e['epoch']
        assert fh(path/f'e{i:02d}.gz')==e['weights']
        v=e['metrics']
        if which=='M1':
            val=sum(z*v['metrics'][f'new-{typ}-{n}-{f}'] for n in (96,192)for typ,z in [('goal',3),('near',1),('kill',.4)]for f in ('10','25','25a'))/26.4
            assert abs(val-e['quality'])<1e-12
            record={**v['metrics'],**v['rows']}
        else:val=v['pick_metric'];record=v
        fields.append(dict(round=i,selected=int(i==curve['chosen']),criterion=val,loss=e['loss'],lr=e.get('lr'),steps=e.get('steps'),
                           elapsed=e.get('time',e.get('wall')),**record,sha256=e['weights']))
    assert max(fields,key=lambda x:x['criterion'])['selected']
    key=path/f"e{curve['chosen']:02d}.gz"
    rust=read(T/'roots'/('probe8' if which=='M0'else 'pairprobe')/'cpu-readback.json')
    assert rust['source']==curve['head'] and rust[which.lower()]==fh(key)
    return dict(digest=fh(key),curve=fh(path/'curve.json'),selected=curve['chosen'],rust=rust,
        table=put(D/f'LEARNING-{which}.csv',csvtext(fields))),read(key)
def sample():
    for tag in ['t0','t1']:
        p=Z/tag;s=read(p/'packed.json')
        assert s['source']==fh(p/'complete.gz')
        for k,h,_ in s['shards']:
            f=p/f'packed/{k}.gz'
            assert fh(f)==h
            with np.load(io.BytesIO(gzip.decompress(f.read_bytes())),allow_pickle=False)as frame:
                x=frame['x']
                for rank,index,i,n,heavy,hold,*_ in frame['meta']:
                    if rank%7!=0 or not heavy:continue
                    assert hold
                    yield x[i:i+n]
def m1audit(w):
    # Independent tracial calculation. Recreate the same matrix multiplication
    # per decision (rounding order is material to exact ties).
    d={k:np.asarray(x,'f')for k,x in w.items()};values=defaultdict(list)
    for a in sample():
        x=np.clip(a[:,:64].astype('f'),-2000,2000)
        z=np.clip((x-d['mu'])*d['scale'],-6,6)
        h=(z@d['w1'].T)+d['b1']
        scores=np.clip(np.maximum(0,h)@d['w2'].T+d['b2'],-8.,6.)@np.array([.71,.21,.065,.015],'f')
        for start in (96,192):
            ids=[i for i in range(len(a))if a[i,64]>=start]
            ids.sort(key=lambda i:-scores[i])
            for name,num in (('goal',1),('kill',4),('near',2)):
                hit=[i for i in ids if a[i,65]&num]
                if not hit:continue
                for part in (10,25):
                    top=set(ids[:max(1,len(ids)*part//100)])
                    ratio=len(top.intersection(hit))/len(hit)
                    k=f'new-{name}-{start}-{part}'
                    values[k].append(ratio);values[k+'a'].append(int(ratio==1))
    c=read(Z/'models/M1/curve.json');best=c['history'][c['chosen']]['metrics']
    research={k:sum(vals)/len(vals) for k,vals in values.items()}
    assert len(research)==24
    diff={k:abs(best['metrics'][k]-val)for k,val in research.items()}
    for k,vals in values.items():assert len(vals)==best['rows'][k.rsplit('-',1)[0]]
    assert max(diff.values())<1e-8,diff
    return dict(calculation=research,max_diff=max(diff.values()))
def d0audit():
    p=Z/'stopping';src=read(p/'labels.json')
    hold=[]
    for k,h in enumerate(src['shards']):
        f=p/f'{k}.gz';assert fh(f)==h
        hold.extend(a for a in read(f)if a[0]%7==0)
    assert len(hold)==src['counts']['monitor']
    forest=open_table()
    q=p/'D0';f=q/'monitor.csv';assert fh(f)==read(q/'fit.json')['monitor']
    table=list(csv.DictReader(f.open()))
    errors=[]
    for row in table:
        calc=Counter()
        for rank,offset,_,cost,x,points,goal,near,kill in hold:
            t=int(row['price'])
            if row['mode']!='FIFO':
                floor=96 if row['mode']=='adaptive96'else 192
                obj=decide(forest,x,t,1024,31)[1]
                t=LEVELS[max([j for j,n in enumerate(LEVELS)if floor<=n<=1024],key=lambda j:obj[j])]
            calc.update(roots=1,mean_dose=t,cost=min(cost,t),utility=points[LEVELS.index(t)],q=int(t>192))
            for k,v in [('goal',goal),('near',near),('kill',kill)]:
                calc[k]+=int(0<v<=t);calc[k+'_n']+=int(v>0)
                calc[k+'_plus']+=int(192<v<=t);calc[k+'_lost']+=int(t<v<=192)
        for k,z in calc.items():errors.append(abs(float(row[k])-z/(len(hold)if k in ['mean_dose','utility','cost']else 1)))
    assert max(errors)<1e-9
    return dict(rows=len(hold),max_diff=max(errors),summary=put(D/'LEARNING-D0.csv',f.read_bytes()),
                 spec=read(q/'spec.json'),evidence=read(q/'fit.json'))
def run():
    a,w=ranker('M0');b,w1=ranker('M1')
    assert read(Z/'models/M1/e00.gz')==w
    q=read(Z/'models/M0/cold-metrics.json');assert q['proof']==a['curve']
    x=dict(primary=a,second=b,m0=q,m1=m1audit(w1),d0=d0audit(),reader=fh(Path(__file__)))
    print(put(D/'LEARNING-RECHECK.json',x))
if __name__=='__main__':run()
