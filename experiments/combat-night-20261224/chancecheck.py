"""Cold reader for independent, full keyed continuations. No replay or proposal modules imported."""
from nbase import *
from ncp import csvtext
import math,statistics as st,itertools
CH=T/'chance'
def play(o,tape):
    if not o:return []
    j=o['step']
    if 'por_replaced'in o:assert o['por_decision']==tape[j] and 'chosen'not in o
    ix=o.get('chance_override',o.get('chosen'))
    q=o['options'][ix]['actions']if ix is not None else tape[j:j+1]
    assert q==tape[j:j+len(q)]
    return q
def confirm(r,k,c):
    a=c['value'];seq=c['seq'];head=r['force'];pub=r['pub'];at=len(head)+len(seq)
    w=a['world'];assert a['verified'] and a['verification']=='FULL'
    p=a['proof'];s=p['settlement'];f,=w['settled'];t=p['trace'];n=a['offset']
    assert a['seed']==w['world']==r['row']['seed']==t['world']
    assert w['tape'][:at]==head+seq and w['depth']['root'][:3]==[pub['board'],pub['legal'],pub['masked']]
    assert w['por']['paid'][7][0]==at and w['por']['mode']==2 and w['por']['cap']==192 and not w['por']['counts'][0]
    assert p['actual'] and p['outside'] and s['status']=='verified'
    assert [i for _,i,_ in f['actions']]==w['tape'] and [t[2]for t in f['actions']]==s['actions']
    assert all(f[x]==s[x] for x in ('cs','entry','win','after','hp','potions'))
    assert [q for q in t['actions']if q[0]>=n]==[[j+n,a0]for j,a0,_ in f['actions']]
    assert t['settlements'][-1]==[n+len(w['tape'])-1,s['hp']]
    assert p['boundary']['end']==w['ov_end'] and p['boundary']['death']==(not s['win'])
    assert p['extra']['passed']==p['extra']['submitted'] and p['extra']['rejected']==0
    counts=p['counts']
    for z in ('b','c'):
        assert counts[z+'_passed']==counts.get(z+'_submitted',0)
        assert len(a['result'][z+'_receipts'])==counts.get(z+'_quotes',0)
    for o in w['search_log']:
        assert o['step']>=at and o['stats']['steps']<=192 and not o['stats']['invalid']
        if 'co'in o:assert o['co']['actor']==0 and not any(o['co']['calls'])
        play(o,w['tape'])
    states={q['step']:q for q in w['night']};assert states[len(head)]==pub
    assert len(states)==len(w['night'])
    follow=states.get(at);lead=w['search_log'][0] if w['search_log']else None
    assert (follow is None)==(lead is None)
    assert not lead or lead['step']==at
    observed=sig(follow)if follow else None
    options=lead.get('options',[])if lead else []
    turn=pub['board']['round'];first=next((j for j,v in states.items()if v['board']['round']>turn),len(w['tape']))
    following=next((j for j,v in states.items()if v['board']['round']>turn+1),len(w['tape']))
    hp0=pub['board']['hp'];end=s['hp']if s['win']else 0
    before=states[first]['board']['hp']if first in states else end
    hpt=states[following]['board']['hp']if following in states else end
    details=[]
    for j in range(len(head),at):
        v=states[j]
        assert w['tape'][j]!=v['masked'] and w['tape'][j]<len(v['legal'])
        details.append(v['legal'][w['tape'][j]])
    # Temper any inference on blank identities. Only the actual PHYSICAL bag was simulated.
    return dict(k=k,win=int(s['win']),loss=hp0-end,resource=s['potions'],now=hp0-before,next=hp0-hpt,finish=end,
        action=play(lead,w['tape']),observed=observed,run=details,
        lead=follow['legal'][w['tape'][at]]if follow else None,
        can_kill=int(any(q['end'].get('terminal')and q['end']['hp']>0 for q in options)),
        hold=int(any(q['end']['hp']>=hp0 and q['end']['hp']>0 for q in options)),
        same_turn_win=int(bool(s['win'])and first not in states),
        same_turn=w['tape'][len(head):first],through_next=w['tape'][len(head):following],
        physical=len(w['tape'])-len(head),choices=len(w['search_log']),world=sig(t),price=a['policy_ns'],
        cpu=a['cpu'],wall=a['service_s'],b=counts['b_passed'],c=counts['c_passed'],d=p['extra']['passed'],
        setup=w['por']['paid'][7][0],refresh=lead['generation_ns']if lead else 0,open=lead['stats']['steps']if lead else 0)
def adddraw(r,label,record,raw):
    way=r['paths'][label]['witness']
    if way['kind']!='unknown_draw' or way['card'] not in ['ShrugItOff','PommelStrike','BattleTrance']:return
    t=len(r['force'])+len(r['paths'][label]['path'])
    states={q['step']:q for q in raw['world']['night']};pre=states[t-1]['board'];h=states[t]['board']
    assert not pre['top'] and not pre['bottom'] and pre['round']==h['round']
    n=len(h['hand'])-len(pre['hand'])+1
    items=[(q['kind'],count)for q,count in pre['bag']]
    bag=Counter()
    for kind,count in items:bag[kind]+=count
    # All three public challenge roots have no generation, no hand cap or intervening shuffle.
    assert 0<n<=sum(bag.values())<=10
    draw=tuple(x['kind']for x in h['hand'][-n:])
    held=Counter()
    for q,count in h['bag']:held[q['kind']]+=count
    assert held+Counter(draw)==bag
    record.update(draw=draw,bag=dict(bag),energy=h['energy'],attacks=sum(x['card_type']=='Attack'for x in h['hand'][-n:]))
def readall(tag):
    folder=CH/tag;stamp=read(folder/'done.gz')
    assert fh(folder/'spec.gz')==stamp['inputs']
    spec=read(folder/'spec.gz')
    assert spec['verifier']=='b1885a8a8cc8218d43ce1a158b12cde97118d7d2d4be33ead3dbad341690a802'
    assert fh(base.TARGET/'build/key2/verify.exe')==spec['verifier']
    refs={(r['root'],r['i']):r for r in spec['roots']};m=defaultdict(list);observed={};pool=set();d=0
    assert len(stamp['files'])==len(refs)*spec['n']
    for name,digest,n,count,wall in stamp['files']:
        f=folder/name
        assert fh(f)==digest and count==n
        item=read(f);source=name.split('/')[1].rsplit('-',1)[0];i=item['id'];j=item['j']
        key=int(sig(['COMBAT-PLAN-1','conditional',spec['domain'],source,i,j])[:15],16)
        assert key not in pool and item['key']==key
        pool.add(key);s=refs[source,i];assert sig(s)==item['ref'] and s['row']['master']==item['master']
        assert n==len(item['out']) and sorted(s['paths'])==sorted(y for x in item['out']for y in x['labels'])
        for c in item['out']:
            x=confirm(s,j,c);d+=1
            for label in c['labels']:
                assert c['seq']==s['paths'][label]['path']
                doc=x.copy();adddraw(s,label,doc,c['value'])
                if x['observed']:
                    # Repeated identical post-reveal observations have one action, never a hidden-world choice.
                    query=(source,i,label,x['observed'])
                    assert observed.setdefault(query,x['action'])==x['action'],(query,observed[query],x['action'])
                m[f'{source}/{i}/{label}'].append(doc)
    for g in m.values():
        g.sort(key=lambda a:a['k']);assert [x['k']for x in g]==list(range(spec['n']))
    out=put(folder/'records.gz',dict(m))
    put(folder/'verified.json',dict(records=out,phys=d,obs=len(observed),keys=len(pool),code=fh(Path(__file__)),manifest=fh(folder/'done.gz')))
    print(tag,d,len(pool),len(observed))
    for k,v in list(m.items())[:10]:
        print(k,round(st.mean(x['loss']for x in v),3),len({x.get('draw') for x in v}),len({tuple(x['action'])for x in v}))
if __name__=='__main__':readall(sys.argv[1])
