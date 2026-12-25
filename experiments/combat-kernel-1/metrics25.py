"""Tabulate the independently checked distributions. Run outside measurement."""
from pathlib import Path
import sys,io,csv,collections,json,math
import numpy as np
from cold25 import load,T,digest,eq,verify,run
def table(file,headers,rows):
    with file.open('w',encoding='utf-8-sig',newline='')as f:
        wr=csv.writer(f);wr.writerow(headers);wr.writerows(rows)
def compare(d):
    if (T/'verdict.json').exists():raise ValueError('already closed for disposition')
    lock=load(T/'lock.json');s=load(T/'open.json')
    review={tag:load(T/tag/'review.json') for tag in ('replay','cuts','poolcuts','pilotfight','devfast')}
    if lock['n']:
        review['held']=v=load(T/'held/review.json')
        assert v['rows']==lock['n']
    for tag,q in review.items():assert digest(T/tag/'done.json')==q['digest']
    best=lock['best']
    keys=['cpu','proposal','cycles','generation','wall','total','service','restore','roots','moves','native','candidates','bounds','end','reject','paths','dup',
      'traces','legal','ordering','conditional','crows','cbatches','budget','init','branch','advance','free','lookup','contest','queue','cwall','forward','pack','native_peak','host_peak','prefix_ns','sample_ns','identify_ns','binding_ns','physics_ns','query_serial_ns','query_write_ns','queries','inline_s','bcalls','snapshot_ns','calls']
    data=[];ratios=[]
    for tag,y in review.items():
        if 'stats'not in y:continue
        for k,t in y['stats'].items():
            num=y['rows']*(6 if tag in ('cuts','poolcuts')else 1)
            if k.startswith('all/'):
                print(tag,k,'ms',*[round(t[a][0]/num/1e6,3)for a in ('cpu','proposal','advance','branch','forward','pack')])
            for name in keys:
                if name in t:data.append([tag,k,name,*t[name]])
        for k,t in y['ratios'].items():
            for i,q in enumerate(('decision_or_fight','proposal','proposal_cycles','generation_wall')):
                ratios.append([tag,k,q,t[0][i],t[1][i],t[2][i]])
    table(d/'timing.csv',['study','group/arm','measure','total','p50','p95'],data)
    table(d/'ratios.csv',['study','ratio','measure','point','p025','p975'],ratios)
    v=review['replay']['micro'];n=np.asarray(v['counts']).sum()
    den=[n]*3+np.asarray(v['counts']).sum(0).tolist()+[n]
    a=np.asarray(v['rounds']);t=a.sum(axis=1)
    stages=['empty','clone','reset_step','prepared_continue','rejected','C_boundary','unknown_draw','other_rng','terminal_unwind','chain']
    out=[]
    for i,flag in enumerate(['N','R']):
        for j,name in enumerate(stages):
            wall,cpu,cycles,calls,amount=t[i,j];z=den[j]*6
            if z:out.append([flag,name,z,wall,cpu,cycles,calls,amount,round(wall/z/1e3,4),round(z*1e9/wall),*[round(y/(den[j]*2)/1e3,4)for y in a[i,:,j,0]]])
    table(d/'edges.csv',['arm','step','count','wall_ns','cpu_ns','cycles','allocations','requested_bytes','wall_us','rate','round1_us','round2_us','round3_us'],out)
    e=review['cuts']['stats']['all/N']
    f=e['advance'][0]/e['generation'][0]
    speed=t[0,9,0]/t[1,9,0];prediction=1-f+f/speed
    observed=review['cuts']['ratios']['R/N'][0][3]
    estimator=dict(f=f,s=speed,forecast_ratio=prediction,actual=observed,delta=observed-prediction)
    print('Amdahl',estimator)
    pool=load(T/'qualpool/pass.json');assert pool['checks']==review['replay']['checks']
    legacy=load(T/'legacy/pass.json')
    for name,h in legacy['outputs'].items():
        assert digest(T/'legacy'/name)==h
        eq(load(T/'legacy'/name),load(T/'qualify'/name))
    count=0
    for i,r in enumerate(load(T/'pilot.gz')):
        part=load(T/'replay/parts'/(r['world_key']+'.gz'));orig=next(x for x in part['rows']if x['i']==i)
        a=load(T/'qualpool'/f'{i}.gz');verify(a);eq(a,orig['reference'])
        count+=a['world']['search_log'][0]['nplan']['micro']['checks']
    assert count==pool['checks']
    chosen=review.get('held',{});use=False
    if chosen:
        ratio=chosen['ratios'][best+'/N'];print('held',ratio)
        use=(ratio[2][0]<1 and not chosen['unresolved'])
        assert chosen['groups']==len(set(q['world_key'] for q in load(T/'hold.gz')[:lock['n']]))
    verdict=dict(held=lock['n'],kernel={'RC':3,'RCM':7}[best]if use else 0,eligible=bool(use),best=best,checks=count,
       speed_model=estimator,gate='upper endpoint of paired CPU ratio below 1; paired semantic equality; no unresolved FULL',
       files={k:digest(T/k/'review.json')for k in review},groups={k:[x['rows'],x['groups'],x['unresolved']]for k,x in review.items()})
    for file in ['open.json','release.json','lock.json']:
        (d/file).write_bytes((T/file).read_bytes())
    data=json.dumps(verdict,indent=2,default=lambda x:x.item()).encode()
    (T/'verdict.json').write_bytes(data);(d/'verdict.json').write_bytes(data)
    print(verdict['kernel'])
if __name__=='__main__':compare(Path(sys.argv[1]))
