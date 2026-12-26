"""Exclusive locks and runtime identity. No costs or outcomes enter the blind design."""
from registry import *
from summary5 import digest
from valid import ARMS
CODE='check5.py opt.py live5.py trial.py registry.py dev.py valid.py parent5.py compile5.py build5.py controlled.rs resume.rs roll.rs freeze5.py run5.py audit5.py'.split()
def fingerprint():
    return {name:hashfile(HOME/name)for name in CODE}
def runtime():
    dep=read(K/'lock.json')['confirmation_lock']['code_and_weights']
    for p,h in dep['weights'].items():assert hashfile(A/p)==h
    for p,h in dep['code'].items():assert hashfile(FOUR/p)==h
    for tag,exe in [(NATIVE,'lab.exe'),('v02','roll.exe')]:
        path=J/'build'/tag;meta=read(path/'meta.json')
        if tag==NATIVE:assert source(path/'source')==meta['source'] and hashfile(path/exe)==meta['binary']['sha256']
        else:assert hashfile(path/'main.rs')==meta['src'] and hashfile(path/exe)==meta['binary']
    return dict(PW=hashfile(J/'build'/NATIVE/'lab.exe'),X=hashfile(J/'build/v02/roll.exe'),parent=hashfile(native()),cfg=dep['cfg'],weights=dep['weights'],prior=sha(raw(dep['code'])))
def save_summary():
    rows=[]
    for tag,arms in [('d1','P W R3 R4 H4 F4 A5 J5 F5 L4'.split()),('d2',ARMS)]:
        for r in digest(tag,arms):rows.append(dict(study=tag,**r))
    sheet('DEV',rows)
    for r in rows:
        if r['study']=='d2'and r['group']=='All':print(r,flush=True)
    return rows
def freeze(nom,tier):
    assert not (J/'registry/confirmation.gz').exists()
    assert 'OPT5_CELL' not in os.environ
    assert not (J/'blind').exists()
    rows=list(spec.read(DOC/'DEV.csv'))
    assert nom in ARMS[2:]
    dev=next(r for r in rows if r['study']=='d2'and r['group']=='All'and r['arm']==nom)
    assert int(dev['n'])==1680 and float(dev['ratio'])<5
    # Persist literal public configurations, no model or hidden-data dispatch.
    policies={cell(i,a):recipe(nom,i,a)for i in ORDER for a in DECK}
    assert len(set(map(raw,policies.values())))<=2
    data=dict(at=now(),nominee=nom,dev=dev,code=fingerprint(),runtime=runtime(),tier=tier,policies=policies,remaining=left(),backend='v02')
    print(store('search-freeze.json',data),publish('SEARCH.json',data))
def review_plan():
    return dict(method='independent native action replay every world, then all clusters and arm sequences reversed in new processes; compare every ordered tape including deaths, fallbacks and tails',native=hashfile(native()),reader=hashfile(HOME/'audit5.py'),gap='First four clusters per encounter in order of manifest, D0 H R HR. Use exact parent final t and t minus elapsed turns with valid intervals on unclosed continuations. Add max P-X and min P-X and longest double X. Also a directed dev fallback.',stats='10,000 PCG64(251205) stratified paired cluster resamples in canonical sorted order, check5 plus separate direct reconstruction. Type 7 linear percentiles for bootstrap, nearest rank latency. Death at 64 retained. Leave out one recalculates affected layer means.')
def seal_plan():
    m=lockread()
    r=read(J/'search-freeze.json');assert r['code']==fingerprint()and r['runtime']==runtime()
    tier=r['tier']
    q=read(J/'registry/confirmation.gz')
    assert q['tier']==tier and q['domain']=='confirmation'
    v=list(specrows('confirmation'))
    assert len(v)==spec.TIERS[tier]*28
    names=sheet('PLAN',v)
    rp=store('review-plan.json',review_plan());assert rp==publish('REVIEW-PLAN.json',review_plan())
    m['confirm'].update(initial_lock_sha256=hashfile(J/'initial.json'),dev_summary=hashfile(DOC/'DEV.csv'),
        X_code_config_sha256=hashfile(J/'search-freeze.json'),arm_runtime_hashes=r['runtime'],transfer_frozen_at=r['at'],
        work_and_timeout_rules='Per quote visits in SEARCH. Strictly more aborts without publishing partial value. Separate checks at 650k cached pre-deals and 120k menus. Failed new search retains old complete remaining plan, else decrease depth down to 3 at up to 300k visits each, then 2 at 2k. 60s safety cutoff checked between decisions. At most 180 native actions. Fail closed on inconsistent state or resource guard.',
        fallback_and_plan='If no initial quote, P whole fight, charge both. No re-entry. If existing horizon depleted, reserve depth one up to 5000 states per segment. No P preview. Prior plan re-indexed with original horizon until recompute after observation. Always clear after combat.',
        tier=tier,plan_sha256=names,private_identity_manifest_sha256=hashfile(J/'registry/confirmation.gz'),
        overlap_check='Disjoint master ranges plus raw and folded identity de-dup vs reserved metadata and both development panels. Check ordered HP for every deck. No future- or performance-based sampling.',
        order_and_timer='all six permutations rotating every group. Independent same-seed resets. GetProcessTimes cumulative host+branches+worker delta (15.625ms quantized); remove top physical thread CPU measured by front::ticks for PW; separate isolated native process for X, charge all controller and plan IPC and full fallback. Report raw and gross sensitivity. Warmup on development only. Eight concurrent workers, common full affinity.',
        review_plan_and_hash=rp,stop_and_recovery='immutable per 7-deck cluster. Resume failed shard on same seeds. Retain exception, no replacement. All complete before reveal. No resampling decisions or online changes. User supplement continues isolated extensions.',
        output_dir='blind',lock_time=now())
    assert not (J/'blind').exists() and git('rev-parse','HEAD')==m['initial']['actual_head']
    m.update(phase='confirm',elapsed=time.monotonic()-MONO,free=safe(16e9))
    print(store('confirm.json',m),publish('LOCK.json',m),now(),left())
def check():
    m=read(J/'confirm.json');c=m['confirm']
    assert hashfile(J/'confirm.json')==hashfile(DOC/'LOCK.json')
    for k,f in [('initial_lock_sha256',J/'initial.json'),('X_code_config_sha256',J/'search-freeze.json'),('plan_sha256',DOC/'PLAN.csv'),('private_identity_manifest_sha256',J/'registry/confirmation.gz'),('review_plan_and_hash',J/'review-plan.json'),('dev_summary',DOC/'DEV.csv')]:assert c[k]==hashfile(f)
    r=read(J/'search-freeze.json')
    assert r['code']==fingerprint() and c['arm_runtime_hashes']==runtime()==r['runtime']
    assert [tuple(str(x)for x in v.values())for v in specrows('confirmation')]==[tuple(v.values())for v in spec.read(DOC/'PLAN.csv')]
    return r
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='summary':save_summary()
    if cmd=='nominate':freeze(*args)
    if cmd=='lock':seal_plan()
    if cmd=='check':print(check()['dev'],now())
