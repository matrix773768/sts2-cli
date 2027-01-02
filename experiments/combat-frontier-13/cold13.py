"""Independent readers. No new decisions during FULL. Reconstruct all prices from raw outcomes."""
from base13 import *
from native2 import Pipe,PR
import numpy as np
def natural():
    st=stage('natural_results');s=stage('scored')
    assert st['source']==digest(W/'scored.json') and s['jsonl']==digest(W/'predictions.jsonl')
    program=W/'brief/paired13.py'
    spec=[sys.executable,'-B',str(program),str(W/'predictions.jsonl'),'--reps','4000']
    result=orjson.loads(subprocess.check_output(spec))
    assert result['owners']==st['owners'] and result['cells']==sorted(CELLS) and result['rows']==9600
    assert result['run_shape']==[['1313',4,4],['1314',4,4]]
    np.testing.assert_allclose(result['mse_zero_hand_marg'],np.array(st['stats']['mse'])[[0,3,4]],atol=1e-10,rtol=0)
    np.testing.assert_allclose([result[k]['ci95']for k in ('hand_minus_zero','hand_minus_marg')],st['ci'][:2],atol=1e-10,rtol=0)
    # Fresh from JSONL. Verify per-row partition and support/bank arm semantics.
    seen=set()
    for l in (W/'predictions.jsonl').read_bytes().splitlines():
        q=orjson.loads(l);key=(q['owner'],q['cell'])
        assert group(key[0])=='report' and key not in seen;seen.add(key)
        assert [r['seed']for r in q['runs']]==s['seeds']
        if q['status']!='ok':
            assert all(r['hands']==[r['zero']]*4 for r in q['runs'])
    print(result)
    freeze('paired',program=digest(program),argv=spec,result=result)
def verify_game(pr,b,tape,hp,fork=None):
    v=pr(seed=b['seed'],prefix=b['prefix'],tape=tape,depth=0,trace=True,cap=2048,fork=fork)
    assert not v['nodes'] and not v['unresolved'] and v['end']==hp and len(tape)==len(v['trail'])>0
    now=b['entry'];paid=heal=count=pending=0;acts=[]
    for i,(a,h)in enumerate(zip(tape,v['trail'],strict=True)):
        assert h['b']['hp']==now and h['i']==i and h['a']==a and h['masked']!=a and 0<=a<len(h['m'])
        acts.append(h['m'][a]);pending+=h['b']['choice']is not None
        count+=len(h['cuts'])
        for seq in [*[u[1]for u in h['cuts']],h['events']]:
            for k,x,y,*_ in seq:
                if k=='rep9d_hp':
                    assert x==now;now=y;paid+=max(0,x-y);heal+=max(0,y-x)
    assert now==hp==b['entry']-paid+heal
    return dict(digest=sig(v),paid=paid,heal=heal,c=count,pending=pending,moves=len(tape),actions=sig(acts))
def attach():
    import arena13
    src,_=arena13.boot()
    assert digest(PR)==read(PR.with_suffix('.json'))['sha']==read(D/'plan.json')['contract']['verification']['trace']
    return src
def source(kind,i):
    p=W/kind/f'{i:03d}.gz'
    assert digest(p)==stage('done_'+kind)['files'][i]
    return read(p)
def tickets():
    src=attach();info=stage('choices');lock=stage('rosters')
    roots=read(H.parents[1]/'combat-frontier-11/first/fixed.gz')
    keys=set();proof={};stats=Counter()
    with closing(Pipe(PR))as pr:
        for i,r,t in roots:
            b=src.entry(r);j=info['rows'][i];d=source('actual',i);batch=source('ticket',i)
            assert d['root']==j['root']==batch['root']==t['root'] and j['id']==r['id']
            assert j['sha']==stage('done_actual')['files'][i] and j['prefix']==t['prefix']
            assert j['keys']==[lock['salt']+1000*i+u for u in range(16)]
            used=set();ev=[];results=defaultdict(dict)
            for a,index in j['arms'].items():
                v=d['arms'][a];c=v['commit']
                assert v['pick']==v['decision']['pick'] and t['words'][v['pick']]==c==j['words'][index]
                assert v['tape'][:len(c)+t['step']]==t['prefix']+c
                assert v['trials'][0]==d['arms']['Plan']['trials'][0]
                used.add(tuple(c))
                g=verify_game(pr,b,v['tape'],v['hp'])
                ev.append([a,g]);stats.update(roots=1,root_actions=g['moves'])
            assert set(map(tuple,j['words']))==used and len(used)==len(j['words'])
            for x in batch['rows']:
                key=x['key'];side=x['side'];word=j['words'][side]
                assert key in j['keys'] and (key,side)not in keys and (x['hp']>0)==x['win']
                assert x['tape'][:len(word)+t['step']]==t['prefix']+word
                g=verify_game(pr,b,x['tape'],x['hp'],[t['step'],key])
                stats.update(tickets=1,moves=g['moves'],paid=g['paid'],heal=g['heal'],cuts=g['c'],pending=g['pending'])
                ev.append([side,key,g]);keys.add((key,side));results[side][key]=x['hp']
            assert len(results)==len(used)and all(set(v)==set(j['keys'])for v in results.values())
            proof[t['root']]=dict(evidence=ev,hp={n:sum(results[side].values())/16 for n,side in j['arms'].items()})
            if i%12==11:print(i,stats,flush=True);guard()
    assert stats['tickets']==info['counts']['tickets']
    save(W/'checked/tickets.gz',dict(proof=proof,stats=stats))
def full():
    from verify2 import check_transport
    src=attach();h=src.h
    h.setup();stats=Counter();seen=[]
    panels=read(H.parents[1]/'combat-frontier-11/first/panel-hard.gz')
    aliases={};inverse={}
    for r,b in panels:
        src_file=h.P2/f"{r['i']:04}.gz"
        assert digest(src_file)==r['prefix']
        m=read(src_file)['master'];native=h.pv.sha(m.encode())[:16]
        assert aliases.setdefault(r['donor'],native)==native and inverse.setdefault(native,r['donor'])==r['donor']
    assert len(aliases)==len(inverse)==51
    with closing(Pipe(PR))as pr,closing(h.pv.Verify())as v:
        for i,(r,b)in enumerate(panels):
            p=W/f'checked/full/{i:03d}.gz'
            if not p.exists():
                cases=source('whole',i);e=h.entry(r,v.probe)
                assert e['prefix']==b and e['donor']==aliases[r['donor']]
                raw_proofs={};rows={};counts=Counter()
                for n in ('Plan','H0','H16'):
                    z=cases[n];w=z['result']['world'];s,=w['settled']
                    assert z['case']==r and z['b']==b and z['mode']==n and not z['offline']
                    key=sig(w['tape'])
                    if key not in raw_proofs:
                        raw_proofs[key]=src.truth7.cold(v,e,b,z)
                        counts['distinct']+=1
                    proof=raw_proofs[key]
                    tx=check_transport(z)
                    facts=src.truth7.validate_native(z,proof)
                    g=verify_game(pr,b,w['tape'],s['hp'])
                    native=proof['native'];binding=native['proof']['binding']
                    assert g['paid']==native['paid'] and g['actions']==sig(binding['actions'])
                    assert binding['cs']==s['cs'] and binding['after']==s['after']
                    rows[n]=dict(paid=g['paid'],hp=native['settled'],witness=key,checks=facts,observer=g,transport=tx)
                    counts.update(facts);counts.update(submitted=1,actions=g['moves'])
                    if i==0:
                        w['tape'][0]+=1
                        try:src.truth7.validate_native(z,proof)
                        except AssertionError:counts['tamper']+=1
                        else:raise AssertionError('mutated tape accepted')
                        w['tape'][0]-=1
                # Compress evidence per distinct tape to keep the original disk margins.
                compact={k:dict(native=sig(q['native']),frames=sig(q['frames']),bind=q['native']['proof']['binding'],
                        boundary=sig(q['native']['proof']['boundary'])) for k,q in raw_proofs.items()}
                save(p,dict(rows=rows,proof=compact,counts=counts))
            x=read(p);stats.update(x['counts']);seen.append(digest(p))
            if i%12==0:guard();print(i,stats['submitted'],stats['actions'],flush=True)
    assert len(seen)==154 and stats['submitted']==462 and stats['tamper']==3
    freeze('full',proofs=seen,aliases=aliases,counts=stats,pr=digest(PR),driver=PLAN)
    print(stats)

def reload():
    """Regenerate the four banks after the native clock correction with no training."""
    from learn13 import load,data,torch
    from score13 import readback,order
    from features13 import NAMES
    from cache13 import batches
    cfg=stage('clock_fix');check(cfg['revision'])
    s,rows,p,y,v=readback()
    q,meta,labels=data('report',True)
    assert np.array_equal(labels.numpy(),y)
    for i,(c,u,k,t) in enumerate(meta):
        r=rows[i];assert (r['owner'],r['cell'],r['uid'],r['status'])==(u,c,sig([k,t]),q.reasons[i])
    torch.set_num_threads(3);torch.use_deterministic_algorithms(True)
    dif={};names=['H0','H1','H4','H16','M16']
    with torch.inference_mode():
        for j,seed in enumerate(s['seeds']):
            h=load('H',seed);m=load('M',seed)
            for k,domain in enumerate(s['banks']):
                finger=hashlib.sha256()
                for ix in order(q,128):
                    x=q.args(ix,16,domain=domain)
                    finger.update(x['hands'].numpy().tobytes())
                    preds=[h(dict(x,hands=None))[0],*[h(dict(x,hands=x['hands'][:,:t]))[1]for t in (1,4,16)],m(x,marginal=True)[1]]
                    for l,pred in enumerate(preds):
                        diff=np.abs(p[ix,j,k,l]-pred.numpy())
                        np.testing.assert_allclose(pred.numpy(),p[ix,j,k,l],rtol=.00002,atol=.0003)
                        dif[names[l]]=max(dif.get(names[l],0.),float(diff.max()))
                assert finger.hexdigest()==s['ordered_samples'][k]
            print(seed,dif,flush=True)
    examples={};tot=Counter()
    for i,(_,_,key,t,b,_) in enumerate(batches('report')):
        for j,e in enumerate(b['enemies']):
            for l,name in enumerate(NAMES[5:],5):
                w=q.tab['w'][i,j,l]
                if not w[0]:continue
                kind=e['kind'];tot[(name,kind)]+=1
                examples.setdefault(name,dict(leaf=rows[i]['uid'],slot=j,enemy=e,window=w.tolist()))
    print(tot.most_common(12))
    freeze('reload',rows=len(meta),windows=examples,support=tot.most_common(),max_abs=dif,prior=digest(W/'scored.json'))
def commitments():
    # New process, cold Plan. Re-run a complete root, including all its conditions.
    import arena13 as ar
    src,a=ar.boot();choices=stage('choices');cfg=stage('rosters')
    i=max(range(96),key=lambda j:len(choices['rows'][j]['words']))
    j=choices['rows'][i];_,r,t=read(H.parents[1]/'combat-frontier-11/first/fixed.gz')[i]
    b=src.entry(r);before=source('ticket',i);live=source('actual',i)
    original={(v['key'],v['side']):v for v in before['rows']}
    ar.load_net(cfg['live'])
    replay=[];dt=time.perf_counter()
    with closing(ar.connect())as host:
        for name in reversed(cfg['live']):
            z=ar.one(host,b,name,dict(audit_force=t['prefix']))
            tr=z['result']['world']['search_log'][0]['f6'];ref=live['arms'][name]
            assert tr['commit']==ref['commit'] and tr['pick']==ref['pick']
            assert tr['result7']==ref['decision']
            assert z['prices']==ref['prices'] and z['result']['world']['tape']==ref['tape']
        for k in reversed(j['keys']):
            for side,word in enumerate(j['words']):
                prefix=t['prefix']+word
                z=host.run(b,src.j.cfg('Plan'),dict(audit_force=prefix,resalt_at=t['step'],resalt_key=k))
                w=z['world'];s,=w['settled']
                ref=original[k,side]
                assert w['tape']==ref['tape'] and w['tape'][:len(prefix)]==prefix
                assert (s['hp'],s['win'])==(ref['hp'],ref['win'])
                replay.append([k,side,s['hp'],sig(w['tape'])])
        idn=ar.identity(host)
    assert len(replay)==len(original)
    print(i,t['root'],len(replay))
    save(W/'checked/replica.gz',dict(i=i,items=replay,seconds=time.perf_counter()-dt,identity=idn))

def settle():
    """Recount from cold witnesses using explicit owner resampling, independent of the summaries."""
    import statistics as st
    summaries={}
    for title,whole in [('fixed',False),('whole',True)]:
        stored=read(W/f'outcome/{title}.gz')
        reference=H.parents[1]/'combat-frontier-11/first'
        if whole:
            rows=read(reference/'panel-hard.gz')
            roster=[r for r,b in rows]
            prices=[]
            for i in range(len(rows)):
                p=W/f'checked/full/{i:03d}.gz';assert stage('full')['proofs'][i]==digest(p)
                prices.append({n:v['hp'] for n,v in read(p)['rows'].items()})
        else:
            z=read(W/'checked/tickets.gz')
            rows=read(reference/'fixed.gz')
            roster=[r for i,r,t in rows];prices=[z['proof'][t['root']]['hp']for i,r,t in rows]
        for v,r,row in zip(prices,roster,stored['rows'],strict=True):
            assert v=={n:st.mean(x)for n,x in row['hp'].items()}
            assert r['cell']==row['c'] and r['donor']==row['donor'] and r['id']==row['id']
        owners=sorted(set(r['donor']for r in roster));distribution=defaultdict(list)
        for i,r in enumerate(roster):distribution[r['donor']].append(i)
        # Alternate bootstrap generator. Repeat indices per donor across every cell.
        import random
        rng=random.Random(131091)
        periods=[[i for u in rng.choices(owners,k=len(owners))for i in distribution[u]]for _ in range(4000)]
        summary={}
        for name,out in stored['pairs'].items():
            a,b=name.split('-')
            d=np.asarray([float(v[a]-v[b])for v in prices])
            assert abs(d.mean()-out['micro'][0])<1e-10
            labels=np.asarray([CELLS.index(r['cell'])for r in roster])
            def macro(ix):
                return (np.bincount(labels[ix],weights=d[ix])/np.bincount(labels[ix])).mean()
            assert abs(macro(list(range(len(d))))-out['macro'][0])<1e-10
            b1=np.asarray([d[x].mean()for x in periods]);b2=np.asarray([macro(x)for x in periods])
            assert np.isfinite(b2).all()
            summary[name]=[d.mean().item(),np.quantile(b1,[.025,.975]).tolist(),float(macro(list(range(len(d))))),
                  np.quantile(b2,[.025,.975]).tolist()]
        print(title,summary)
        summaries[title]=summary
    freeze('recount',source=code('cold13.py'),prices=summaries,seed=131091,reps=4000)
