from runset3s import *
import statistics
def group(r,d):
    if d['stage']in ('denied','base'):return d['stage']
    new=any(t.startswith('card.')for t in r['remaining'])
    if d['stage']=='joint':return 'joint-new' if new else 'joint-old'
    if d['stage']=='existing':return 'existing'
    return 'new-auto'if new else 'old-auto'
def battles(rows):
    out=[];cost=[];ctrl=[];pres=[];a=Counter()
    for i,(r,off)in enumerate(zip(rows,read(Z3s/'disabled.gz'),strict=True)):
        k=r['rank'];idx=f'T{i+1:02d}'
        assert k==off['rank']
        pair=read(Z3s/f'run/{k}.gz');z=pair['D'];qs=z['quotes'];sw=z['switch']
        t=read(Z3s/f'cold/{k}.gz');count=Counter(t['counts']);a.update(count)
        uses=sum(sum(q['uses'].values())for q in qs)
        assert len(sw)==len(t['events'])and len(sw)==len(z['states'])
        receipt=t['refs']['D']
        b=dict(case=idx,part=r['part'],room=r['room'],encounter=r['enc'],stage=r['stage'],cause=group(r,r),keys='+'.join(r['unlock']),
            prior=int(not r['remaining']),result='dead'if z['dead']else'win',hp=r['start'][2],loss=z['loss'],self_loss=count['self'],
            drink=receipt['drink'],discard=receipt['discard'],steps=len(sw),quotes=len(qs),old_quotes=off['compared'],alt=len(t['sides']),
            choices=count['choice'],post=count['post'],outside=sum(q['real_outside']for q in qs)-count['intermediate'],
            truncated=sum(q['truncated']for q in qs),open=sum(q['open']for q in qs),edges=sum(q['edges']for q in qs),
            fast=sum(q['fast']for q in qs),uses=uses,played=raw(t['chosen']).decode(),switch=sw,
            reentry=len(re.findall('U+F',sw.lstrip('U'))),cold=hashfile(Z3s/f'cold/{k}.gz'))
        out.append(b)
        for arm,p in pair.items():
            cost.append(dict(case=idx,arm=arm,wall_ms=p['wall']/1e6,cpu_ms=p['cpu']/1e6,physical_ms=p['physical']/1e6,
                quotes_ms=sum(q['ns']for q in p['quotes'])/1e6,slow_ms=max(q['ns']for q in p['quotes'])/1e6))
        for q in qs:
            if q['truncated']:a['truncated_quotes']+=1
        if k in PILOT:
            v=read(Z3s/f'pilot/{k}.gz')
            pres.append(dict(case=idx,room=r['room'],key=b['keys'],loss=v['loss'],wall_ms=v['wall']/1e6,
                cpu_ms=v['cpu']/1e6,max_ms=max(q['ns']for q in v['quotes'])/1e6,steps=len(v['states']),full=bool(v['full'])))
        if (Z3s/f'sensitivity/{k}.gz').exists():
            for run in [z,read(Z3s/f'sensitivity/{k}.gz')]:
                ctrl.append(dict(case=idx,width=run['width'],picks=run['picks'],loss=run['loss'],
                    edges=sum(q['edges']for q in run['quotes']),steps=len(run['states']),wall_ms=run['wall']/1e6,full=bool(run['full'])))
    table(D3s/'PILOT.csv',pres);table(D3s/'SENSITIVITY.csv',ctrl);table(D3s/'COST.csv',cost);table(D3s/'BATTLES.csv',out)
    print(a)
    print({k:sum(r[k]for r in out)for k in 'loss self_loss drink discard steps quotes old_quotes alt choices post outside truncated open edges fast uses reentry'.split()})
    for arm in 'UD':
        s=[v for v in cost if v['arm']==arm]
        print(arm,{k:(round(sum(v[k]for v in s),2),round(statistics.median(v[k]for v in s),2),max(v[k]for v in s))for k in ('wall_ms','cpu_ms','physical_ms','slow_ms')})
    return out
def report():
    rows=locked();out=battles(rows);tried={r['rank']:o for r,o in zip(rows,out)}
    events=[];stages=[];diag=Counter();gaps=Counter();axes=Counter();hist=Counter();failed=Counter()
    for r,d,e,v in zip(root(),read(Z3s/'ledger.gz'),read(Z3s/'scan.gz')['evidence'],read(Z3s/'cuts.gz'),strict=True):
        side=r['room'];g=group(r,d);n=r['rank'];b=tried.get(n,{})
        blockers={'parent':r['remaining'],'mapping':v['mapping'],'automatic':v['auto'],'final':d['gaps']}
        for stage,z in blockers.items():
            gaps[side,stage,'+'.join(z)or'pass']+=1
            if z:axes.update((side,stage,t)for t in z)
        if not r['checked']:
            fs=[t for t in e['causes']if t.startswith('failure.')]
            assert len(fs)==1
            diag[side,'primary',fs[0]]+=1
        diag.update((side,'object',t)for t in e['causes']if not t.startswith('failure.'))
        if not d['gaps']:hist[side,'+'.join(d['used'])or'base']+=1
        if d['gaps']==['joint.roster-effects'] and d['bind']:failed[side,r['enc']]+=1
        item=dict(room=side,donor=r['donor'],parent=not r['remaining'],mapping=not v['mapping'],automatic=not v['auto'],final=not d['gaps'],
            source=g,diagnostic=r['checked'],bound=d['bind'],tried=int(bool(b)),loss=b.get('loss',0),split=r['part'],dead=b.get('result')=='dead')
        assert item['parent']==item['mapping']<=item['automatic']<=item['final']
        events.append(item)
    matrix=[];billing=[]
    for side in ('Weak','Normal','ALL'):
        vs=[v for v in events if side=='ALL'or v['room']==side]
        def number(key):return sum(y[key]for y in vs)
        def donors(pool):return {y['donor']for y in pool}
        orig=donors(y for y in vs if y['parent'])
        for stage in ('parent','mapping','automatic','final'):
            ok=[y for y in vs if y[stage]]
            gain=[y for y in ok if not y['parent']]
            stages.append(dict(room=side,stage=stage,static=len(ok),donors=len(donors(ok)),increase=len(gain),lost=0,
                gain_donors=len(donors(gain)),new_donors=len(donors(ok)-orig)))
        for g in ('base','old-auto','new-auto','existing','joint-old','joint-new'):
            gs=[y for y in vs if y['source']==g]
            matrix.append(dict(room=side,source=g,static=len(gs),donors=len(donors(gs)),complete=sum(v['tried']for v in gs),
                probe=sum(v['tried']for v in gs if v['split']=='probe'),loss=sum(v['loss']for v in gs)))
        billing.append(dict(room=side,pop=len(vs),localized=len(vs)-number('diagnostic'),prior_binding=number('diagnostic'),bound=number('bound'),
            admitted=number('final'),opening_menu=number('final'),attempted=number('tried'),complete=number('tried'),timeout=0,open=0,
            static_denied=len(vs)-number('final'),runtime_refusal=0,regression=0,proxy=0,untested_pass=number('final')-number('tried'),
            untested_all=len(vs)-number('tried'),deaths=number('dead'),loss=number('loss')))
    print(stages[-1],billing,failed.most_common(15))
    table(D3s/'STAGES.csv',stages);table(D3s/'ORIGIN.csv',matrix);table(D3s/'SCOPE.csv',billing)
    table(Z3s/'gaps-all.csv',[dict(room=s,stage=p,reason=k,count=n)for(s,p,k),n in gaps.most_common()])
    short=Counter()
    for (s,p,k),n in gaps.items():
        short[s,p,k if k.count('+')<3 else 'longer']+=n
    for name,data in [('DIAG',diag),('AXES',axes),('GAPS',short)]:
        table(D3s/(name+'.csv'),[dict(room=s,stage=p,reason=k,count=n)for(s,p,k),n in data.most_common()])
    table(D3s/'PACKS.csv',[dict(room=s,required=k,count=n)for (s,k),n in hist.most_common()])
if __name__=='__main__':report()
