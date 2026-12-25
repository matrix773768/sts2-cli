"""Replay at a single real decision. Execute the public trigger in real time, before
reading the comparison or any evaluation records. Stay on a declared C / reveal boundary.
Per-run Windows Job billing; externally charged deep policy spans include the side process.
"""
from nchance import *
import deeper,wide_gate
from statistics import fmean
def strategy(a,b,tape):
    # Inputs on the search channel are a single real search response, physical entry and history.
    # Deliberately no W or P reference choice, old matrix, or future trajectory is available.
    z=head(a);s=z['submission'];q=s['committed']
    first=q if q else [s['lead']]
    if not q:return first,'no-C',None
    goal=next(o['end']for o in z['options']if o['actions']==q)
    if goal.get('terminal'):return first,'no-C',None
    if any(o['end'].get('terminal')and o['end']['hp']>0 for o in z['options']):return first,'win',None
    alt=next(([y['reveal_action']]for y in z.get('prefixes',[])if y.get('event')=='unknown_draw'
              and not y['prefix'] and y['binding']['kind']=='card'),None)
    if alt is None:return first,'no-draw',None
    assert first[0]!=alt[0]
    lab.pc=dict(P);deepnative.primed()
    panel=s['public'];obs=[panel[t]for t in ('board','legal','masked')]
    ref=sig(['night/D2/public/v1',f"{b['act']}.{b['room']}",b['enc'],tape,panel])
    ix=(1<<32)+int(sig(['night/D2/quotes/v1',ref])[:15],16)
    arm=[q,alt];mark=[sig(goal),None]
    data=[]
    # Always run original C first, independent of the order used in the pilot.
    for h in range(2):
        pair=[deeper.one(b,tape,obs,ix,ref,h,k,seq,mark[k])for k,seq in enumerate(arm)]
        data.append(pair)
    possible=all(z.get('score')for duo in data for z in duo)
    change=possible and fmean(y['score'][1]-x['score'][1]for x,y in data)>1
    return alt if change else q,'go',dict(out=data,changed=bool(change),ref=ref)
def audit(port):
    # Price excludes this digest-only readback. All new boards and actions are
    # compared against a separately verified deterministic physical tape.
    if port is None:return None
    records=[]
    for left,right in port['out']:
        for v in (left,right):records.append(sig([v.get(k)for k in ('key','status','tape','cs','leaves','info','hp','after','score')]))
    return [port['ref'],port['changed'],records]
def repeat(job):
    i,row=job
    b,tape=restore(row);assert tape is not None
    sequence=['W',wide_gate.HEAD]if i%2==0 else [wide_gate.HEAD,'W']
    measures=[];equal=None;match={};price={};policy={};wall={};cost=0;extra=0;diagnostic=None
    for a in sequence:
        opts=dict(policy_config(a),nticks=True)
        if tape:opts['tx_force']=tape
        begin=clock();tick=deeper.cpu()
        output=cut(b,opts)
        if a=='W':
            sub=head(output)['submission']
            answer=sub['committed'] or [sub['lead']]
        else:
            t0=deeper.cpu();wall0=clock()
            answer,label,extra_plan=strategy(output,b,tape)
            cost=deeper.cpu()-t0;extra=clock()-wall0
        price[a]=deeper.cpu()-tick
        wall[a]=clock()-begin
        if a!='W':diagnostic=audit(extra_plan)
        policy[a]=output['policy_ns']
        match[a]=answer
        sc=essentials(compact(output))
        assert equal is None or sc==equal
        equal=sc
    return dict(i=i,master=row['master'],cell=row['cell'],order=sequence[0],paid=policy,worker=price,wall=wall,extra_cpu=cost,
       extra_wall=extra,actions=match,label=label,verified=diagnostic,raw=equal)
policy_config=policy
def execute(label='refee',slots='11'):
    q=wide_gate.locked();guard(2e9)
    assert label.isalnum()and 1<=int(slots)<=12
    src=T/'roots'/q['data'];roster=read(src/'roster.gz')
    assert len(roster)==q['count']==4096 and q['primary']==2
    assert read(src/'lock.json')['roster']==fh(src/'roster.gz')
    folder=wide_gate.YARD/label
    prepare(folder,'n12','paid two-sample deepening from raw fast W proposal, no extra fights')
    packet=put(folder/'price.json',dict(grade='independent replay, live single-decision pricing only',
         controls=fh(wide_gate.YARD/'registered-wide.json'),roster=fh(src/'roster.gz'),code=fh(Path(__file__)),
         w=policy('W'),arm=policy(wide_gate.HEAD),workers=int(slots)))
    out,bill=parallel(folder,int(slots),0,deeper.setup,repeat,list(enumerate(roster)),850)
    print(put(folder/'actual.gz',dict(data=sorted(out,key=lambda r:r['i']),bill=bill,stamp=packet)),
          len(out),Counter(x['label']for x in out),bill)
