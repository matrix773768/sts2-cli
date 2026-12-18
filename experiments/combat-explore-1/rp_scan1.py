"""Cold native audit. A fresh worker reconstructs the raw pre-Move request, proof keys and real event clock."""
from rp_roll1 import *
from statistics import fmean
from trajectory import effects
from rp_prove import key_pair
def check_quotes(job,a):
    nv=rt.nv;w=a['world'];f,=w['settled']
    proof=nv.actual_fight_proof(job,f,nv.LAB.proof)
    assert proof==a['proof'] and a['certified']
    req=[];priorproof=[];menus={r['step']:r for r in w['search_log']}
    for rec in a['info']['b_receipts']:
        i=rec['step'];full=job['prefix']+w['tape'][:i]
        root=nv.make_root(job,full);samples=rec['samples']
        assert len(samples)==2 and [r['key'] for r in samples]==key_pair(job['seed'],len(full))
        for s in samples:
            assert s['verified'] and not s.get('failure')
            priorproof.append(s.pop('proof'));del s['verified'];req.append((s,nv.proof_job(root,s)))
        v=fmean(s['quote'] for s in samples)
        assert v==rec['quote'] and rec['applied']==(menus[i]['scores'][rec['chosen']]-v>1)
    if req:nv.LAB.audit.verify(req)
    assert all(row['verified'] and row['proof']==h for (row,_),h in zip(req,priorproof,strict=True))
    assert len(req)==a['conditional']['submitted']==a['lanes'].get(a['version']+'/2/'+f['room']+'/inner',0)
    return len(req)
def window(n,J=None,restore=None):
    if J==None or n<J-1:return ['Y']*n
    assert 1<=J<=3 and restore>=J
    return ['B' if k<J-1 else 'Y' if k>=restore else '-' for k in range(1,n+1)]
def gate(x,tr):
    t=x['task'];p=x['policy'];w=x['answer']['world']
    q=Policy(t) if t['explore'] else None
    log=[];actions=[];records=iter(p['records'] if p else [])
    for v in w['search_log']:
        i=v['step'];r=tr['rows'][i];raw=r['raw'];total=len(v['options'])
        idx=v.get('chosen',v.get('chance_override'))
        base=[v['actor']] if idx==None else v['options'][idx]['actions']
        use=-1;actual=base
        if q and q.J<=r['turn']<=q.until and r['turn']>q.prev:
            z=next(records);msg=z['q']
            assert msg['ce1']==i and msg['turn']==r['turn'] and msg['original']==base
            assert msg['paths']==r['paths'] and msg['full']+msg['prefix']==paths(v)
            assert msg['play']==[[a,*r['hand'][j][:3]] for a,j in r['cards']]
            assert msg['exits']==[bool(o['end'].get('terminal') and o['end']['hp']<=0) for o in v['options']]
            use=q.respond(msg,v.get('scores'))
            assert q.records[-1]==z
            if use>=0:
                actual=paths(v)[use];assert actual!=base
                score=v.get('scores')
                gap=score[idx]-score[use] if idx!=None and use<total and score else None
                if gap==None and score and use<total:
                    offer=next((a for a in x['answer']['info']['b_receipts'] if a['step']==i),None)
                    if offer and offer['quote']!=None:gap=offer['quote']-score[use]
                tag=z['tag'];assert z['cards']
                for a,c,level,_ in z['cards']:
                    assert any(k.startswith(('manual '+c+' ','auto '+c+' ')) for k in tr['rows'][i+a]['events'])
                actions.append(dict(step=i,tag=tag,channel=z['channel'],turn=r['turn'],cards=z['cards'],gap=gap,
                    path=actual,after=i+len(actual)-1,normal=base))
        assert use==v.get('ce1',-1) and w['tape'][i:i+len(actual)]==actual
    assert next(records,None)==None and (q.log() if q else None)==p
    return actions
def scan(arg):
    t,ref=arg;before=rt.meter();x=load(ref)
    assert t==x['task'];z=dict(t,packet=ref,status=x['status'],cpu=x['cpu']/1e9,errors=x['errors'])
    if x['status']!='FULL':
        assert x['errors'];return dict(z,cold=0,mask=[],C=0,actions=[],hp=None)
    tr=x['trace'];pre=tr['root'];q=checkroot(t,pre);assert sig(pre)==t['root']
    rt.slot.write_bytes(packed(q));a=x['answer'];w=a['world'];f,=w['settled']
    assert a['tensor']==WEIGHT['hash'] and a['version']==W and not a['info']['invalid']
    assert f['hp']==a['summary']['Y'] and (f['hp']>0)==f['win']
    assert w['audit_root_public']==dict(board=pre['opening'],deck=pre['entry']['deck'],masked=pre['mask'],menu=pre['legal'])
    assert a['resource_proof']['end']==tr['end']==w['ov_end']
    job=dict(rt.job_for(q,pre)['job'],record=True,extended=True,audit_root_public=True,ov_record=True)
    count=check_quotes(job,a)
    cold=rt.observer.ask(dict(seed=q['seed'],prefix=[],tape=w['tape'],paths={str(i['step']):paths(i) for i in w['search_log']}))
    assert cold==tr and 'C' not in tr['first']
    assert [[i,r['raw'],r['name']] for i,r in enumerate(tr['rows'])]==f['actions']
    assert [[i,b] for i,r in enumerate(tr['rows']) for b in r['cs']]==f['cs']
    assert sum(r['name'].startswith('DrinkPotion') for r in tr['rows'])==f['potions']
    actions=gate(x,tr);p=x['policy'];n=len(f['cs'])
    assert all(b['turn']==i+2 and b['terminal']==None for i,(_,b) in enumerate(f['cs']))
    mask=window(n,p['J'],p['restore']) if p else window(n)
    events=effects.track(tr,frozen_rules());assert len(events['clock'])==n
    if p:assert all(v['turn']<=p['restore'] for v in actions)
    plays=[(i,e.split()[1]) for i,r in enumerate(tr['rows']) for e in r['events'] if e.startswith(('manual ','auto '))]
    return dict(z,cold=(rt.meter()-before)/1e9,hp=f['hp'],win=int(f['win']),C=n,mask=mask,shadow=window(n,wait(t['entry']),wait(t['entry'])+2),
       actions=actions,J=p and p['J'],trigger=p and p['fired'],end=p and p['restore'],turn=tr['rows'][-1]['turn'],
       decisions=len(w['search_log']),reasons=dict(Counter(r['reason'] for r in p['records'])) if p else {},
       tries=sum('attempt' in v for v in p['records']) if p else 0,clock=events['clock'],events=events['events'],plays=plays,
       tape=sig(w['tape']),trace=sig(tr),nested=count,potions=f['potions'],proof=sig(a['proof']))
def main(phase):
    safe(True);p=Z/phase;src=read(p/'roll.json')
    seq=pilot_data(phase)
    rows,perf=runpool(list(zip(seq,src['raw'],strict=True)),scan,setup1,(False,),workers=5,batch=96,late=True)
    pairs=defaultdict(list)
    for t in rows:
        if pair_label(t):pairs[t['entry']].append(t)
    for a,b in pairs.values():
        if a['status']==b['status']=='FULL' and not a['actions'] and not b['actions']:
            assert a['trace']==b['trace'] and a['hp']==b['hp']
    report=dict(full=sum(x['status']=='FULL' for x in rows),nested=sum(x.get('nested',0) for x in rows),C=sum(x['C'] for x in rows),
           usable=sum(a!='-' for r in rows for a in r['mask']),changed=sum(bool(x['actions']) for x in rows),
           barrier=sum(z['channel']=='barrier' for x in rows for z in x['actions']),cpu=sum(x['cold'] for x in rows))
    print(report,flush=True)
    assert report['changed'] and report['barrier'] and any(r['actions'] and 'Y' in r['mask'] for r in rows)
    print(put(p/'checked.json',dict(**perf,summary=report,readout=stable(p/'facts.json.gz',rows),source=pin(p/'roll.json'))))
if __name__=='__main__':main(sys.argv[1])
