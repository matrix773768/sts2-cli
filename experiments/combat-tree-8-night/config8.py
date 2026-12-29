"""Immutable development candidates and single final assignment. Do not use the blind roles to adjust knobs."""
from blind8 import *
from relaymath8 import Mixed
from carrier8 import attach
from run8 import fresh
from make8 import network
from p2_8 import registry
from copy import deepcopy
def compare_cfg(c):
    assert c['U']['tree']and 'math'not in c['U']and c['U'].get('event',0)==0
    assert c['K']['event']in (3,5,7)and c['R']['event']==4
    assert c['K']['turns']==2 and c['U']['turns']==3 and c['K']['extend']==4
    assert c['D']['turns']==4
    base={k:v for k,v in c['U'].items()if k not in ('event','turns','extend','samples')}
    for a in ['U','K','R','D']:
        assert all(c[a][k]==v for k,v in base.items())
        assert set(c[a])<=set(base)|{'event','turns','extend','samples'}
        assert 'fast'not in c[a]and 'audit'not in c[a]and 'spectrum'not in c[a]
        assert c[a]['samples']>=5
    assert c['U']['samples']==c['R']['samples']==c['K']['samples']
    assert dict(c['K'],event=4)==c['R']
    return c
def propose(tag,name,study,k):
    v=get(f'study/{study}/study.json')
    assert v['access']=='DEV'and v['tag']==tag and v['binary']==digest(binary(tag))
    a=v['arms']
    c=compare_cfg(dict(tag=tag,name=name,study=study,arm=k,U=a['U'],K=a[k],R=a['R'],D=a['D'],exe=v['binary']))
    details=dict(c,source=digest(OUT/f'study/{study}/study.json'),logged=now())
    info('dev candidate',name,save(f'candidates/{name}.json',details))
def read_candidate(name):
    c=get(f'candidates/{name}.json')
    assert c['exe']==digest(binary(c['tag']))and c['name']==name
    assert c['source']==digest(OUT/f"study/{c['study']}/study.json")
    return compare_cfg(c)
def rollout(name,key,n,skip):
    c=read_candidate(name)
    tag=c['tag'];roster=registry('dev')
    assert 0<=skip<skip+n<=len(roster)and not (OUT/'freeze.json').exists()
    book=f'mixedDev/{key}'
    policies={'T':dict(c['U'],math=True),'K':dict(c['K'],math=True)}
    spec=dict(tag=tag,source=digest(OUT/f'candidates/{name}.json'),policies=policies,first=skip,n=n,at=now())
    if not (OUT/book/'spec.json').exists():save(book+'/spec.json',spec)
    existing=get(book+'/spec.json')
    assert all(existing[k]==spec[k]for k in ('tag','source','policies','first','n'))
    stats=Counter();t0=time.time()
    ss=attach()
    try:
        with closing(Mixed(tag,policies['T']))as host:
            for i in range(skip,skip+n):
                for a in ('TK'if i%2==0 else'KT'):
                    path=f'{book}/{a}/{i:04}.gz'
                    if (OUT/path).exists():continue
                    try:r=fresh(ss,host,roster[i],policies[a])
                    except Exception:
                        save(f'incidents/{time.time_ns()}.json',dict(phase=key,arm=a,i=i,error=traceback.format_exc()))
                        raise
                    save(path,orjson.dumps(r))
                    stats[a,r['status']]+=1
                    stats[a,'A1']+=bool(r['world']['act2_milestones']['boss1'])
                    stats[a,'battles']+=len(r['fights'])
                    if not r['valid']:info(key,a,i,'not complete',r['status'])
                if (i-skip)%8==7:info('DEV',key,i-skip+1,int(time.time()-t0),stats)
    finally:ss.lab.close()
def freeze(name,red,livekey,calibration='core',trajectory='128'):
    verify();p=original();env=guard()
    assert not (OUT/'freeze.json').exists()
    c=read_candidate(name);tag=c['tag']
    assert (OUT/'native'/tag/'build.json').is_file()
    r=get(f'redteam/{red}/design.json')
    assert r['policies']==[c['U'],c['K']]and r['tag']==tag and r['exe']==c['exe']
    audit=list(sorted((OUT/f'redteam/{red}').glob('s*.gz')))
    assert len(audit)==len(r['records'])and all(len(set(read(s)['changed']))==1 for s in audit)
    for f in HERE.glob('*.rs'):assert digest(f)==get(f'native/{tag}/build.json')['files'][f.name]==digest(OUT/f'native/{tag}/{f.name}')
    assert digest(network())==get(f'native/{tag}/build.json')['files']['model.a51']
    assert calibration in ('core','withD')and int(trajectory)in (0,32,64,128)
    cells={};strategies={'T':dict(c['U'],math=True),'P':None,'K':c['K'],'R':c['R']}
    if calibration=='withD':strategies['D']=c['D']
    for k in CELLS:
        # T and U are exactly identical outside the first two ordinary cells.
        # A1 EB panel uses the same host and choices. Never insert K on coverage failures.
        decisions=deepcopy(strategies)
        if k in ('1Weak','1Normal'):decisions['U']=c['U']
        cells[k]=dict(arms=list(decisions),config=decisions)
    natural={'P':None,'T':strategies['T'],'K':dict(c['K'],math=True)}
    q=get('start.json')
    assert digest(ROOT/'configs/rep-outer-official.json')==q['config']
    pre=get(f'mixedDev/{livekey}/spec.json')
    assert pre['source']==digest(OUT/f'candidates/{name}.json')and pre['tag']==tag
    assert all((OUT/f'mixedDev/{livekey}/{a}/{i:04}.gz').is_file()for a in 'TK' for i in range(pre['first'],pre['first']+pre['n']))
    data=dict(at=now(),remaining=remain(),environment=env,base=HEAD,branch=BRANCH,plan=PLAN,config=q['config'],
        tag=tag,sha=digest(binary(tag)),relay=digest(binary('relay2')),asset=me.inputs(),a51=digest(network()),
        source=digest(OUT/f'native/{tag}/build.json'),collection=digest(OUT/'p2/fixed/block-0-512.json'),
        candidate=digest(OUT/f'candidates/{name}.json'),red=red,live=livekey,
        eb=p['eb'],cells=cells,natural=p['natural'],natural_order=list(natural),natural_config=natural,
        deeper_uniform=calibration,natural_event_count=int(trajectory),
        warm=cohort('dev',192)['1Normal'][0],all_sources=pins(),
        files={k:v for k,v in pins().items()if k.endswith('.rs')or k in {
            'night8.py','job8.py','make8.py','plan8.py','register8.py','config8.py','blind8.py','natural8.py',
            'p2_8.py','carrier8.py','relaymath8.py','math8.py','mathserver8.py','bench8.py','verifyfight8.py',
            'dev8.py','run8.py','scope8night.py','fork8.py','counter8night.py'}},
        completion='T whole fight on every allocated start and native proof, genuine death counts, technical and missing remain. One attempt. No controller fallback.',
        primary='Eight equally weighted cell fractions of autonomous T completions. Also report both acts, pooled and worst cell. Survival K vs U (T outside ordinary A1), paid and resources both alive. T vs P on all, K vs R for event targeting. Secondary G1/E58 T vs pure U in A1 ordinary on routed subset. D, if allocated, is the deeper uniform cost control.',
        budget='Per-entry ratio online to simultaneous P max 20. Compare mean times of K:U and K:R against 0.90..1.10, separately flag cells. The original P panel times and simultaneous P differ.',
        natural_method='128 untouched starts, interleaved P2 and same T. Additional K with same E58 gate for natural_event_count preregistered prefix only. No synchronizing paths after divergence.',
        review=dict(main=['U','K'],secondary=['R','K'],qualification='First different selected segment at a common root menu, both valid. Sort within cell by predeclared hash on public key, unique original donors across all cells. Also two largest adverse and favorable differences by outcome/HP, diagnostic only.',
                    per_cell=[4,8,12],trials=[32,64,128,256,512],cluster='donor',criteria='Freeze number of keys and Monte Carlo count before releasing conditional futures. Use cost and time only. Keep first-only and repeated re-decisions apart.'),
        stop='Use the complete single allocation if feasible. Missing rolls stay assigned. No tuning, no repeat/replacement. Start final review by T0+32400.')
    info('frozen',save('freeze.json',data))
    locked()
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='rollout':rollout(sys.argv[2],sys.argv[3],*map(int,sys.argv[4:]))
    elif cmd in ('freeze','propose'):globals()[cmd](*sys.argv[2:])
    else:raise ValueError(cmd)
