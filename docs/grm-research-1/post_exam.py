"""Post-reveal read-only diagnostics. Never generates a candidate or adapts it."""
from statistics_exam import *
import cpu
def verified(live):
    h,cfg=run_id(live)
    if live:assert Path('revealed.json').is_file()
    result=js('revealed.json' if live else h/'debug.json')
    z=bank(live);cases=general(z)
    proofs=js(h/'predictions.json');signed=js(h/'scores.json')['files']
    assert proofs['rows']==result['verified']
    costs=[];signal=[];final={};replay_extra=0;work_extra=0
    for arm,s,step in loops(cfg):
        for test in tests(cfg,step):
            f=code_path(h,arm,s,step,test)
            assert fh(f)==proofs['files'][f.relative_to(h).as_posix()]
            v=unpack(f)
            r=packet(h,signed,arm,s,step,test)
            m=r['m']
            assert len(m)==len(v['code'])
            costs.append(dict(arm=arm,seed=s,step=step,job=test,logical=len(m),controllers=v['physical'][0],branches=v['physical'][1],elapsed=v['elapsed'],adapt_s=v['setup'],updates=v['meter']['steps'],exposures=v['meter']['presentations'],labels=v['meter']['labels'],tokens=sum(map(len,v['code'])),executed=m[:,2].sum(),reads=m[:,3].sum(),cells=m[:,4].sum(),work=m[:,5].sum(),looks=m[:,7].sum(),invalid=(m[:,1]!=0).sum()))
            if test!='general' or step!=cfg['steps'][-1]:continue
            final[arm,s]=r['hit']
            for split in [0,2]:
                k=Counter()
                for i,(tag,j,q,w,y)in enumerate(cases):
                    if q.r!=5 or not tag.startswith('four|')or j%4!=split:continue
                    _,j1,q1,w1,y1=cases[i+1]
                    assert j1==j+1 and q==q1 and w[:3]+w[4:]==w1[:3]+w1[4:]and w[3]!=w1[3]
                    assert (y!=y1)==(split==0)
                    a,b=v['code'][i:i+2]
                    look=a[:1]==[LOOK]and b[:1]==[LOOK]
                    assert look or a==b
                    # Apply the opposite action transcript without consulting the trained controller.
                    left0=cpu.run(a,w1);right0=cpu.run(b,w)
                    hit=bool(r['hit'][i:i+2].all())
                    swapped=left0[:2]==(y1,0) and right0[:2]==(y,0)
                    k.update(total=1,observed=int(look),different=int(a!=b),original=int(hit),exchanged=int(swapped),lost=int(hit and not swapped),rescued=int(swapped and not hit))
                    work_extra+=left0.work+right0.work;replay_extra+=2
                assert k['total']>0
                signal.append(dict(arm=arm,seed=s,question='different'if split==0 else'same',**k))
        safety()
    write=make_writer(live)
    write('exam-inference',costs);write('exam-signal',signal)
    core=np.array([tag.startswith(('early|','late|'))for tag,j,q,w,y in cases])
    stats=[]
    for arm in cfg['arms']:
        for s in cfg['seeds']:
            p=final[arm,s][core];q=final['flat',s][core]
            stats.append(dict(arm=arm,seed=s,correct=int(p.sum()),compared=int(q.sum()),n=len(p),new=int((p&~q).sum()),lost=int((q&~p).sum())))
        full=[v for v in stats if v['arm']==arm]
        assert abs(result['arms'][arm]['core']-100*sum(v['correct']for v in full)/sum(v['n']for v in full))<1e-7
    write('exam-recount',stats)
    examples=[]
    def record(s,i,reason):
        tag,j,q,w,y=cases[i]
        evidence=[]
        for a in cfg['arms']:
            action=unpack(code_path(h,a,s,cfg['steps'][-1]))['code'][i]
            trace=[]
            result=cpu.run(action,w,trail=trace)
            assert int(result.status==0 and result.answer==y)==int(final[a,s][i])
            evidence.append(dict(arm=a,action=action,program=words(action),meter=result._asdict(),trace=trace))
        examples.append(dict(selection=reason,group=tag,serial=j,seed=s,question=q._asdict(),world=w,truth=y,evidence=evidence))
    # Examples are illustrative, chosen according to observed failure type after scoring.
    for reason in ('solved','missed','branch'):
        found=False
        for s in cfg['seeds']:
            for i,(k,j,q,w,y)in enumerate(cases):
                if not core[i]or y==EMPTY or (reason=='branch'and q.r!=5):continue
                ok=final['bind',s][i]
                if reason=='missed' and final['bind96',s][i]:continue
                if reason=='solved' and (not ok or final['flat',s][i]):continue
                if reason=='branch' and not ok:continue
                record(s,i,reason)
                found=True;break
            if found:break
    assert sum(c['logical']for c in costs)==result['verified']
    cold0=js(h/'cold.json')
    note=dict(extra_counterfactual=replay_extra,counterfactual_work=work_extra,example_replays=len(examples)*len(cfg['arms']),cases=examples,cold=cold0['rows'],cold_files=len(cold0['files']))
    print(put('exam-examples.json'if live else h/'examples.json',note),replay_extra,len(examples))
if __name__=='__main__':
    assert sys.argv[1]in ('dress','live')
    with job('post-exam-'+sys.argv[1]):verified(sys.argv[1]=='live')
