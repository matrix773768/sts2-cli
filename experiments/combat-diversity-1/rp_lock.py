"""One lock for A and B. No outcome-dependent stopping or target substitution."""
from rp_freeze import *
def main():
    safe();design=read(Z/'design.json');f=load(design['maps'])
    assert design['sampler']==sha(D1/'rp_freeze.py')
    pilot=read(Z/'pilot/worlds.json');proof=read(Z/'fixtures.json')
    assert pilot['counts']=={'FULL':96} and len(proof['selected'])==96
    jobs=list((Z/'tasks').glob('rp_fight*/jobs/*.json'))
    pilot_job=read(jobs[0])
    assert pilot_job['exit']==0
    # Startup is paid once. Include drain/readback and observed pilot incremental time.
    dt=pilot['times'];t=(dt['96']-dt['6'])/90;warm=(pilot['wall']-dt['96'])/96
    init=pilot_job['stop']-pilot_job['start']-90*t
    margin=design['margin'];remaining=(STOP-now()).total_seconds()
    avail=free()-107000000000;per=pilot['size']/96
    choices=[];selected=None
    for n in design['scales']:
        for m in (64,32):
            count=n*6+m*4
            # Extra native proof and statistics budget, in addition to the 15-minute closeout.
            review=120+count*max(proof['seconds']/96/3,0.038)
            seconds=margin*(init+count*(t+warm))+review
            size=margin*count*(per+30000)+300000000
            choices.append(dict(n=n,m=m,wall=seconds,bytes=size,review=review))
            if seconds<=remaining and size<avail and selected is None:selected=n,m
    assert selected
    n,m=selected;A=sequence(f,n,'main');assign={p['unit']:p for p in A}
    plan={};extra=[];reuse=Counter()
    for key,candidates in f['B'].items():
        arm,tag=key.split('-');ids=[]
        for uid in candidates[:m]:
            x=assignment(arm,uid,f,'main');k=x['unit'];ids.append(k)
            if k in assign:
                assert assign[k]==x;reuse[key]+=1
            else:assign[k]=x;extra.append(x)
        plan[key]=ids
    # Deterministic insertion of B into a round-robin A queue.
    extra.sort(key=lambda x:digest('extra-order',x['unit']))
    seq=[];index=0
    for j,p in enumerate(A):
        seq.append(p)
        while index<len(extra) and (index+1)*len(A)<=(j+1)*len(extra):
            seq.append(extra[index]);index+=1
    assert len(seq)==len(assign)==len(A)+len(extra)
    assert not (set(assign)&{t['unit'] for t in design['pilot']})
    ref=stable(Z/'schedule.json.gz',seq)
    rec=dict(n=n,m=m,B=plan,A=[x['unit'] for x in A],added=len(extra),reuse=reuse,
        dispatch=ref,design=pin(Z/'design.json'),pilot=pin(Z/'pilot/worlds.json'),fixture=pin(Z/'fixtures.json'),
        locked=now().isoformat(),available_s=remaining,spare=avail,ladder=choices,
        pilot_job=pin(jobs[0]),startup=init,per=t,read_and_drain=warm,bytes_per=per,margin=margin,
        programs={p.name:sha(p) for p in [D1/'rp_fight.py',D1/'entrance.py',D1/'rp_lock.py']},
        binaries={p.name:pin(p) for p in sorted((Z/'build').glob('*.json'))})
    receipt=put(Z/'lock.json',rec)
    emit('lock.json',dict(lock=receipt,**{k:v for k,v in rec.items() if k!='A'}))
    print(selected,len(extra),reuse,choices[:2],remaining,avail,flush=True)
if __name__=='__main__':main()
