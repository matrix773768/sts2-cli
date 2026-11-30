"""Branch a real Cook menu, exercise early stop and check checkpoint-boundary protection offline."""
import gzip
import json
import random
import subprocess
import tempfile
from pathlib import Path
import torch
from evaluate import HERE,TMP,WORLD,MODELS,Runner,setup,job,save,save_gz,digest
from guarded_train import assess,commit_record,aliases,start_state,ENGINE


def cook():
    cases=[]
    for p in sorted(HERE.glob('confirm-*-greedy.gz')):
        for r in json.loads(gzip.decompress(p.read_bytes())):
            if any(k=='MeatCleaver' for k,_ in r['end']['relics']):
                cases.append(dict(seed=r['seed'],actions=r['actions'],option='Cook',
                    branch=['ConfirmDeckSelection','reopen','RemoveDeckCard { idx: 0 }','RemoveDeckCard { idx: 0 }']))
    casefile=TMP/'cook.json'
    casefile.write_text(json.dumps(cases))
    out=subprocess.check_output([WORLD/'fw4a-build/target/release/fw4_probe.exe',casefile])
    assert out
    proofs={}
    for line in out.splitlines():
        r=json.loads(line)
        a,b,c,d,e=r['steps']
        assert a['before']==b['after'] and a['after']==c['after']
        assert d['after']['run']['deck']==d['before']['run']['deck']
        assert not d['after']['empty_cancel']
        deck=a['before']['run']['deck'].copy()
        slots=[x['before']['targets'][x['index']] for x in (d,e)]
        assert len(set(slots))==2
        for slot in sorted(slots,reverse=True):del deck[slot]
        assert deck==e['after']['run']['deck']
        assert e['after']['run']['max_hp']==a['before']['run']['max_hp']+5
        proofs.setdefault(r['seed'],r)
    save_gz(HERE/'cook.json.gz',list(proofs.values()))
    return sorted(proofs)


def main():
    seeds=cook()
    net,runner=setup('20M')
    runs,_=runner.collect([dict(job(53000002,2,mode='greedy'),contract='watch')])
    row=runs[0]
    assert row['cycles']==4 and row['status']=='PolicyNavigationLoop'
    selection=json.loads((HERE/'selection.json').read_bytes())
    _,rescue=setup(selection['candidate'])
    wins=[r for r in json.loads(gzip.decompress((HERE/'confirm-D-greedy.gz').read_bytes())) if r['status']=='Victory']
    proofs=[]
    original=Runner(WORLD/'fw1-build/target/release/fw1.exe',TMP/'original-replay',1)
    original.weights=rescue.weights
    for w in wins:
        trace=rescue.collect([dict(w['job'],mode='trace')])[0][0]
        assert all(trace[k]==w[k] for k in ('status','actions','end','roots','masked'))
        replay=original.collect([dict(w['job'],prefix=w['actions'])])[0][0]
        assert replay['actions']==[] and replay['status']=='Victory' and replay['end']==w['end']
        proofs.append(dict(weights=digest(rescue.weights),trace=trace,original_engine=digest(original.exe),
                           replay_status=replay['status'],replay_end=replay['end']))
    save_gz(HERE/'rescue-victories.json.gz',proofs)
    # No optimizer step: serialize and reload real frozen state with a synthetic monitor ledger.
    exe=digest(ENGINE)
    cp=start_state(MODELS['20M'],exe)
    s=cp['state']
    opt=torch.optim.Adam(net.parameters())
    opt.load_state_dict(cp['optimizer'])
    rng=random.Random()
    rng.setstate(cp['random'])
    torch.set_rng_state(cp['torch'])
    initial=dict(n=96,status={'Victory':1,'Death':95},reach=[96,60,8],mean_floor=22.)
    statuses=[{'status':'Death'}]*95+[{'status':'Victory'}]
    assess(s,statuses,initial)
    assert s['best_update']==s['update'] and s['bad_evals']==0
    first=s['update']
    with tempfile.TemporaryDirectory(dir=TMP,ignore_cleanup_errors=True) as tmp:
        p=Path(tmp)
        s['milestone_update']=s['update']
        commit_record(p,s,net,opt,rng,exe,dict(dev=initial))
        best=digest(p/'best.pt')
        assert digest(p/'latest.pt')==best==digest(p/f"decisions-{s['total']}.pt")
        cp2=start_state(p/'latest.pt',exe)
        assert cp2['state']['roots']==s['roots'] and cp2['random']==rng.getstate()
        assert torch.equal(cp2['torch'],torch.get_rng_state())
        before=cp2['optimizer']['state']
        assert all(torch.equal(before[k]['exp_avg'],v['exp_avg']) for k,v in opt.state_dict()['state'].items())
        # A mild score drop leaves the best file and run intact.
        s['update']+=1
        weak={**initial,'status':{'Death':96}}
        assess(s,[{'status':'Death'}]*96,weak)
        assert s['bad_evals']==0 and s['best_update']==first
        for i in range(2):
            s['update']+=1
            assess(s,[{'status':'Truncated'}]*32+[{'status':'Death'}]*64,weak)
            assert bool(s.get('stop'))==(i==1)
        commit_record(p,s,net,opt,rng,exe,dict(dev=weak))
        aliases(p,s)
        assert digest(p/'best.pt')==best and start_state(p/'latest.pt',exe)['state']['stop']
    save('protection.json',dict(cook_natural_seeds=seeds,early_stop=dict(seed=row['seed'],actions=len(row['actions']),
        cycles=row['cycles'],status=row['status']),best_and_milestone_roundtrip=True,stable_on_mild_change=True,
        two_severe_panels_stop=True,replayed_greedy_win_seeds=[w['seed'] for w in wins],optimizer_steps=0))


if __name__=='__main__':main()
