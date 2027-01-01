"""Additional measurements using locked paths, never consulted by training or control."""
from measures12 import *
def run():
    guard(False)
    # Same ceiling on time spent inside training phases, including validation.
    # Preserve checkpoint granularity. Report unused budget and avoid interpolating accuracy.
    cohort=read(W/'review/training.json')
    budget={}
    for t in cohort:
        if t['arm'] not in ('KA','K0','KB'):continue
        key=t['run'];r=read(W/f'models/{key}/run.json')
        pre=max((p['elapsed']for p in r['curve']if p['phase']==0),default=0.)
        readings=[]
        for p in r['curve']:
            if not p['phase']:continue
            spent=pre+p['elapsed']
            if spent<=30:readings.append(dict(i=p['i'],spent=spent,unused=30-spent,mae=p['metrics']['plan'],pair=p['metrics']['pair']))
        budget[key]=dict(pre=pre,cap=readings[-1],train=t['train'],choice=t['selected'],mae=t['plan'],pair=t['pair'])
    # Record every member of the intersection of quoted, verified prices.
    z=read(W/'stat/fixed.gz')
    names=read(B/'gatebook.json')['fixed']
    verified=[];first=[];funnel=defaultdict(Counter)
    for x in z['actions']:
        root=x['root'];offers=x['picks']
        for name in names:
            row=offers[name];ctr=funnel[name]
            ctr['roots']+=1
            ctr['applicable']+=row['eligibility'];ctr['quoted']+=row['visits']>0
            ctr['first_changed']+=row['first']!=offers['Plan']['first']
            ctr['focus_changed']+=row['checked']!=offers['Plan']['checked']
            ctr['accepted']+=row['passed']
            ctr['executed']+=row['applied']
            if row['online']!=offers['Plan']['online']:
                ctr['changed']+=1
                ctr[['minus','zero','plus'][1+int(np.sign(row['delta']))]]+=1
        for i,d in enumerate(offers['Plan']['differences']):
            y={m:offers[m]['differences'][i] for m in names}
            assert all(value[:2]==d[:2]for value in y.values())
            for j,collection in ((2,first),(3,verified)):
                if any(row[j] is None for row in y.values()):continue
                collection.append(dict(root=root,action=d[0],delta=d[1],error={m:abs(row[j]-d[1]) for m,row in y.items()}))
    bystage=[{m:stats([x['error'][m]for x in group]) for m in names}for group in (first,verified)]
    # F assessments on held-out thresholds, including both paired outcomes.
    tr=read(W/'review/transfer.gz')
    hold=[]
    for k in (0,1):
        fs=[(float(x[2][k][0]),float(x[3][k][0]))for x in tr['primary']]
        hold.append(dict(n=len(fs),success=sum(x[0]for x in fs),brier=st.fmean((a-b)**2 for a,b in fs)))
    groups=defaultdict(Counter)
    for row in read(W/'offline/w.gz')['results']:
        q=row['q'][0];r=row['results']['requery'];c=groups[q];c['n']+=1
        c['top']+=r['rank']==1;c['multi']+=row['multi']
        if r['first_cost'] is not None:
            c['four']+=0<r['first_cost']<=4;c['twelve']+=0<r['first_cost']<=12
    ref=read(W/'review/action.json')['results']['requery']
    for j,name in [('n','n'),('top','top1'),('four','success4'),('twelve','success')]:
        assert sum(g[j]for g in groups.values())==ref[name],(j,groups)
    actual={}
    for p in (W/'audit_only/first').glob('*.gz'):
        d=read(p);a=d['proofs'];b=d['public']['b']
        assert len(a)==32 and all(r['ticket']==s['ticket'] and r['side']==0 and s['side']==1 for r,s in zip(a[::2],a[1::2]))
        actual[p.stem]=dict(hp=b['hp'],turn=b['turn'],hand=[x['kind']for x in b['hand']],enemies=[x['kind']for x in b['enemies']],
             moves=[x['action'] for x in a[:2]],native=d['choice']['result'],mean=[st.fmean(x['hp'] for x in a[t::2]) for t in (0,1)])
    dense=np.array([[v['d16'],v['d32'],v['se16'],v['se32']]for v in z['dense']])
    noise=dict(n=len(dense),mae=float(abs(dense[:,0]-dense[:,1]).mean()),se=dense[:,2:].mean(0),
        signs=int((dense[:,0]*dense[:,1]<0).sum()),same=int((dense[:,0]==dense[:,1]).sum()))
    print('noise',noise,'held',hold,'W',groups)
    save(W/'review/supplement.gz',dict(cap=budget,errors=bystage,first=first,common=verified,flow=funnel,
        actual=actual,noise=noise,held=hold,offline=groups))
if __name__=='__main__':run()
