"""Take over only after the readback and public-policy parity report exists."""
from common_p2 import *
import tempfile
sys.path.insert(0,str(R/'engine'))
from OuterRoute.session import CONFIG,validate,Official,ARM,BINARY_HASH
from OuterRoute.policy import TABLE_HASH,TAGS_HASH
from run_p2 import bounded

def specification():
    info=OUT/'confirmation.json'
    proof=load(info)
    assert proof['lock']==digest(O/'lock.json') and proof['table']==TABLE_HASH
    assert proof['combat']=='ALL96-26121911' and proof['source']==digest(U/'closed.json')
    origin=load(U/'identity.json')['deploy']
    ref=load(O/'legal/build.json')['binary']
    assert ref['sha256']==BINARY_HASH
    dest=Path('engine-builds/official-outer-p2-v1')/Path(ref['path']).name
    return dict(schema='sts2.rep.outer-policy.v1',id=ARM,version='0.113.0',player='Ironclad',ascension=10,save_load=False,
        acts=[1,2],beta=1.,validation='FULL',scope=['route','ordinary_rest_or_smith'],
        entry='python engine/OuterBuild/official20.py SEED',kernel='B2-NBC',
        battle_sha256=origin['policy'],combat='ALL96-26121911',hard_rooms=['act2/Elite','act2/Boss'],
        fallback=dict(card_reward='B-XL@32000',other='REP-5'),collector=dict(ref,path=dest.as_posix()),
        actor=origin['actor'],actor_hash=origin['co'],value=origin['value'],
        value_hash='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96',
        table_sha256=TABLE_HASH,tags_sha256=TAGS_HASH,source=HEAD,
        confirmation=dict(path=info.relative_to(R).as_posix(),sha256=digest(info)))

def stage():
    cfg=verify_lock()
    spec=validate(specification())
    assert len(cfg['replay'])==8
    for key in ('actor','value'):
        assert digest(A/spec[key]['path'])==spec[key]['sha256']
    p=A/spec['collector']['path']
    src=A/load(O/'legal/build.json')['binary']['path']
    assert digest(src)==BINARY_HASH and not CONFIG.exists()
    if not p.exists():
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_suffix('.partial')
        with tmp.open('xb') as f:
            f.write(src.read_bytes());f.flush();os.fsync(f.fileno())
        assert digest(tmp)==BINARY_HASH
        tmp.rename(p)
    assert digest(p)==BINARY_HASH
    if not (O/'candidate.json').exists():put(O/'candidate.json',spec)
    assert load(O/'candidate.json')==spec
    print('sealed confirmation bound',digest(OUT/'confirmation.json'),flush=True)
def replay(stage_name):
    cfg=verify_lock()
    candidate=O/'candidate.json'
    assert load(candidate)==specification()
    pre=stage_name=='probe'
    if pre:
        session=Official(manifest=candidate)
    else:
        assert load(CONFIG)==load(candidate)
        sys.path.insert(0,str(R/'engine/OuterBuild'))
        import official20
        session=official20.Official()
    out=[]
    with session:
        for idx in (cfg['replay'][:2] if pre else cfg['replay'][::-1]):
            s=cfg['seeds'][idx]
            old=load(O/'confirm'/f'{s}-P2.gz')
            w,r=session.actual(s)
            assert r['verified'] and r['verification']=='FULL' and r['outer']=='P2'
            assert r['signature']==old['signature'] and r['status']==old['status']
            assert r['model_requests']==old['model_requests']
            assert r['proof']['counts']==old['proof']['counts']
            for key in ('tape','od_entries','act2_milestones','ov_end','ov_fights','rows'):
                assert w[key]==old['world'][key],(idx,key)
            out.append(dict(index=idx,seed=s,signature=r['signature'],steps=w['steps'],
                            controls=len(r['model_requests']),status=r['status']))
            print(stage_name,idx,s,'matched',flush=True)
    put(OUT/(stage_name+'.json'),dict(rows=out,spec=sig(session.identity)))
def install():
    safe()
    assert len(load(OUT/'probe.json')['rows'])==2
    spec=specification()
    assert spec==load(O/'candidate.json') and sig(spec)==load(OUT/'probe.json')['spec']
    assert not CONFIG.exists()
    put(CONFIG,spec)
    print('active configuration',digest(CONFIG))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='child':
        assert sys.stdin.readline().strip()=='begin'
        assert sys.argv[2] in ('probe','accept')
        replay(sys.argv[2])
    elif mode=='stage':stage()
    elif mode=='install':install()
    elif mode in ('probe','accept'):
        sys.exit(bounded(mode))
    else:raise ValueError(mode)
