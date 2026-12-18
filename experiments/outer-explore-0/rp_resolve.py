"""Explain the difference between the currently highlighted price, payment and net gold change."""
from rp_tables import *
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():gc.disable()
def part(task):
    ref,graze=task
    decoded=fast(ref);ch=fast(decoded['source'])
    c=Counter();why=Counter();phase=Counter();test=[];issues=[];seen=set()
    for raw,x in zip(ch['rows'],decoded['rows']):
        if x['status'] not in FULL:continue
        uid=x['id'];q={v['i']:v for v in raw['outside']}
        bosses={(a,fl) for i,a,fl,t,*rest in raw['fights'] if t=='Boss'}
        changed=dict(raw['changes'])
        for u in q.values():
            if 'cards' in u:
                c['raw_cards']+=1
                if (u['act'],u['floor']) in bosses:c['at_boss']+=1
            if u.get('event'):
                c['event']+=1
                for a in u['options']:
                    if 'Rupture' in str(a) or 'Inferno' in str(a):c['named']+=1
        for v in x['offers']:
            if v['source']!='shop':continue
            for i,price,gold,can,mate,flag in v['quotes']:
                sc=q[i];trade=(uid,i,v['slot'])
                if trade in graze:
                    seen.add(trade);allowed=[a.split(' ')[0] for j,a in enumerate(sc['menu']) if j!=sc['mask']]
                    assert not any(a=='ShopBuyCard' for a in allowed) or 'ShopBuyCard { idx: '+str(v['slot'])+' }' not in sc['menu']
                    why[tuple(sorted(set(allowed)))]+=1
                phase[sc['phase']]+=1
            if not v['taken']:continue
            sc=q[v['choice']];rc={e[0] for e in sc['relics']}
            debit=v['quotes'][-1][1]*(4 if 'TheCourier' in rc else 1)//((5 if 'TheCourier' in rc else 1)*(2 if 'MembershipCard' in rc else 1))
            assert v['quotes'][-1][0]==v['choice']
            delta=sc['after'][2]-sc['gold']+debit
            c['paid']+=1;c['gold_back_'+str(delta)]+=1
            if delta:
                test.append(dict(id=uid,t=v['choice'],target=v['target'],debit=debit,delta=delta,
                                 extra_cards=sc['after'][3]-sc['n'],relics=sorted(rc)))
                if 'LuckyFysh' in rc:c['with_lucky']+=1
        for h in x['changes']:
            if h['action']=='PickBossRelic' and h['add']:
                t=h['t'];z=q[t];c['boss_relic_add']+=1
                issues.append(dict(id=uid,t=t,gained=h['add'],menu=z['menu'],choice=z['raw']))
    return c,why,phase,test,issues,seen
def main():
    safe()
    graze=set(map(tuple,read(Z/'checked.json')['diagnostic']))
    c=Counter();why=Counter();phase=Counter();test=[];issues=[];seen=set()
    with ProcessPoolExecutor(4,initializer=setup) as p:
        for i,(a,b,d,f,h,s) in enumerate(p.map(part,[(ref,graze) for ref in read(Z/MENU)['parts']])):
            c.update(a);why.update(b);phase.update(d);test.extend(f);issues.extend(h);seen.update(s)
            if i%25==0:print(i,c,flush=True)
    assert seen==graze
    print(c,why,phase,flush=True)
    print([x for x in test if x['delta']!=15][:5],flush=True)
    table('shop_credits.csv',test)
    table('boss_effects.csv',issues)
    emit('resolution.json',dict(stats=c,types=[(k,n) for k,n in sorted(why.items())],phase=phase))
if __name__=='__main__':main()
