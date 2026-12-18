"""Cross-check reconstructed card/shop history, raw actions and dispatch windows against the deliverables."""
from outer import *
import json
from library import split
def rows(name):
    if name.endswith('.gz'):f=gzip.open(OUT/name,'rt',encoding='utf8')
    else:f=(OUT/name).open(encoding='utf8')
    with f:yield from csv.DictReader(f)
def freq(l):
    return dict(Counter(l))
def audit_offers():
    raw=obj(Z/'recount.json.gz');allrows={q['id']:q for q in rows('worlds.csv.gz')}
    assert len(allrows)==57613
    p=Counter();s=Counter();m=Counter();c=Counter();dual=defaultdict(set);qref=iter(rows('checkout.csv.gz'));leg=[];test=[]
    by=defaultdict(list);mem=set()
    for v in rows('offers.csv.gz'):
        uid=v['id'];k=v['target'];t=int(v['t']);held=int(int(v['mate'])>0)
        assert v['status']==allrows[uid]['status'] and int(v['choice'])>=t and v['selected']==v['taken']
        if v['status'] not in ('Death','Boss2Clear'):
            c['partial_offers']+=1;continue
        if v['source']=='shop':
            aux=next(qref);slot=int(v['slot'])
            assert (uid,t,slot)==(aux['id'],int(aux['t']),int(aux['slot']))
            ticks=json.loads(v['quotes']);charges=json.loads(aux['charges'])
            assert len(charges)==len(ticks)
            for j,(e,g) in enumerate(zip(ticks,charges)):
                i,pr,gold,enabled,_,_=e
                assert g[0]==i
                if gold>=g[3] and not enabled:
                    assert j>0 and v['at_entry']=='1'
                    test.append([uid,i,slot])
                if enabled:assert gold>=g[3]
            if v['taken']=='1':
                assert v['purchase_order']
                buy=json.loads(aux['named_buys'])[int(v['purchase_order'])-1]
                assert int(v['choice'])==buy[0] and buy[1]==k
                c['debit_exact' if buy[2]-buy[3]==charges[-1][3] else 'net_change_diff']+=1
            if v['at_entry']=='0' and v['legal']=='1':
                first=next(j for j,e in enumerate(ticks) if e[3]);assert int(v['first_legal'])==ticks[first][0]
                c['later_money' if ticks[first][2]>ticks[0][2] else 'later_discount']+=1
            c['shop_items']+=1
        if v['source']=='standard' and int(v['own'])==0:
            got=int(v['taken']);key=uid,k
            leg.append([uid,k,held,got,int(key not in mem),t])
            mem.add(key)
        if v['legal']=='1' and v['autonomous']=='1' and int(v['legal_own'])==0:
            dual[uid].add((k,v['group']))
        if v['with_at'] and not int(v['taken']):by[uid].append(k)
    assert next(qref,None)==None
    assert sorted(leg)==sorted(raw['choices'])
    for uid,k,held,got,first,t in raw['choices']:
        s[k,held,'n']+=1;s[k,held,'x']+=got
        p[k,held,'n']+=first;p[k,held,'x']+=got*first
    for r in rows('condition.csv'):
        if r['scope'] in ('primary','all'):
            z=p if r['scope']=='primary' else s
            for h,rname in enumerate(['no','yes']):
                for m0 in ['n','x']:assert int(r[rname+'_'+m0])==z[r['target'],h,m0]
    for uid,w in allrows.items():
        if w['fate']=='unresolved':continue
        flags=dual[uid]
        diff=any(a!=b and u!=v for a,u in flags for b,v in flags)
        assert int(w['distinct'])==diff
        if not w['both_step']:
            assert (w['fate']=='held_then_declined')==bool(by[uid])
        else:assert w['fate']=='completed'
    assert len(test)==read(OUT/'supplement.json')['cost_conflicts']
    c['predicted_affordable_inactive']=len(test)
    return c,test
def fight_check():
    hist=obj(Z/'recount.json.gz')
    census={(uid,t):(room,a,b,num) for uid,t,room,a,b,num in hist['hard'] if num}
    assert len(census)==63096
    combat={r['battle']:r for r in rows('battles.csv')};ticks={(r['battle'],int(r['step']),int(r['position'])):r for r in rows('triggers.csv')}
    rod={r['battle']:r['rod']=='True' for r in rows('entries.csv')}
    chain=read(Z/'chain.json')['index']
    assert len(rod)==len(chain)==len(combat)==246 and len(ticks)==read(Z/'chain.json')['ticks']
    counters=Counter();rows_id=defaultdict(set);counter_f=Counter()
    for ref in read(Z/'combat.json')['refs']:
        chunk=fast(ref)
        for rec in chunk['all']:
            s=rec['seed'];uid=anon(s);t=rec['start']
            room,a,b,num=census.pop((uid,t))
            assert split(s)=='train' and room==rec['room'] and (a,b)==(rec['a'],rec['b'])
            counters['C']+=num
            if not (a and b):continue
            bid=sig(['OE0-fight',s,t])[:16];expected=combat.pop(bid)
            assert expected['id']==uid and int(expected['step'])==t and chain[bid]==dict(ref=ref,j=rec['j'])
            x=chunk['active'][str(rec['j'])];before=x['meta'];rs=x['rows']
            assert set(AB)<={v[0] for v in before['deck']}
            assert [q['i'] for q in rs]==list(range(t,before['end']+1))
            assert num==len(before['cs'])
            access=set();hand=set();chosen=[];attacks=[];act=False
            for v in rs:
                for card in v['hand']:hand.add(card[0])
                for raw,slot in v['cards']:
                    h=v['hand'][slot];access.add(h[0])
                    if v['raw']==raw and h[0] in AB:chosen.append([v['i']-t,v['turn'],h[0]])
                    if h[2]=='Attack':attacks.append((v['i']-t,dict(v['power']).get('Strength',0),v['raw']==raw))
                pw=dict(v['power']);act|=min(pw.get('Rupture',0),pw.get('Inferno',0))>0
            assert chosen==json.loads(expected['order'])
            actions=[(i,e.split(':')[1]) for i,es in x['card_events'] for e in es if e.startswith('play:') and e.split(':')[1] in AB and e.endswith(':0')]
            assert actions==[(j,k) for j,u,k in chosen]
            seq=[(i,j,e.split(':')[0],list(map(int,e.split(':')[1:]))) for i,es in x['events'] for j,e in enumerate(es)]
            assert [e[0]+t for e in seq if e[2]=='C']==[v[0] for v in before['cs']]
            start=False;hits=zero=0;legal_attack=attacked=post=False;instant=False
            for loc,(i,j,tag,params) in enumerate(seq):
                n,hp,turn,pa,pb,strength=params
                if pa<=0 or pb<=0:continue
                act=True
                if tag=='start':start=True
                if tag!='begin':continue
                v=ticks.pop((bid,i,j));assert start and n==1
                stop=next(k for k in range(loc+1,len(seq)) if seq[k][2]=='end')
                assert seq[stop][0]==i and int(v['turn'])==turn
                script=seq[loc+1:stop]
                if not script:
                    assert rod[bid] and hp==seq[stop][3][1] and v['loss']=='0'
                    zero+=1;continue
                assert not rod[bid] and [u[2] for u in script]==['self','rupture','gain']
                assert seq[loc-1][2]=='inferno'
                resolved=script[0][3][0];closing=seq[stop][3][1]
                assert resolved==seq[loc-1][3][0]>0 and hp-resolved==script[0][3][1]
                counters['two_loss']+=resolved==2
                if closing!=hp-resolved:
                    assert 'DemonTongue' in str(obj(Z/'entry/sample.json.gz')['examples'][bid]['relics'])
                    assert closing==hp
                    counters['loss_then_heal']+=1
                assert script[1][3][0]==script[2][3][0]==pa
                assert strength==script[1][3][-1] and seq[stop][3][-1]==strength+pa
                assert [int(v[name]) for name in ('loss','delta','before','after','strength','new_strength')]==[resolved,pa,hp,closing,strength,strength+pa]
                hits+=1
                opportunity=any(step>i and base>=strength+pa for step,base,used in attacks)
                use=any(step>i and base>=strength+pa and used for step,base,used in attacks)
                later=any(e[2]=='C' for e in seq[stop+1:])
                assert [v[name]=='True' for name in ('attack','played','next_C')]==[opportunity,use,later]
                legal_attack|=opportunity;attacked|=use;post|=later
                instant|=any(e[2]=='C' and e[0]==i for e in seq[stop+1:])
            assert int(expected['triggers'])==hits and int(expected['no_loss'])==zero
            counters['hits']+=hits;counters['no_loss']+=zero;counters['same_step_later_C']+=instant
            manual=set(AB)<={k for i,turn,k in chosen}
            flags=dict(both_hand=set(AB)<=hand,both_legal=set(AB)<=access,both_used=manual,active=act,joint_start=start,
                 gain=bool(hits),attack=legal_attack,attacked=attacked,later_C=post)
            for k,v in flags.items():
                assert v==(expected[k]=='True'),(bid,k)
                if v:counter_f[k]+=1;rows_id[k].add(uid)
    assert not (combat or ticks or census)
    for v in rows('combat.csv'):
        k=v['measure']
        if v['group']=='all' and k in counter_f:
            assert (int(v['fights']),int(v['ancestors']))==(counter_f[k],len(rows_id[k]))
    counts={k:[n,len(rows_id[k])] for k,n in counter_f.items()}
    return counts,counters
def main():
    safe(True)
    c,test=audit_offers();print(c,flush=True)
    counts,t=fight_check();print(counts,t,flush=True)
    print(put(Z/'checked.json',dict(counts=counts,events=t,shops=c,diagnostic=test)))
if __name__=='__main__':main()
