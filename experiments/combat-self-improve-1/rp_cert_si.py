"""Separate worker reconstructs every move, real clock, quotes and physical settlement."""
from rp_play_si import *
from rp_scan1 import check_quotes
from trajectory import effects
from entry1 import tags,frozen_rules
from observe import paths
def row(t,ref,g,n,v,q):
    tick=rt.meter()
    pkt=load(ref);a=pkt['a']
    if a is None:
        assert len(pkt['faults'])==2 and all(load(z)['name']==n and load(z)['t']==t for z in pkt['faults'])
        assert (pkt['root'],pkt['generation'],pkt['entry'])==(t['root'],g,t['entry'])
        return dict(entry=t['entry'],gen=g,producer=n,root=t['root'],packet=ref,hash=arena.nv.LAB.ids[n],C=0,
                    Y=None,win=None,det=0,nested=0,seconds=0,cold=0,status='unresolved',faults=pkt['faults'])
    w=a['world'];f,=w['settled']
    assert (pkt['root'],pkt['generation'],pkt['entry'])==(t['root'],g,t['entry'])
    assert a['certified'] and a['version']==n and a['tensor']==arena.nv.LAB.ids[n]
    assert not a['info']['invalid'] and a['info']['arm']=='B2-NBC' and not a['info']['c_receipts']
    assert w['audit_root_public']==dict(board=v['opening'],deck=v['entry']['deck'],menu=v['legal'],masked=v['mask'])
    assert w['status'] in ('Death','BattleVictory') and f['hp']==a['summary']['Y'] and (f['hp']>0)==f['win']
    assert w['tape']==[r[1] for r in f['actions']]==a['info']['tape']
    assert f['room']==t['room'] and f['enc']==t['enc']
    assert w['ov_fights'][0]['entry']==v['entry']
    job=dict(rt.job_for(q,v)['job'],record=True,extended=True,audit_root_public=True,ov_record=True)
    nested=check_quotes(job,a)
    logs=w['search_log'];det=sum('scores' in l for l in logs)
    assert det==a['lanes'].get(n+'/2/'+t['room']+'/det',0)
    assert all(k in (n+'/2/'+t['room']+'/inner',n+'/2/'+t['room']+'/det') for k in a['lanes'])
    tr=rt.observer.ask(dict(seed=t['seed'],prefix=[],tape=w['tape'],paths={str(i['step']):paths(i) for i in logs}))
    assert tr['root']==v and tr['end']==w['ov_end']==a['resource_proof']['end'] and 'C' not in tr['first']
    r=tr['rows']
    assert [[i,b] for i,z in enumerate(r) for b in z['cs']]==f['cs']
    assert [[i,z['raw'],z['name']] for i,z in enumerate(r)]==f['actions']
    assert sum(z['name'].startswith('DrinkPotion') for z in r)==f['potions']
    assert all(b['turn']==i+2 and b['terminal']==None for i,(_,b) in enumerate(f['cs']))
    ev=effects.track(tr,frozen_rules());assert len(ev['clock'])==len(f['cs'])
    choices=set();played=set();low=any(z['hp']<=t['max']*.25 for z in r)
    for l in logs:
        z=r[l['step']];j=l.get('chosen',l.get('chance_override'))
        commit=[l['actor']] if j==None else l['options'][j]['actions']
        assert w['tape'][l['step']:l['step']+len(commit)]==commit and 'ce1' not in l
        for c in z['paths']:
            if c:choices.update(a[1] for a in c)
    for z in r:played.update(m.split()[1] for m in z['events'] if m.startswith(('manual ','auto ')))
    groups=lambda cs:sorted({k.split('/')[0] for s in cs for k in tags(s)})
    post={k:sorted(set(j for e in ev['events'] if e['state']=='strict' and e['tag']==k for j in e['post'])) for k in ('block','exhaust')}
    return dict(entry=t['entry'],gen=g,producer=n,root=t['root'],packet=ref,hash=a['tensor'],hp=f['hp'],Y=f['hp'],
        win=int(f['win']),C=len(f['cs']),clocks=ev['clock'],trace=sig(tr),nested=nested,det=det,potions=f['potions'],
        first=w['tape'][0] if w['tape'] else None,tape=sig(w['tape']),status='FULL',low=int(low),
        offered=groups(choices),played=groups(played),post=post,events=ev['events'],attempts=sorted(played),
        seconds=pkt['cpu_ns']/1e9,cold=(rt.meter()-tick)/1e9)
def check(args):
    t,refs,g=args;q,x=request(t);v=rt.pre.ask(q)
    assert sig(v)==t['root'];checkroot(t,v);rt.slot.write_bytes(packed(q))
    out={}
    for n,ref in refs.items():
        try:out[n]=row(t,ref,g,n,v,q)
        except Exception:
            print('audit issue',n,ref,flush=True);raise
    return out
def verify(mode,num):
    g=int(num);p=path(mode,g);refs=sources(mode,g);s=read(p/'played.json')
    assert load(s['design'])['refs']==refs
    order1=order(mode,g);chunks=load(s['raw'])
    assert all(set(c)==set(refs) for c in chunks)
    seq=[(t,l,g) for t,l in zip(order1,chunks,strict=True)]
    results,perf=runpool(seq,check,prepare,(refs,),workers=7,batch=128 if mode!='pilot' else 32)
    totals={};tables={}
    for n in refs:
        vs=[r[n] for r in results]
        totals[n]={k:sum(r[k] for r in vs) for k in ('C','det','nested','seconds','cold')}
        assert totals[n]['det']>0 and totals[n]['nested']>0
        tables[n]=stable(p/(n+'.json.gz'),vs)
    print(totals,flush=True)
    print(put(p/'certified.json',dict(proof=tables,totals=totals,source=pin(p/'played.json'),n=s['n'],**perf)))
if __name__=='__main__':verify(*sys.argv[1:])
