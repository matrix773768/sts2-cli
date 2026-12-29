"""Build the physical ledger from immutable independent receipts one entry at a time."""
from blind8 import *
from counter8night import roles
from metrics8 import features
from pairs8 import combat,ci,flat,pct,clean
import pair1
from post8 import report as publish,receipt as save,score_manifest,check_light
def counters(c):
    return {k:v for k,v in c.items()}
def coverage(ok,n):
    return round(ok/n,6)if n else''
def short(u):
    return {k:u[k]for k in ('won','paid','drink','discard','settled','whole','cpu','proof_time')}|dict(tape=sha(raw(u['tape'])),steps=len(u['tape']))
def collect():
    f=locked();allrows=entries()
    base='ledger';info('collect',len(allrows))
    stamp_id=digest(OUT/'freeze.json')
    for i,t in enumerate(allrows):
        dest=f'{base}/w{i:04}.gz'
        if (OUT/dest).exists():continue
        z=dict(i=i,ident=t['id'],cell=t['cell'],donor=t['donor'],source=t['source'],pin=stamp_id,helper=digest(__file__))
        enc=t.get('enc');pub=t.get('public');start=None
        rows={};m0=None
        for a in t['play']:
            key=arm_file(t,a);cfg=f['cells'][t['cell']]['config'][a]
            row=rows[a]=dict(role=a,status='missing',receipt='',full=False,loaded=False,quoted=False,first_bound=False)
            if not (OUT/key).is_file():continue
            original=get(key)
            assert original['slot']==i and original['cell']==t['cell']and original['arm']==a and original['donor']==t['donor']
            receipt=digest(OUT/key)
            assert get(mark(t,a))['lock']==stamp_id
            v=original.get('result')
            row.update(status=original['status'],receipt=receipt)
            if v is None:continue
            if enc is None:enc=original['enc']
            if pub is None:pub=original['public']
            if start is None:start=original['start_hp']
            assert (enc,pub,start)==(original['enc'],original['public'],original['start_hp'])
            row['loaded']=True
            if row['status']!='FULL':
                row['quoted']=bool(v.get('rows')or v.get('math',{}).get('quotes'))
                continue
            assert len(v['projection'])==len(v['tape'])+1 and sum(v['fees'])==v['paid']and v['proof']
            assert v['settled']>=0 and v['won']==(v['settled']>0)and v['whole']>0 and v['cpu']>=0
            if m0 is None:m0=v['projection'][0]
            assert m0==v['projection'][0]
            route,stats=features(v,cfg)
            row.update(short(v),route=route,stats=counters(stats),full=True,first_bound=True,quoted=True)
            if a!='P':
                assert route=='native'or t['cell']in ('1Normal','1Weak')and a=='T'
                if route=='native':row['gate']=(v.get('scope')or{}).get('pass_to_native',['direct'])
                else:row['gate']=['E58']
                row.update(mechanism=v['mechanism'])
            if t['source']=='eb'and a=='P':row['p_proof']=sha(orjson.dumps(v['proof'],option=orjson.OPT_SORT_KEYS))
        # A1 outside E58 has the same standalone policy as U, tested independently.
        if 'U'in rows and rows['U']['full']and rows['T']['full']and rows['T']['route']=='native':
            assert rows['U']['tape']==rows['T']['tape']
        z.update(enc=enc or'?',public=pub or'',entry=start,arms=rows)
        save(dest,orjson.dumps(z))
        if i%256==255:info('read back',i+1)
    info('collected')
def ledger():
    h=digest(OUT/'freeze.json')
    for i,item in enumerate(entries()):
        r=get(f'ledger/w{i:04}.gz')
        assert r['pin']==h and r['ident']==item['id']and r['i']==i
        yield r
def view(r,a):return r['arms'][roles(r['cell'],a)]
def pair(r,a,b):
    x=view(r,a);y=view(r,b)
    return (r['donor'],x,y)if x['full']and y['full']else None
def lightrows(source):
    out=[];gaps=[]
    for r in source:
        row=dict(slot=r['ident'],cell=r['cell'],enc=r['enc'],donor=r['donor'],start_hp=r['entry'])
        for a in 'TPUKRD':
            if roles(r['cell'],a)not in r['arms']:continue
            q=view(r,a)
            prefix=a+'_'
            row[prefix+'state']=q.get('route',q['status'])
            for h in ('won','settled','paid','drink','discard','steps','whole','cpu','proof_time'):
                key=prefix+(h+'_ms'if h in ('whole','cpu','proof_time')else h)
                row[key]=round(q[h]/1e6,3)if h in q and key.endswith('_ms')else int(q[h])if h in q else''
            if not q['full']and a==q['role']:
                gaps.append(dict(slot=r['ident'],arm=a,cell=r['cell'],enc=r['enc'],status=q['status'],receipt=q['receipt']))
        out.append(row)
    publish('FIXED.csv',out)
    head='slot,arm,cell,enc,status,receipt\n'
    publish('GAPS.csv',gaps if gaps else head)
def ebcontrol():
    f=locked()
    m=score_manifest()
    frozen=table(PANEL/'P.csv')
    prev={r['slot']:r for r in frozen}
    archive=defaultdict(list);disputes=[]
    for r in ledger():
        if r['source']!='eb':continue
        slot=r['ident'];p=prev[slot]
        for a,x in r['arms'].items():
            vals=[int(x[k])for k in ('won','settled','paid','drink','discard','whole')]if x['full']else['']*6
            entry=dict(zip(pair1.COLUMNS,[PIN,slot,r['public'],a,x['status'],*vals,x['receipt']],strict=True))
            assert r['public']==p['public']
            if a=='P'and x['full']:
                if not all(int(p[k])==entry[k] for k in pair1.COLUMNS[5:10]):disputes.append(slot)
            if entry['status']=='missing':entry['status']='not_run'
            archive[a].append({k:str(y)for k,y in entry.items()})
    if disputes:save('eb/P-differences.json',disputes)
    summary=[]
    for a,v in archive.items():
        assert len(v)==768
        location=OUT/f'eb/{a}.csv'
        if not location.exists():save(f'eb/{a}.csv',csvbytes(v))
        assert table(location)==v
        if a=='P':continue
        for name,ref in [('published',frozen),('interleaved',archive['P'])]:
            z=pair1.compare(m,PIN,ref,v,64)
            key=f'eb/{a}_{name}.json'
            if not (OUT/key).exists():save(key,z)
            assert raw(get(key))==raw(z)
            summary.append(dict(arm=a,reference=name,rankable=z['rankable'],complete=z['coverage']['candidate']['groups']['All']['full'],
                ref_complete=z['coverage']['reference']['groups']['All']['full'],paired=768 if z['rankable']else'',
                over20=z['pairs']['All']['over_20x']if z['rankable']else'',P_disputes=len(disputes)))
            info('EB',summary[-1])
    publish('PANEL.csv',summary)
def rows_in(rec,s):
    return [x for x in rec if s in ('All',x['cell'],x['cell'][0],x['enc'])]
def totals():
    f=locked();arr=list(ledger())
    lightrows(arr)
    index=get('allocation.json');coverage_rows=[];performance=[];contrasts=[]
    for scope in ['All','1','2',*CELLS]:
        rows=rows_in(arr,scope)
        if not rows:continue
        n=len(rows);allT=[view(x,'T')for x in rows];ok=[x for x in allT if x['full']]
        math_n=sum(u['route']=='E58'for u in ok)
        seen=sum(index['available'][k]for k in set(x['cell']for x in rows))
        used=Counter()
        for x in ok:
            c=Counter(x['stats'])
            used['expanded']+=c['chance_search']>0;used['observable']+=c['divergent']>0
            used['direct']+=c['direct_multi']>0 if x['route']=='native'else 0
            used['multibranch']+=c['tree_multi']>0;used['open']+=c['redecide']>0
            used['single_only']+=c['multi']==0
            used['no_law_multiple']+=c['multi']>0 and c['tree_multi']==0
            used['budget']+=c['cap_roots']>0
        cv=dict(group=scope,entries=seen,assigned=n,unmeasured=seen-n,donors=len(set(r['donor']for r in rows)),
            loaded=sum(x['loaded']for x in allT),first=sum(x['quoted']for x in allT),first_bound=sum(x['first_bound']for x in allT),
            full=len(ok),rate=coverage(len(ok),n),miss=n-len(ok),wins=sum(x['won']for x in ok),death=sum(not x['won']for x in ok),
            math=math_n,native=len(ok)-math_n,math_rate=coverage(math_n,n),native_rate=coverage(len(ok)-math_n,n),**used)
        coverage_rows.append(cv)
        for a in 'TPUKRD':
            if any(roles(r['cell'],a)not in r['arms']for r in rows):continue
            v=[view(r,a)for r in rows if view(r,a)['full']]
            if not v:continue
            times=[y['whole']/1e6 for y in v]
            cpus=[y['cpu']/1e6 for y in v]
            ratios=[(view(r,a)['whole']/view(r,'P')['whole'],r['ident'])for r in rows if view(r,'P')['full']and view(r,a)['full']]
            if ratios:maxr,slot=max(ratios)
            else:maxr=slot=''
            performance.append(dict(group=scope,arm=a,assigned=n,full=len(v),won=sum(x['won']for x in v),hp=round(mean(x['settled']for x in v),5),
                paid=round(mean(x['paid']for x in v),4),drinks=round(mean(x['drink']for x in v),4),discards=sum(x['discard']for x in v),
                ms=round(mean(times),4),p95=round(pct(times),4),maximum=round(max(times),4),cpu=round(mean(cpus),4),cpu95=round(pct(cpus),4),cpu_max=round(max(cpus),4),
                proof_ms=round(mean(x['proof_time']/1e6 for x in v),4),max_ratio=round(maxr,5)if ratios else'',ratio_slot=slot,over20=sum(z>20 for z,_ in ratios)))
        for a,b in [('T','P'),('K','U'),('K','R'),('K','D'),('K','P'),('U','P'),('T','U')]:
            if any(roles(r['cell'],a)not in r['arms']or roles(r['cell'],b)not in r['arms']for r in rows):continue
            if a=='T'and b=='U'and scope not in ('1Weak','1Normal'):continue
            obs=[x for r in rows if (x:=pair(r,a,b))]
            if not obs:continue
            contrasts.append(dict(group=scope,test=a,baseline=b,assigned=n,**combat(obs)))
        if scope in ('1Normal','1Weak'):
            mathrows=[r for r in rows if view(r,'T').get('route')=='E58']
            for a,b in [('U','T'),('K','T'),('T','P')]:
                obs=[x for r in mathrows if (x:=pair(r,a,b))]
                if obs:contrasts.append(dict(group=scope+'_math',test=a,baseline=b,assigned=len(mathrows),**combat(obs)))
        info('summary',scope,n,len(ok),math_n)
    publish('COVERAGE.csv',coverage_rows);publish('OUTCOMES.csv',performance);publish('PAIRS.csv',contrasts)
if __name__=='__main__':globals()[sys.argv[1]]()
