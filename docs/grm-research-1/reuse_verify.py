"""Independent scoring from program trees, deterministic gate and checkpoint reload, policy selections."""
from lab import *
from numeric_search import interp
from inverse_domain import assemble,count
import reuse_design as e
def audit(cold):
    config=e.check()
    record=js('reuse-account.json')
    assert record['pred']==fh(e.U/'predicted.json')
    for k,h in record['report'].items():assert fh('tables/reuse-'+k+'.csv')==h
    cases,idx,x,y=e.produce()
    answers=get_np(e.U/'scoring.npz');observed=get_np(e.U/'questions.npz')
    assert raw(cases)==raw(js(e.U/'layout.json'))
    assert np.array_equal(x,answers['x'])and np.array_equal(y,answers['y'])and np.array_equal(idx,answers['pos'])
    assert np.array_equal(x[:,:,:16],observed['x'])and np.array_equal(y[:,:16],observed['y'])
    assert len(cases)==2256
    recon={};submits=0;coldrows=0;inputs=0
    files=js(e.U/'predicted.json')['completed']
    for key,submitted in files.items():
        seed=int(key);t=e.U/key
        assert fh(t/'sent.json')==submitted
        ticket=js(t/'sent.json');basic=e.f.Y/f'wide-{seed}'
        assert ticket['base']==fh(D/f'inverse-fit/extend/{seed}/32768.pt')==config['parents'][key]
        assert ticket['updated']==fh(basic/'4096.pt')and ticket['slow']==fh(t/'slow/4096.pt')
        for step in range(0,4097,256):
            r=js(t/f'slow/{step}.json')
            assert fh(t/f'slow/{step}.pt')==r['sha']
            if (basic/f'{step}.json').exists():assert r['rng']==js(basic/f'{step}.json')['rng']
        assert ticket['gate']==fh(t/'tuned.json')
        from reuse_fit import compute,seed_all,evidence,restore
        gas=js(t/'tuned.json')
        if cold:
            seed_all(seed+22278)
            vals,digest=evidence(seed,restore(seed,'old'),restore(seed,'new'))
            assert gas['checksum']==digest and np.array_equal(vals.numpy(),get_np(t/'gate-input.npz')['evidence'])
            inputs+=len(vals)
        guess={};basevals={};size={}
        for k,h in ticket['pred'].items():
            assert fh(t/(k+'.json'))==h
            assert fh(t/(k+'.npz'))==js(t/(k+'.json'))['digest']
            out=get_np(t/(k+'.npz'))
            trees=[assemble(path)for path in out['path']]
            v=np.stack([interp(tree,row.astype(np.int64))for tree,row in zip(trees,x)])
            assert np.array_equal(out['fit'],(v[:,:16]==y[:,:16]).all(1))
            guess[k]=v;basevals[k]=list(out['fit']);size[k]=[count(tree)for tree in trees]
            submits+=len(v)
            if cold and k in ('soft','slow4','equal'):
                back,_=compute(seed,k,observed['x'],observed['y'])
                for j in back:assert np.array_equal(out[j],back[j]),(seed,k,j)
                coldrows+=len(v)
        for r in ['rescue','shortest']:
            z=[]
            for j,v in enumerate(basevals['new4']):
                choose=v and (not basevals['old4'][j]or (r=='shortest' and size['new4'][j]<size['old4'][j]))
                z.append(guess['new4' if choose else 'old4'][j])
            guess[r]=np.stack(z)
        a={k:(v[:,16:]==y[:,16:]).all(1)for k,v in guess.items()}
        a['hindsight']=np.logical_or(a['old4'],a['new4'])
        recon[key]=a
        safety()
        print(now(),seed,'verified',submits,coldrows,inputs,flush=True)
    mask=defaultdict(list);structure=defaultdict(list)
    for j,(_,k,g,_)in enumerate(cases):
        mask[k].append(j);structure[k,g].append(j)
    for r in readtab('reuse-structure'):
        val=recon[r['seed']][r['name']][structure[r['topic'],int(r['form'])]]
        assert int(r['n'])==len(val)and int(r['correct'])==sum(val)
    for r in readtab('reuse-summary'):
        val=recon[r['seed']][r['name']][mask[r['topic']]]
        assert int(r['n'])==len(val)and int(r['correct'])==sum(val)
    for r in readtab('reuse-transition'):
        d=recon[r['seed']];i=mask[r['group']]
        a,b=d[r['first']][i],d[r['second']][i]
        assert int(r['gained'])==sum(a&~b)and int(r['lost'])==sum(~a&b)
        assert int(r['kept'])==sum(a&b)and int(r['neither'])==sum(~a&~b)
    for r in readtab('reuse-pairs'):
        deltas=[]
        for a in recon.values():
            deltas.append(np.mean([a[r['first']][mask[k]].mean()-a[r['second']][mask[k]].mean()for k in ['familiar','oldgap','course','fresh']]))
        assert abs(float(r['net'])-np.mean(deltas))<1e-12
    if cold:
        print(put('reuse-verified.json',dict(source=fh('reuse_verify.py'),account=fh('reuse-account.json'),seeds=list(recon),gate_examples=inputs,programs=submits,cold=coldrows,views=2*len(files)*len(cases))))
if __name__=='__main__':
    with job('reuse-verify'):audit('cold'in sys.argv)
