"""Inventory of missing reveal opportunities, pre-existing route coverage and first live divergences."""
from hub7 import *
def attack(t):
    return t.split(' ')[0]
def audit():
    base={x['r']['id']:x for x in get(H/'perf/standard.gz')['T']}
    rows=[];missing=[];c=Counter()
    for n,(r,b) in enumerate(panel('hard')):
        name=r['id']
        t=base[name]
        z=get(W/'swells/Wave0_2_0_6'/(name+'.gz'))
        w=z['result']['world'];ss=w['settled'][0]
        for l in w['search_log']:
            f=l['f6'];o=f.get('offer')
            if not o:continue
            c['roots']+=1
            events=[u for u in l['prefixes']if u.get('event')and not u['prefix']and u['binding']['kind']in ('card','potion')]
            for u in events:
                k=u['binding']['kind']
                hit=[u['reveal_action']]in o['words']
                missing.append(dict(id=name,j=l['step'],turn=l['turn'],role=k,event=u['event'],
                    card=u['binding']['card'],covered=int(hit),hasComplete=int(l['count']>0),cap=int(l['stats']['steps']==192)))
                c[k,hit]+=1
        if t['t']==w['tape']:continue
        j=next(i for i,(x,y)in enumerate(zip(t['t'],w['tape']))if x!=y)
        l=max((l for l in w['search_log']if l['step']<=j),key=lambda t:t['step'])
        v=l['step'];f=l['f6'];words=f['offer']['words']
        assert f['commit'][j-v]!=t['t'][j]
        target=t['t'][v:j+1]
        both=lambda a:a[:len(target)]==target
        alternate=[i for i,y in enumerate(words)if both(y)]
        old=any(both(z['actions'])for z in l['options'])
        typ=next((p['event']for p in l['prefixes']if p.get('event') and p['prefix']+[p['reveal_action']]==target),None)
        trace=get(W/'standard/T'/(name+'.gz'))['control']['proof']['binding']['actions']
        assert trace[:j]==[p[2]for p in ss['actions'][:j]]
        rows.append(dict(id=name,enc=b['enc'],cell=r['cell'],root=v,turn=l['turn'],step=j,stage=j-v,
          hp=ss['hp'],tHp=t['r']['hp'],delta=ss['hp']-t['r']['hp'],win=ss['win'],tWin=bool(t['r']['win']),
          current=attack(ss['actions'][j][2]),reference=attack(trace[j]),path='.'.join(map(str,target)),
          type=typ,old=int(old),offered=int(bool(alternate)),event=int(bool(typ)),cap=l['stats']['steps'],
          starts=int(any(x[0]==target[0]for x in words)),ancestry=sum(int(target[:len(x)]==x)for x in words)))
        if n%50==0:pulse('holes');print(n,flush=True)
    print(c)
    table('ACCESS',rows)
    log(H/'holes.json',dict(events=missing,roots=c['roots']))
    for v in ['DrinkPotion','CombatResolveChoice','PlayCard','EndTurn']:
        a=[x for x in rows if x['reference']==v]
        print(v,len(a),sum(x['offered']for x in a),sum(x['event']and not x['offered']for x in a),
            sum(x['delta']for x in a if not x['offered']))
if __name__=='__main__':audit()
