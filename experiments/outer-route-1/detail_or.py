"""Closed-block diagnostics only. Separate conditional calibration, unsupported cases and the model readout."""
from tables_or import *
from fit_or import cell,family2,phase
def domain_stats(data,d):
    old=load(U/'initial.json');new=load(U/'updated.json')
    events=defaultdict(Counter)
    for name,ls in [('historical',load(U/'observations.gz')),('pilot',load(U/'engineering.gz'))]+[
            (k,[(v['seed'],v['records']) for v in data if v['arm']==k]) for k in ARMS]:
        for s,rows in ls:
            for g,t,kind,e,h,p,gold,y,l,*_ in rows:
                k=family2(kind,e)
                if k=='progress':continue
                idx=cell(k,h,p,gold)
                row=events[name,g,t,k,e]
                row['n']+=1
                row['dead']+=1-y
                if k=='Special' or e not in new['tables'][g+str(t)]['laws'].get(k,{}):
                    row['unsupported']+=1
                    continue
                for ver,model in [('old',old),('new',new)]:
                    cells=model['tables'][g+str(t)]['laws'][k][e]['cells']
                    ct,die,branches=cells[idx]
                    row[ver+'_death']+=die
                    row[ver+'_sq']+=(1-y-die)**2
                    if ver=='new':
                        row['supported']+=1
                        row['pooled']+=ct[3]==0
                        row['updated']+=ct[4]>=2
                        if y:
                            row['won']+=1
                            row['loss']+=l
                            row['model_loss']+=sum(a*b[0] for a,b in zip(new['tail'],branches))
    group=defaultdict(Counter);items=[]
    for (name,g,t,k,e),c in events.items():
        group[name,k].update(c)
        items.append(dict(source=name,region=g,stage=t,kind=k,enemy=e,**metrics(c)))
    csvout(d,'by_enemy',items)
    csvout(d,'calibration',[dict(source=name,kind=k,**metrics(c)) for (name,k),c in sorted(group.items())])
def metrics(c):
    n=c['supported']
    div=lambda v,w:v/w if w else None
    return dict(n=c['n'],supported=n,dead=c['dead'],pooled=c['pooled'],updated=c['updated'],
        old_deaths=c['old_death'] if n else None,new_deaths=c['new_death'] if n else None,
        old_brier=div(c['old_sq'],n),new_brier=div(c['new_sq'],n),won=c['won'],
        net_loss_ratio=div(c['loss'],c['won']),model_loss_ratio=div(c['model_loss'],c['won']))
def effective(data,d):
    # Only the latest actual V planning root in this act BEFORE an encountered enemy is eligible.
    raw=defaultdict(list);stats=[];per=[]
    for a in data:
        if not a['arm'].startswith('V'):continue
        start=a['boss'].get('1',{}).get('step',math.inf)
        for f in a['fights']:
            act=f['act'];room=f['room']
            queries=[r for r in a['controls'] if 'relative' in r and (act==1 or r['step']>start) and r['step']<f['i']]
            key=f['enc']+'@'+str(phase(act,f['floor']))
            corr=queries[-1]['relative'].get(key) if queries else None
            if room not in ('Elite','Boss'):assert not corr
            raw[a['arm'],act,room].append((corr,f))
            if corr:
                i='hi' if corr[0]>1.05 else 'lo' if corr[0]<.95 else 'mid'
                per.append(dict(arm=a['arm'],act=act,enc=f['enc'],room=room,group=i,win=int(f['win']),
                                 ratio=corr[0],pred=corr[1],hp=f['before'][0],spent=f['drinks'],
                                 loss=f['before'][0]-f['post'][0]))
    for (a,act,room),v in sorted(raw.items()):
        good=[(j,f) for j,f in v if j]
        stats.append(dict(arm=a,act=act,room=room,encountered=len(v),covered=len(good),
                          low=sum(j[0]==.7 for j,f in good),high=sum(j[0]==1.4 for j,f in good),
                          mean=numbers(j[0] for j,f in good),mean_pred=numbers(j[1] for j,f in good),
                          mean_actual=numbers(f['before'][0]-f['post'][0] for j,f in good)))
    csvout(d,'v_coverage',stats)
    buckets=[]
    for act,room,g in product([1,2],['Elite','Boss'],['lo','mid','hi']):
        v=[x for x in per if (x['act'],x['room'],x['group'])==(act,room,g)]
        buckets.append(dict(act=act,room=room,group=g,n=len(v),**{f:numbers(x[f] for x in v)
                          for f in ('ratio','hp','spent','pred','loss','win')}))
    csvout(d,'v_actual',buckets)
def extra(data,diffs,d):
    table={(a['seed'],a['arm']):a for a in data}
    d0={}
    for v in diffs:
        d0[v['seed'],v['left'],v['right']]=v
        d0[v['seed'],v['right'],v['left']]=v
    attribution=[]
    for x,y in PAIRS:
        c=defaultdict(Counter)
        for s,k in table:
            if k!=x or (s,y) not in table:continue
            z=d0.get((s,x,y))
            a,b=table[s,x],table[s,y]
            key=(z['kind'],z['act'],('early' if phase(z['act'],z['floor']+int(z['kind']=='route'))==0 else 'late')) if z else ('same',0,'same')
            obj=c[key]
            obj['n']+=1
            obj['clear1']+=int(bool(a['boss'].get('1',{}).get('win')))-int(bool(b['boss'].get('1',{}).get('win')))
            obj['clear2']+=int(a['status']=='Boss2Clear')-int(b['status']=='Boss2Clear')
        for (k,act,stage),o in sorted(c.items()):
            attribution.append(dict(pair=x+'-'+y,kind=k,act=act,stage=stage,n=o['n'],net1=o['clear1'],net2=o['clear2']))
    csvout(d,'first',attribution)
    rows=[]
    for a in data:
        for i,z in a['boss'].items():
            rows.append(dict(arm=a['arm'],act=i,enemy=z['enemy'],**{k:z[k] for k in ('hp','cap','ratio','opening','relic','up',
                'smith','cumulative','pot','spent','risk','finish','win')}))
    stats=[]
    for k,i in product(ARMS,['1','2']):
        ls=[r for r in rows if r['arm']==k and r['act']==i]
        for e in ['all']+sorted({r['enemy'] for r in ls}):
            v=[r for r in ls if e=='all' or r['enemy']==e]
            stats.append(dict(arm=k,act=i,enemy=e,n=len(v),**{x:numbers(r[x] for r in v) for x in list(rows[0])[3:]}))
    csvout(d,'boss_summary',stats)
def export(d,role,archive):
    data,diffs=collect(role)
    domain_stats(data,d)
    effective(data,d)
    extra(data,diffs,d)
    if archive:
        for k in ARMS:
            save(U/'reuse'/f'{k}.gz',[[v['seed'],v['records']] for v in data if v['arm']==k])
        save(U/'reuse/first.gz',diffs)
        save(U/'reuse/switches.gz',[[a['seed'],a['arm'],a['changes']] for a in data])
        save(U/'reuse/camps.gz',[[a['seed'],a['arm'],a['camps']] for a in data])
        save(U/'reuse/maps.gz',[[a['seed'],a['arm'],a['moves']] for a in data])
        hist=load(U/'history.json')
        rows=[dict(world=r['seed'],part=p['file'],status=r['status'],sha=r['ref'],fingerprint=r['fp'],battles=len(r['fights']))
                for p in hist['parts'] for r in load(U/'history'/p['file'])]
        csvout(d,'history',rows)
        reserved=load(U/'reservation.json');cfg=load(U/'lock.json')
        roles={s:k for k,v in reserved['roles'].items() for s in v}
        csvout(d,'exclude',[dict(**r,role=roles[r['seed']],assigned=int(r['seed'] in cfg['seeds'])) for r in reserved['reserved']])
        for key in ['lock','repair','identity','history','anchors','tags']:
            put(d/(key+'.json'),load(U/(key+'.json')))
        for key in ['initial','updated']:
            save(d/(key+'.json.gz'),load(U/(key+'.json')))
        csvout(d,'incidents',[dict(id=p.stem,role=x['args'][0],world=x['args'][1],arm=x['args'][2],
                 error=x['error'].strip().splitlines()[-1],resolved=int((x['args'][1],x['args'][2]) in {(a['seed'],a['arm']) for a in data}))
                 for p in sorted((U/'incidents').glob('*.json')) for x in [load(p)]])
    print('diagnostics',role,len(data),elapsed())
if __name__=='__main__':
    if sys.argv[1]=='confirm':
        assert (U/'confirm.json').exists()
        export(L,'confirm',True)
    else:export(U/('diagnostic'+str(time.time_ns())),'measure',False)
