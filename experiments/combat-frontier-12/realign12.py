"""Correction for offline common-menu addressing, before independent labels.
Only the first regular decision's simulation jobs exist in the matched replay.
An identical C reached on a later step does not make later information eligible.
The online pilot, controller and signed configuration are unchanged.
"""
from runtime12 import *
import fixed12
from fixed11 import same
def address(t):
    return a.config('Adapter')['key']+int(t['step'])*100003+12031*10000000019
def record():
    assert not (W/'choices.json').exists()and not (W/'trials/fixed').exists()
    mismatches=[]
    for p in sorted((W/'aligned').glob('*.gz')):
        saved=read(p)['scores']
        for mode,v in read(W/'capture/fixed'/p.name)['records'].items():
            x=v['stage']['steps'][0]['values']
            err=max(abs(a-b)if a!=b else 0 for a,b in zip(x,saved[mode]['c'],strict=True))
            if err>.0002:mismatches.append([p.stem,mode,err])
    path=W/'review/align_failure.json'
    if not path.exists():save(path,mismatches)
    bad=read(path)
    assert sorted(bad)==sorted(mismatches)
    lock('scope',dict(source=digest(W/'confirmed.json'),diffs=bad,
        problem='Offline common replay collected the first available simulation across a whole battle. Three sibling C had no draw at the actual decision but a matching hash later.',
        repair='Replay all 96 with only packet step == signed decision step, separately reexecute E12 with original controller. Keep the existing Plan, KB and all signed choices. No repricing or reselection.',
        prior={p.name:digest(p)for p in (W/'aligned').glob('*.gz')},
        actual={p.name:digest(p)for p in (W/'capture/fixed').glob('*.gz')}))
def replay(part='0',stride='1'):
    guard();scope=read(W/'scope.json')
    init(['E12']);jobs=[]
    for x in fixed12.pool('fixed'):
        if x['i']%int(stride)!=int(part):continue
        t=x['t'];root=t['root'];dest=W/f'aligned2/{root}.gz'
        if dest.exists():continue
        oldfile=W/f'aligned/{root}.gz';capfile=W/f'capture/fixed/{root}.gz'
        assert digest(oldfile)==scope['prior'][oldfile.name] and digest(capfile)==scope['actual'][capfile.name]
        prev=read(oldfile);cap=read(capfile);key=address(t)
        keep={k:v for k,v in prev['trials'].items()if v['key']==key}
        en=a.engines['E12'];en.reset();en.trials=keep
        ans=same(x,en)
        actual=cap['records']['E12']['stage']['steps'][0]['values']
        err=max(abs(u-v)if u!=v else 0 for u,v in zip(actual,ans['c'],strict=True))
        assert err<.0002,(root,err,key)
        jobs.append((x['i'],t,a.entry(x['r']),dest,keep,ans,err))
    with closing(connect())as host:
        for j,(i,t,b,dest,keep,ans,err)in enumerate(jobs):
            samples.clear();a.start('E12')
            out=host.run(b,dict(cfg('E12'),collect12=True),dict(audit_force=t['prefix']))
            r=out['world']['search_log'][0]
            assert r['step']==t['step']and r['f6']['offer']['words']==t['words']
            seen={}
            for c,v in samples:
                if v['key']==address(t):seen.setdefault(hashboard(c),v)
            assert seen==keep,(t['root'],len(seen),len(keep))
            save(dest,dict(i=i,old=t['root'],key=address(t),trials=keep,common=ans,error=err,
                 pick=r['f6']['pick'],commit=r['f6']['commit'],proof=r['f6']['result7']))
            if j%10==0:print(part,j,err,flush=True);guard(False)
        assert not host.identity()['denied']
def check():
    fixes={};changes=[];errors=[]
    for p in sorted((W/'aligned2').glob('*.gz')):
        v=read(p);k=p.stem
        prior=read(W/'aligned'/p.name);oldv=prior['scores']['E12']
        live=read(W/'capture/fixed'/p.name)
        actual=live['records']['E12']
        assert v['pick']==actual['pick'] and v['proof']==actual['stage'],k
        if v['common']['c']!=oldv['c']:changes.append(k)
        prior['scores']['E12']=v['common'];prior['trials']=v['trials']
        fixes[k]=prior;errors.append(v['error'])
    assert len(fixes)==96 and set(changes)=={t[0]for t in read(W/'scope.json')['diffs']}
    save(W/'review/realignment.json',dict(changed=changes,error=max(errors),n=len(fixes),same_picks=len(fixes),version=digest(W/'scope.json')))
    print('realigned',len(fixes),changes,max(errors),flush=True)
    def load(path):
        if path.parent==W/'aligned':return fixes[path.stem]
        if path.parent==W/'capture/fixed':
            x=read(path)
            x['trials']=fixes[path.stem]['trials']
            return x
        return read(path)
    fixed12.read=load
    fixed12.compare('fixed')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
