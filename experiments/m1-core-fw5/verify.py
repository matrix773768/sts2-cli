from pilot import *
def verify():
    start=time.monotonic()
    model,_,_=init(SOURCE)
    runner=Runner(ENGINE,WORK/'density',4)
    model.export(runner.weights)
    parts={}
    for task in ('A','C'):
        rows=[];tic=time.monotonic()
        for off in range(0,4096,128):
            batch,_=runner.collect(runjobs(84800000+off,128,'stochastic',task))
            rows.extend(batch)
        parts[task]=dict(**summarize(rows),wall_s=time.monotonic()-tic)
        for r in rows:
            expected=np.zeros(4)
            for _,_,b,_,_,_,_,_,won,d,t in r['fights']:
                if b:
                    score=1 if won else .8*d*d+.15*d*(1-math.exp(-t/4))
                    expected[b-1]+=[.1,.3,.5,1][b-1]*score
            assert np.allclose(expected,r['components'][1:],atol=2e-7)
            assert r['boss_pass']==list(range(1,1+len(r['boss_pass'])))
            assert ('Victory'==r['status'])==(4 in r['boss_pass'])
        save_gz(HERE/f'density-{task}.gz',[{'seed':r['seed'],'boss_seen':r['boss_seen'],'boss_pass':r['boss_pass'],'status':r['status'],'components':r['components']} for r in rows])
        write(HERE/'density.json',parts)
    state=next(iter(runner.collect(runjobs(85400000,4,'sample'),True)[1]))
    copy=state.copy();copy[3]=1
    logits,values=model([state,copy])
    assert torch.equal(logits[0],logits[1]) and values[0]==values[1]
    assert parts['C']['outside']/parts['C']['valid']>parts['A']['outside']/parts['A']['valid']
    assert all(c/parts['C']['valid']>a/parts['A']['valid'] for a,c in zip(parts['A']['boss_steps'],parts['C']['boss_steps']))
    write(HERE/'frozen.json',dict(engine=digest(ENGINE),source=digest(SOURCE),weights=digest(runner.weights),parent_update=5440,parent_total=22790325,
        game='v0.113.0 solo Ironclad Standard A10',loss=[6,15,30],jitter=[.7,1.3],boss=[.1,.3,.5,1],floor=.0005,
        new_runs_per_window=10,arm_B_real=1,minutes_per_arm=30,checkpoint_steps=700000,
        gamma=1,atomic_lambda=.97,outside_lambda=.97,lr=.002,ppo_epochs=2,minibatch=384,entropy=.006,clip=.2,grad_clip=.7,group_weights=[1,1],
        actors_share_logits=True,optimizer='copy real critic row and Adam moments to simplified; preserve other parameters and Adam state in both arms',
        seeds=dict(train=86000000,dev=84700000,confirm_greedy=84300000,confirm_sample=84400000),validation_seconds=time.monotonic()-start))
if __name__=='__main__':verify()
