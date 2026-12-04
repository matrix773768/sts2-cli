"""Policy parity, reveal/no-reveal gates, cost measurement, and historical Wrigglers."""

import sys
import time
from collections import Counter
from statistics import mean

import numpy as np
import torch

from contract import ASSET, OUT, RAW, REPO, bindings, freeze_file, read, sha, write
from h_runtime import Runtime, check_real, chunks, p, parallel, roots, salt, search_cost
from night_host import cpu
from reveal_data import corpus_receipt
from reveal_net import Predictor, RevealNet


def gate():
    pilot=read(OUT/'r-pilot-noise.json')['pilot']
    work=corpus_receipt(pilot,compact=True)
    rn=Predictor(RevealNet())
    rt=Runtime(r_model=rn,r_threshold=float('inf'))
    jobs=[r['job'] for r in work[:24]]
    proof=[]
    roots_ready=[r['job'] for r in work if len(r['root']['bag'])>=2][:24]
    src=jobs+roots_ready
    for block in chunks(src,8):
        a=rt.run('A',block,collect=True)
        before=rt.run('R',block,collect=True)
        for q,x,y in zip(block,a,before,strict=True):
            mx,=x['search_log'];my,=y['search_log']
            assert all(mx[k]==my[k] for k in ('options','stats','has_reference','prefixes'))
            assert x['rows'][0]['native']==y['rows'][0]['native']
            proof.append(dict(world=q['seed'],step=len(q['prefix']),choices=len(mx['options'])))
    perturbed=[]
    for block in chunks(roots_ready,6):
        worlds=rt.run('R',[dict(q,private_challenge=mode) for q in block for mode in ('base','order','rng')],collect=True)
        for i,q in enumerate(block):
            row=worlds[3*i:3*i+3]
            menus=[w['search_log'][0] for w in row]
            original=menus[0]['night_score']
            assert all(m['night_score']['query']==original['query'] and m['night_score']['predictions']==original['predictions']
                       for m in menus)
            assert len({w['rows'][0]['native'] for w in row})==1
            perturbed.append(dict(world=q['seed'],step=len(q['prefix']),query=original['query']))
    assert perturbed
    chosen=[dict(q,one_step=False,detail=False) for q in jobs[:12]]
    rt.threshold=-1.
    raw=rt.run('R',chosen)
    final=rt.audit(chosen,raw)
    counts=Counter()
    for a,b in zip(raw,final,strict=True):
        check_real(a,b)
        counts.update(search_cost(a))
    assert counts['reveals']>=len(chosen)
    dest=RAW/'h0-native-gate.json.gz'
    write(dest,dict(parity=proof,perturbations=perturbed,executed=raw))
    return freeze_file('h0-gate.json',dict(parity=len(proof),hidden=len(perturbed),forced_policy_battles=len(chosen),
         native_reveal_count=counts['reveals'],true_replanning=any(
             'revealed' in m and i+1<len(w['search_log']) and w['search_log'][i+1]['step']==m['step']+1
             for w in raw for i,m in enumerate(w['search_log'])),receipt=bindings(dest),counts=dict(counts)))


def historical():
    rt=Runtime()
    past=REPO/'experiments/m1-rep-12f'
    old=read(past/'protocol.json')['historical_source']
    rows=[r for r in read(ASSET/old['path']) if r['turn']==4]
    first=next(x for x in read(REPO/'experiments/m1-rep-10a1/fight-entries.json') if x['floor']==7)
    assert len(rows)==4 and all(r['prefix']==rows[0]['prefix'] for r in rows)
    shared=rows[0]['physical'][:1]
    assert all(m['physical'][:1]==shared and m['plan'][0][0]=='Peck' for m in rows)
    q=p.full(first['seed'],task='C',pct=0,act=1,floor=7,room=first['room'],enc=first['enc'],boss=0,
             open=True,measure_prefix=True,prefix=rows[0]['prefix']+shared)
    r=[]
    for arm in ('pairU','pairA','pairO64'):
        requests=[]
        for i in range(8):
            for m in rows:
                requests.append(dict(q,force=m['physical'][len(shared):],paired_sample=salt('wriggler',i)))
        outcomes=rt.run(arm,requests)
        audits=rt.audit(requests,outcomes,paired=True)
        for i,(w,a) in enumerate(zip(outcomes,audits,strict=True)):
            f,=w['settled'];m=rows[i%4]
            assert [len(m['physical'])-len(shared)-1,m['board']] in f['cs']
            assert a['status']=='verified' and all(a[k]==f[k] for k in ('hp','win','potions','cs'))
            r.append(dict(policy=arm,sample=i//4,target=m['plan'][1][1],hp=f['hp'],win=f['win'],potions=f['potions'],
                          route=m['physical'],actions=[x[1] for x in f['actions']]))
    path=RAW/'historical-wrigglers.json.gz'
    write(path,r)
    summary={}
    for a in ('pairU','pairA','pairO64'):
        summary[a]={target:dict(hp=mean(x['hp'] for x in r if x['policy']==a and x['target']==target),
                           deaths=sum(not x['win'] for x in r if x['policy']==a and x['target']==target))
                    for target in {x['target'] for x in r}}
    return freeze_file('h0-wrigglers.json',dict(seed=first['seed'],source=old,samples=8,summary=summary,raw=bindings(path),
                       root='after common Peck and its actual Wriggler reveal',role='historical diagnostic only'))


def benchmark():
    batch=roots('h0',32)
    rt=Runtime()
    clocks={}
    definitions={}
    for arm in ('A','O64','O96'):
        def work(rows):
            js=[q for q,_ in rows]
            t=time.perf_counter()
            played=rt.run(arm,js)
            s=time.perf_counter()
            proof=rt.audit(js,played)
            x=time.perf_counter()
            fights=[check_real(a,b) for a,b in zip(played,proof,strict=True)]
            return dict(run=s-t,audit=x-s,cost=dict(sum((search_cost(w) for w in played),Counter())),
                        hp=[f['hp'] for f in fights])
        now=time.perf_counter();c=cpu()
        records=parallel(work,chunks(batch,8),12)
        clocks[arm]=dict(cpu=cpu()-c,wall=time.perf_counter()-now,battles=len(batch),
                         play_worker_s=sum(r['run'] for r in records),audit_worker_s=sum(r['audit'] for r in records))
        definitions[arm]=records
    # These requests use the pinned collector's explicit pre-inference timing entry.
    timing=[]
    for qs in chunks([q for q,_ in batch][:64],16):
        raw=p.sim([dict(q,audit_root=True,measure_prefix=True) for q in qs],ASSET/rt.assets['greedy']['path'])
        timing.extend(x['replay_us'] for x in raw if 'replay_us' in x)
    file=RAW/'h0-cost-batches.json.gz';write(file,definitions)
    return freeze_file('h0-costs.json',dict(clocks=clocks,native_restore_samples=len(timing),
         replay_us_mean=mean(timing) if timing else None,raw=bindings(file)))


def review_inputs():
    rt=Runtime()
    past=REPO/'experiments/m1-rep-12b-night'
    old_files=('g1-experience-totals.json','g1-producer.json','model-index.json',
               'v1-main-curve.json','fixed-data-extension-contract.json','generation-one-choice.json')
    paths={f'sts2:{(past/name).relative_to(REPO).as_posix()}':sha(past/name) for name in old_files}
    previous=read(past/old_files[0])
    assert previous['policy']['key']=='P'
    curve=read(past/'v1-main-curve.json')['rows']
    old_summary=dict(teacher=previous['policy'],train=previous['splits']['train']['counts'],
                     steps=[r['step'] for r in curve],dev_rmse=[r['dev']['rmse'] for r in curve],digests=paths)

    pilot=corpus_receipt(read(OUT/'r-pilot-noise.json')['pilot'],compact=True)
    menus=[entry['night_score']['query'] for result in rt.run('A',[r['job'] for r in pilot[:12]],collect=True)
           for entry in result['search_log'] if 'night_score' in entry]
    assert menus
    values=rt.base
    marks=[]
    entered=[]
    def begin(_model,_args):
        entered.append((time.perf_counter_ns(),time.thread_time_ns()))
    def done(_model,_args,_result):
        start,thread=entered.pop()
        marks.append((time.perf_counter_ns()-start,time.thread_time_ns()-thread))
    handle=values.model.register_forward_pre_hook(begin)
    end=values.model.register_forward_hook(done)
    results=[]
    try:
        for q in menus:
            block=[candidate['end'] for candidate in q['c_menu']]
            assert values.values(block,q['deck'])==values.values(block,q['deck'])
        marks.clear()
        for _ in range(8):
            for q in menus:
                block=[candidate['end'] for candidate in q['c_menu']]
                start=time.perf_counter_ns();thread=time.thread_time_ns();index=len(marks)
                values.values(block,q['deck'])
                wall=time.perf_counter_ns()-start;used=time.thread_time_ns()-thread
                fw,fc=marks[index] if len(marks)>index else (0,0)
                results.append(dict(candidates=len(block),nonterminal=sum(not x.get('terminal') for x in block),
                                    scoring_wall_ns=wall,scoring_thread_cpu_ns=used,
                                    forward_wall_ns=fw,forward_thread_cpu_ns=fc,
                                    nonforward_wall_ns=wall-fw,nonforward_thread_cpu_ns=used-fc))
    finally:
        handle.remove();end.remove()
    assert any(r['nonterminal'] for r in results)
    path=RAW/'h0-encoding-cost.json.gz';write(path,results)
    return freeze_file('h0-inputs.json',dict(historical=old_summary,hot_score=dict(sum((Counter(r) for r in results),Counter())),
                       hot_batches=len(results),distinct_menus=len(menus),raw=bindings(path)))


@torch.inference_mode()
def encoders():
    from fv_learning import pad_lists
    from fv_model import card_table
    from reveal_fit import infer, load_predictor, receipt
    from reveal_net import encode
    from value_fit import EncodedInventory

    r_weights=read(OUT/'r-fit-1024.json')['selected']['weight']
    unroll=corpus_receipt(receipt('r_dev',224),compact=True)[:24]
    chosen=load_predictor(r_weights)
    group=infer(chosen.model,encode(unroll)).tolist()
    sequential=[]
    for r in unroll:
        query=dict(root=r['root'],deck=r['deck'],c_menu=[r['reference']],random=r['chosen'])
        sequential.extend(chosen(query,0,r['reference_value'])[0])
    r_error=max(abs(a-b) for a,b in zip(group,sequential,strict=True))
    assert r_error<1e-4
    rt=Runtime(r_model=chosen,r_threshold=float('inf'))
    noisy=[r['job'] for r in unroll if len(r['root']['bag'])>=2][:12]
    checked=rt.run('R',[dict(q,private_challenge=mode) for q in noisy for mode in ('base','order','rng')],collect=True)
    for batch in chunks(checked,3):
        protos=[row['search_log'][0]['night_score'] for row in batch]
        assert all(x['query']==protos[0]['query'] and x['predictions']==protos[0]['predictions'] for x in protos)

    v_weights=read(OUT/'v-fit-16384.json')['best']['weight']
    v_dev=read(OUT/'v-v_dev-1024.json')
    value=Runtime(value_pin=v_weights).base
    rows=[];v_error=0.;v_num=0
    for item in v_dev['files'][:6]:
        for world in read(ASSET/item['data']['path']):
            table=card_table(world['cards'])
            for fight in world['settled'][:1]:
                inv=EncodedInventory()
                def expand(board):
                    out=dict(board)
                    for z in ('hand','play','discard','exhaust','top','bottom'):
                        out[z]=[world['cards'][i] for i in board[z]]
                    out['bag']=[(world['cards'][i],n) for i,n in board['bag']]
                    return out
                original=[b for _,b in fight['cs']][:5]
                if not original:continue
                features=[inv.board(b,fight['deck'],table) for b in original]
                tens=torch.tensor(inv.table,dtype=torch.float32)
                train=value.model(tens,torch.from_numpy(pad_lists(features)),1+int(tens[:,0].max())).tolist()
                menu=[expand(b) for b in original]+[dict(terminal=True,hp=fight['hp'])]
                public_deck=[world['cards'][i] for i in fight['deck']]
                deployed=value.values(menu,public_deck)
                assert deployed[-1]==fight['hp']
                diffs=[abs(x-b['hp']+y) for b,x,y in zip(original,deployed[:-1],train,strict=True)]
                v_error=max(v_error,max(diffs));v_num+=len(diffs)
                rows.append(dict(world=world['world'],fight=fight['enc'],model_diffs=diffs,terminal=float(deployed[-1])))
    assert v_num>40 and v_error<1e-4
    raw=RAW/'h0-encoder-parity.json.gz';write(raw,rows)
    return freeze_file('h0-encoder-parity.json',dict(r_examples=len(group),r_hidden_triplets=len(noisy),r_max_hp_error=r_error,
        v_examples=v_num,v_terminal=len(rows),v_max_hp_error=v_error,r_weight=r_weights,v_weight=v_weights,raw=bindings(raw)))


def resume_state():
    from contract import WEIGHTS
    from reveal_fit import positions, receipt
    from reveal_net import encode
    from value_fit import arrays

    torch.set_num_threads(1)
    inputs=arrays(16384,1024)
    r=corpus_receipt(receipt('r_train',1024),compact=True)
    table,groups,features,truth,indices=encode(r)
    by_root=positions(indices,len(r))

    def continuation(path,build,sampler_name,next_batch,step,max_grad):
        expected=[]
        for _ in range(2):
            state=torch.load(path,weights_only=False,map_location='cpu')
            net=build()
            net.load_state_dict(state['model'])
            optimizer=torch.optim.AdamW(net.parameters())
            optimizer.load_state_dict(state['opt'])
            gen=np.random.default_rng()
            gen.bit_generator.state=state[sampler_name]
            sample=next_batch(gen)
            value=step(net,sample)
            optimizer.zero_grad(set_to_none=True);value.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),max_grad)
            optimizer.step()
            expected.append((state['step'],sample.tolist(),float(value.detach()),net.state_dict()))
        a,b=expected
        assert a[:3]==b[:3] and all(torch.equal(a[3][k],b[3][k]) for k in a[3])
        return dict(weight=bindings(path),restored_from=a[0],next_sample_count=len(a[1]),loss_for_check=a[2],exact=True)

    def r_step(net,items):
        ix=np.concatenate([by_root[i] for i in items])
        y=net(table,groups,*(a[ix] for a in features))
        weights=torch.tensor([1/len(by_root[i]) for i in items for _ in by_root[i]])
        squared=((y-truth[ix]).square()*weights).sum()/(64*64)
        return squared

    def v_step(net,items):
        x,y,*_=inputs['train']
        return (net(inputs['table'],x[items],inputs['groups'])-y[items]).square().mean()

    r_resume=continuation(WEIGHTS/'r-1024-latest.pt',RevealNet,'sampler',lambda gen:gen.integers(len(r),size=64),r_step,6.)
    v_resume=continuation(WEIGHTS/'v-16384-latest.pt',lambda:p.wire.Score().model,'rng',
                          lambda gen:gen.integers(len(inputs['train'][1]),size=160),v_step,10.)
    return freeze_file('h0-resume.json',dict(R=r_resume,V=v_resume,modified_official_weights=False))


def main(which):
    result={'gate':gate,'historical':historical,'cost':benchmark,'inputs':review_inputs,'encoders':encoders,
            'resume':resume_state}[which]()
    print(result,flush=True)


if __name__=='__main__':
    main(sys.argv[1])
