"""Recover zero-block BodySlam evidence solely from executed tapes and logged candidates."""
from trajectory import *
from observe import paths
def setup():
    global channel,slot
    gc.disable()
    folder=Z/'work'/('slam-'+str(time.time_ns()));folder.mkdir(parents=True)
    slot=folder/'request';slot.write_bytes(b'null');os.environ['CD2_SLOT']=str(slot)
    channel=object.__new__(Pipe)
    channel.p=subprocess.Popen([str(open_pin(read(B/'paths.json')['binary']))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    Finalize(None,channel.close,exitpriority=22)
def describe(unit,step,pos,rows,logs,r,ev):
    adj=rows[step];turn=adj['turn']
    at=max((t for t in logs if t<=step),default=None)
    root=rows[at] if at!=None else None;log=logs.get(at,{})
    types=set(base()['rules']['block'][0]);providers=types&{p[0] for p in r['pairs']['block']}
    def hand(row):return {c[0] for c in row['hand']}
    early=any(hand(row)&providers for row in rows[:step+1])
    later=sorted({row['turn'] for row in rows[step+1:] if providers&hand(row)})
    future=not early and bool(later) and min(later)>turn
    auto=not any(s.startswith('manual BodySlam ') for s in ev[:pos])
    n=len(log.get('options',[]));scores=log.get('scores',[])
    eligible=[k for k,e in enumerate(log.get('options',[])) if not e['end'].get('terminal') or e['end']['hp']>0] or list(range(n))
    top=max(eligible,key=scores.__getitem__) if scores and eligible else None
    actual=log.get('ending_recovery',{}).get('executed',log.get('chosen',log.get('chance_override')))
    picked=log['options'][actual]['actions'] if actual!=None else [log.get('actor')]
    bound=(root!=None and root['turn']==turn and step-at<len(picked) and
           [z['raw'] for z in rows[at:step+1]]==picked[:step-at+1])
    good=[];prefix=[];bad=0;reveal=[];missing=0
    routes=paths(log) if log else []
    barriers=[v for v in log.get('prefixes',[]) if 'prefix' in v]
    for j,p in enumerate(root['paths'] if root else []):
        if p==None:missing+=1;continue
        if j>=n and p and p[-1][1] in providers and p[-1][0]+1==len(routes[j]):
            reveal.append([j,p[-1][1],barriers[j-n]['event']])
        for i,name,lvl,ty,armor,energy,gains in p:
            if name!='BodySlam' or not gains or armor<=0:continue
            item=dict(menu=j,index=i,block=armor,energy=energy,gains=gains,
                      supply=any(g.split()[3] in providers for _,g in gains),score=scores[j] if scores and j<n else None)
            if j>=n:prefix.append(item)
            elif j in eligible:good.append(item)
            else:bad+=1
    # The attack may still deal damage via Strength or other modifiers.
    finish=ev.index('attack_done',pos)
    damage=[int(x.split()[1]) for x in ev[pos+1:finish] if x.startswith('damage ') and x.split()[3]=='Monster']
    effects=[x for x in ev[pos+1:] if x.split()[0] in ('block','gain','draw','generate','power','enter','feel','dark','lizard','fairy')]
    label=('auto' if auto else 'unbound' if not bound else 'admitted_gain_first' if good else 'gain_on_prefix' if prefix else
           'future_supply' if future else 'supply_at_barrier' if reveal else
           'binding_missing' if missing else 'no_proven_gain_first')
    nextc=next((k for k,t in enumerate(r['clock']) if tuple(t)>(step,pos)),None)
    return dict(unit=unit,stage=r['stage'],arm=r['arm'],at=[step,pos],turn=turn,root=at,label=label,auto=auto,
        hand=adj['hand'],energy=adj['energy'],opening_hand=root['hand'] if root else None,
        top=top,actual=actual,actor=log.get('actor'),admitted=good,prefix=prefix,bound=bound,picked=picked,barriers=barriers,
        earlier=early,later=later,supply_at_reveal=reveal,missing=missing,inadmissible=bad,damage=sum(damage),
        post_events=effects,action_events=ev,next_C=nextc,next_stamp=r['clock'][nextc] if nextc!=None else None,
        prior_events=rows[step-1]['events'] if step else [],next_events=rows[step+1]['events'] if step+1<len(rows) else [],
        available=root['paths'] if root else [],sequences=paths(log) if log else [],scores=scores,win=r['win'])
def inspect(arg):
    stage,ref=arg;out=[]
    for r in load(ref)['rows']:
        if r['status']!='FULL' or not r['miss'].get('zero_slam'):continue
        x=load(r['bundle']);t=x['assignment'];q,_,_=expected(t)
        slot.write_bytes(packed(q))
        w=x['answer']['world'];logs={v['step']:v for v in w['search_log']}
        z=channel.ask(dict(seed=q['seed'],prefix=[],tape=w['tape'],paths={str(i):paths(v) for i,v in logs.items()}))
        assert 'failure' not in z
        rows=z['rows'];before=len(out)
        for i,row in enumerate(rows):
            for j,ev in enumerate(row['events']):
                if ev.startswith('slam 0 0 '):
                    out.append(describe(t['unit'],i,j,rows,logs,r,row['events']))
        for row in rows:row['paths']=[[[*k[:4]] for k in v] if v!=None else None for v in row['paths']]
        assert sig(z)==r['trace']
        assert len(out)-before==r['miss']['zero_slam'],(t['unit'],before,r['miss'])
    return out
def main():
    safe(True);out=[];todo=[(s,p) for s in STAGES for p in read(Z/s/'analysis.json')['blocks']]
    with ProcessPoolExecutor(3,initializer=setup) as pool:
        for seq in pool.map(inspect,todo):out.extend(seq)
    cases=[];totals=[]
    for label in sorted({r['label'] for r in out}|{'damage','secondary','supply_first'}):
        hits=[r for r in out if (r['damage']>0 if label=='damage' else bool(r['post_events']) if label=='secondary' else
              (r['bound'] and not r['auto'] and any(a['supply'] for a in r['admitted'])) if label=='supply_first' else r['label']==label)]
        if hits:cases.append(dict(example=label,**min(hits,key=lambda r:(len(r['sequences']),r['unit']))))
        totals.append(dict(label=label,events=len(hits),units=len({r['unit'] for r in hits})))
    table('slam.csv',totals);emit('slam-examples.json.gz',cases)
    summary=dict(events=len(out),units=len({r['unit'] for r in out}),data=stable(Z/'slams.json.gz',out),
             code=pin(B/'paths.json'),counts=totals)
    emit('slam.json',summary);print(summary)
if __name__=='__main__':main()
