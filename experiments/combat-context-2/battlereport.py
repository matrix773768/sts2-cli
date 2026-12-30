"""Report repeated online play separately from the frozen continuation comparison."""
from rootreport import out,smooth,pt
from transfercheck import native,murows
from activeenv import *
from statistics import mean,median
def details(batch):
    rows=[]
    for f in sorted((OUT/'entrance'/batch/'main').glob('*.gz')):
        d=get(f.relative_to(OUT));r=d['r']
        a=d['runs']
        rev=get('entrance/review/inverse/'+f.name)['runs']if batch=='review'else {}
        if rev:
            assert get('entrance/review/inverse/'+f.name)['order']==d['order'][::-1]
            cold=get('entrance/review/cold/'+f.name)['runs']
        for m,v in a.items():
            if v['status']!='complete':
                raise ValueError((f,m,v['status']))
            z=v['result'];t=v['ns']/1e9;alt=rev[m]/1.e9 if rev else None
            p=t/(a['P']['ns']/1e9)
            hp=z['settled']
            assert z['won']==(hp>0)and sum(z['fees'])==z['paid']
            t0=a['T']['result']
            if rev:
                assert (cold[m]['hp'],cold[m]['win'],cold[m]['pot'],cold[m]['paid'])==(hp,z['won'],z['drink'],z['paid'])
            rows.append(dict(batch=batch,entry=r['id'],cell=r['cell'],donor=r['donor'],encounter=d['enc'],start=d['entry'],
                method=m,backend=z.get('backend','W-safe'),arm=z['arm'],win=int(z['won']),hp=hp,paid=z['paid'],
                drinks=z['drink'],discard=z['discard'],edges=len(z['tape']),policy_s=t,reverse_s=alt,paired_s=(t+alt)/2 if rev else t,
                p_ratio1=p,p_ratio2=rev[m]/rev['P']if rev else None,over20=int(p>20 or bool(rev and rev[m]>20*rev['P'])),
                host_start_ms=v.get('init',0)*1.e-6 if 'init'in v else None,proof_ms=z.get('proof_time',0)/1.e6,
                delta_hp=hp-t0['settled'],delta_win=int(z['won'])-int(t0['won']),changed=int(z['tape']!=t0['tape']),
                common_paid=z['paid']-t0['paid']if z['won']and t0['won']else None,
                delta_drink=z['drink']-t0['drink'],tape_hash=sha(raw(z['tape']))[:16]))
    return rows
def matrix(rows):
    ret=[]
    for batch in ['review','dev']:
        batchrows=[r for r in rows if r['batch']==batch]
        for cell in ['all']+sorted({r['cell']for r in batchrows}):
            data=[r for r in batchrows if cell=='all'or r['cell']==cell]
            for m in sorted({r['method']for r in data}):
                sel=[r for r in data if r['method']==m]
                other=[r for r in data if r['method']=='T']
                times=[r['paired_s']for r in sel]
                ratios=[v for r in sel for v in (r['p_ratio1'],r['p_ratio2'])if v is not None]
                hp=[r['delta_hp']for r in sel]
                common=[r['common_paid']for r in sel if r['common_paid']is not None]
                rev=[r['reverse_s']for r in sel if r['reverse_s']is not None]
                direct=[r['policy_s']for r in sel]
                ratio=lambda field:mean(r[field]for r in sel)/mean(r[field]for r in other)
                largest=max(sel,key=lambda r:max(r['p_ratio1'],r['p_ratio2']or 0))
                worst=min(sel,key=lambda r:r['delta_hp'])
                best=max(sel,key=lambda r:r['delta_hp'])
                ret.append(dict(batch=batch,cell=cell,method=m,n=len(sel),wins=sum(r['win']for r in sel),
                  rescues=sum(r['delta_win']>0 for r in sel),losses=sum(r['delta_win']<0 for r in sel),
                  mean_hp=mean(r['hp']for r in sel),gain=mean(hp),more=sum(d>0 for d in hp),less=sum(d<0 for d in hp),
                  drinks=sum(r['drinks']for r in sel),delta_drinks=sum(r['delta_drink']for r in sel),
                  joint=len(common),joint_paid=mean(common)if common else None,changed=sum(r['changed']for r in sel),
                  worst=worst['entry'],min_delta=worst['delta_hp'],best=best['entry'],max_delta=best['delta_hp'],
                  direct=mean(direct),reverse=mean(rev)if rev else None,mean_s=mean(times),p95=pt(times,.95),maximum=max(times),
                  slowest_round=max(rev+direct),vs_T=ratio('paired_s'),vs_T_1=ratio('policy_s'),vs_T_2=ratio('reverse_s')if rev else None,
                  worst_P=max(ratios),tail_entry=largest['entry'],above20=sum(r['over20']for r in sel),exceedances=sum(v>20 for v in ratios)))
    return ret
def report():
    rows=[];events=[]
    for batch in ['dev','review']:
        rows.extend(details(batch))
        es,counts=native(batch)
        info(batch,counts)
        events.extend(dict(batch=batch,**row)for row in es)
    ms=matrix(rows)
    for m in ms:
        if m['cell']=='all'and m['batch']=='review':info(m['method'],m['wins'],m['rescues'],m['losses'],round(m['gain'],3),round(m['vs_T'],2),m['above20'])
    for k,v in [('FIGHTS',rows),('ROOMS',ms),('TRIGGERS',events),('MU',murows())]:out(k,v)
if __name__=='__main__':report()
