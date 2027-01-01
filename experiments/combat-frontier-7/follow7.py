"""Outcome-enriched loss audit. A single different native action followed by
the same Fast, preserving exactly the same publicly visible history. Never a policy."""
from hub7 import *
from truth7 import lens
import pairs7
from math import sqrt
def extract(a,b):
    ta=lens(a)[0];tb=lens(b)[0]
    for j,(x,y)in enumerate(zip(ta,tb)):
        if x!=y:
            return j,ta[:j],[[x],[y]]
    assert ta==tb and lens(a)[1:]==lens(b)[1:]
    return None
def choose(limit='24'):
    locked=checkpins('FROZEN')
    assert all((H/'matches'/name/'order.json').is_file()for name in locked['rounds']+locked['moreRuns'])
    label=locked['rounds'][0]
    cases=[]
    for r,b in panel('locked'):
        name=r['id'];hard=r['cell'][1:]in ('Boss','Elite')
        observed={m:get(W/label/m/(name+'.gz'))for m in ('P','T','Fast','Plan','Uniform')}
        for k,(a,z)in enumerate([('P','Fast'),('T','Plan'),('Fast','Plan'),('Uniform','Plan')]):
            if k and not hard:continue
            left=observed[a];right=observed[z]
            base=lens(left)[1];new=lens(right)[1];change=new-base
            if change==0:continue
            if k<2 and not (base>0 and new==0):continue
            decision=extract(left,right)
            assert decision is not None
            j,tape,choices=decision
            key=sig([name,tape,choices])
            tier=k if k<2 else k+(change>0)*2
            cases.append(dict(id=name,cell=r['cell'],donor=r['donor'],j=j,prefix=tape,words=choices,
                 key=key,scope='postcheck',tier=tier,realized=change,tags=[a,z]))
    ranked=sorted(cases,key=lambda r:(r['tier'],-abs(r['realized']),r['id']))
    rows=[];seen=set()
    for r in ranked:
        if r['key']in seen:continue
        seen.add(r['key'])
        if len(rows)<min(24,int(limit)):rows.append(dict(r,index=len(rows)))
    assert rows
    print('loss audit',len(rows),Counter(x['tier']for x in rows),flush=True)
    log(H/'postPairs.json',dict(rows=rows,group='locked',all=ranked,spec=digest(D/'FROZEN.json')))
def run(part='0',parts='1'):
    batch=[r for r,_,_ in pairs7.load('postPairs')]
    if int(part)>=len(batch):return
    pairs7.batch('postPrice','cold7','postPairs','Fast',57,48,part,parts)
def verify():
    import depth7
    depth7.check('postPrice','postPairs')
    post=get(H/'postPairs.json')
    plan=checkpins('FROZEN')
    rows=[]
    for r in post['rows']:
        i=r['index']
        data=get(W/'postPrice'/f'{i:04}.gz')
        assert data['o']==r and data['mode']=='Fast'and data['cfg']==[plan['versions']['Fast'],57]
        trials=data['samples']
        assert len(trials)==48
        name=r['id'];a,z=r['tags']
        def read1(m):
            val=get(W/plan['rounds'][0]/m/(name+'.gz'))
            ref=next(t for t in read('FIGHT_'+m)if t['id']==name)
            tape,hp,won,_=lens(val)
            proof=get(W/plan['review']/ref['proof']/(name+'.gz'))
            assert tape==proof['native']['tape']and hp==int(ref['hp'])
            return val,proof['frames'][r['j']]
        first,x=read1(a);second,y=read1(z)
        assert x['board']==y['board']and x['detail']==y['detail']
        assert extract(first,second)==(r['j'],r['prefix'],r['words'])
        diff=[b['hp']-a0['hp']for a0,b in trials]
        se=st.stdev(diff)/sqrt(len(diff))
        mean=st.fmean(diff)
        rows.append(dict(id=name,cell=r['cell'],baseline=a,arm=z,index=i,step=r['j'],turn=x['board']['turn'],
           old=x['menu'][r['words'][0][0]],new=y['menu'][r['words'][1][0]],delta=r['realized'],
           gap=mean,stderr=se,win=st.fmean(int(b['win'])-int(a0['win'])for a0,b in trials),
           n=len(diff),negative=int(mean< -1.96*se-1e-6),positive=int(mean>1.96*se+1e-6),
           seconds=data['elapsed']*1.e-9))
    table('FIRST_ACTION',rows)
    print(len(rows),'separated',sum(t['positive']for t in rows),sum(t['negative']for t in rows))
if __name__=='__main__':dict(choose=choose,run=run,verify=verify)[sys.argv[1]](*sys.argv[2:])
