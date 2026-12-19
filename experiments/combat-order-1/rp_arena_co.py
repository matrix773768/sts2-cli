"""Paired native battles at fixed outer limits, each version independent from the start."""
from live_co import *
import rp_ring1 as rr
rr.key=key;rr.Z=Z;rr.safe=safe
def variants(role):
    pilot=role=='pilot'
    u=seeds('pilot' if pilot else 'train')
    extra=[64,32,16] if pilot else plan()['extra']
    versions=[('W',96,0),('R',96,0)]+[(a,96,s) for s in u for a in ('L','RL','A','ALL')]
    for b in extra:versions+=[('W',b,0)]+[(a,b,s) for s in u for a in ('A','ALL')]
    if pilot or plan()['greedy']:versions+=[('W',0,0)]+[('A',0,s) for s in u]
    return {label(v):v for v in versions}
def models(role):
    p=Z/('pilot' if role in ('pilot','demo') else 'train')
    refs=read(p/'frozen.json')['models']
    if role not in ('pilot','demo'):assert read(Z/'final.json')['training']==pin(p/'frozen.json')
    return {load(r)['seed']:r for r in refs}
def panel(role):
    p=Z/role;refs=models(role);arms=variants(role)
    n={'pilot':12,'dev':16}.get(role)
    if not n:n=plan()['h']
    assert obj(p/'verified.json.gz')['source']==pin(p/'trips.json.gz')
    seq=rr.roster(obj(p/'trips.json.gz'),arms,n)
    order=stable(p/'panel.json.gz',dict(arms={k:list(v) for k,v in arms.items()},refs={str(k):v for k,v in refs.items()},seq=seq,donor=pin(p/'trips.json.gz'),n=n))
    return seq,order,refs,arms
def play(q,v):
    lab=nv.LAB;lab.co=v;lab.extract={}
    a=arena.battle(q,W)
    assert a['tensor']==WEIGHT['hash'] and a['certified'] and not a['info']['invalid']
    a['policy_ns']=lab.policy_ns
    a['co_version']=list(v)
    a['co_hash']=sig([v,WEIGHT['hash'],lab.co_model.get(v[-1]),sha(D1/'order_co.py')])
    return a
def summary(a):
    w=a['world'];f,=w['settled'];logs=w['search_log'];profile=w['profile1']
    flags=Counter();cards=set();m=q=t=0;changes=[];x=Counter()
    for l in logs:
        c=l['co'];lim=c['limit']
        steps=l['stats']['steps'];assert steps<=lim
        flags.update(transitions=steps,actor=c['calls'][0],reordered=c['calls'][1],topchange=c['calls'][2],changed_logits=c['calls'][3],
            logits=c['calls'][4],complete=len(l['options']),barriers=len(l['prefixes']),W=int('scores' in l),
            early=int(lim>0 and steps<lim),terminal=l['stats'].get('terminal',0))
        if l.get('baseline_binding',{}).get('card'):cards.add(l['baseline_binding']['card'])
        decision=c.get('local')
        if decision and decision[2]:
            u,v,info=decision;flags['eligible']+=1
            if a['co_version'][0]!='R':flags['F']+=1
            if u!=v:
                changes.append([l['step'],info['old'],info['new'],info['link'],info['potions']])
                flags['switch']+=1;flags['resource_diff']+=int(info['potions']);flags['incomparable']+=int(type(info['link'])==str)
    assert flags['W']==a['lanes'].get(W+'/2/'+f['room']+'/det',0)
    return dict(name=label(a['co_version']),hp=f['hp'],win=int(f['win']),drinks=f['potions'],C=len(f['cs']),entry=f['entry'],
         cpu=a['policy_ns']/1e9,full=a['cpu_ns']/1e9,wall=a['wall'],encode=profile['actor_encoding_ns']/1e9,forward=profile['actor_forward_ns']/1e9,
         search=sum(l['generation_ns'] for l in logs)/1e9,first=w['tape'][0] if w['tape'] else -1,tape=sig(w['tape']),
         root=sig(w['audit_root_public']),changes=changes,b=a['conditional']['submitted'],B_used=sum(r['applied'] for r in a['info']['b_receipts']),
         dead=int(not f['win']),**{k:flags[k] for k in ('W','F','eligible','switch','resource_diff','incomparable','actor','reordered','topchange','changed_logits',
            'logits','transitions','complete','barriers','early','terminal')})
def battle(args):
    role,t,arms=args;safe()
    target=Z/role/'arena'/(arena.unique(t)+'.gz')
    if target.exists():
        raw=obj(target);assert raw['item']==t;return pin(target)
    root=arena.load_entry(t);answers={};issues={}
    for name in t['order']:
        try:
            a=play(root,arms[name]);summary(a)
            answers[name]=a
            failed=[z.get('failure') for r in a['info']['b_receipts'] for z in r['samples'] if not z['verified']]
            if failed:issues[name]=failed
        except Exception:
            print(t['seed'],name,traceback.format_exc()[-900:],flush=True)
            if role=='pilot' or not answers:raise
            issues[name]=traceback.format_exc()[-650:]
            if nv.LAB.bridge.proc and nv.LAB.bridge.proc.poll()!=None:natural(models(role))
    assert len({sig(x['world']['audit_root_public']) for x in answers.values()})==1
    return put(target,dict(item=t,answers=answers,issues=issues))
def main(role):
    seq,ref,models0,arms=panel(role)
    raw,perf=runpool([(role,v,arms) for v in seq],battle,natural,(models0,),workers=8,batch=16)
    print(put(Z/role/'arena.json',dict(panel=ref,raw=raw,n=len(seq)*len(arms),size=sum(i['bytes'] for i in raw),**perf)))
if __name__=='__main__':main(sys.argv[1])
