"""Read unfiltered public observations, not the target-conditioned offers or their scores."""
from diversity import *
from library import split
from concurrent.futures import ProcessPoolExecutor
import re,gc
def setup():gc.disable()
def symbol(k,u=0,ench=()):
    return k+'|'+str(int(u))+'|'+','.join(e+'='+str(v) for e,v in ench)
def export(task):
    safe()
    idx,ref=task
    dest=Z/'source'/f'{idx:03}.json.gz'
    if dest.exists():
        assert obj(dest)['ref']==ref
        return pin(dest)
    games=load(ref);rows=[];stats=Counter();natural=[];ids=[];quarantine=[]
    for g in games['rows']:
        s=g['seed'];assert split(s)=='train'
        uid=one(s);ids.append(uid)
        if 'failure' in g:stats['no_tape']+=1;continue
        deck=g['initial'];assert [x[0] for x in deck]==INIT
        changes=iter(g['changes']);next_change=next(changes,None)
        seen=set();prev=None;post={};sums=defaultdict(Counter)
        for q in g['outside']:
            i=q['i'];a=q['act'];f=q['floor'];stage=a,f
            while next_change and next_change[0]<i:
                deck=next_change[1];next_change=next(changes,None)
            assert len(deck)==q['n']
            after=next_change[1] if next_change and next_change[0]==i else deck
            assert len(after)==q['after'][3]
            opts=q['menu'];raw=q['raw'];command=opts[raw];assert raw!=q['mask']
            active=[name for j,name in enumerate(opts) if j!=q['mask']]
            def append(ty,options,can_skip,selected,flags):
                stats[ty]+=1
                rows.append([uid,i,a,f,ty,options,int(can_skip),selected,flags])
            if 'cards' in q:
                stats['reward_views']+=1;sums[a]['reward']+=1
                bundle=q['bundles'];choices=[]
                if bundle:faces=[[symbol(k) for k in pack] for pack in bundle]
                else:faces=[[symbol(k,u,q['ench'][j] if j<len(q['ench']) else [])] for j,(k,u) in enumerate(q['cards'])]
                selected=-1
                for j,pack in enumerate(faces):
                    key=f'PickCardReward {{ idx: Some({j}) }}'
                    choices.append([pack,0,int(key in active),0])
                    if command==key:selected=j
                sk='PickCardReward { idx: None }' in active
                if command=='PickCardReward { idx: None }':sums[a]['skip']+=1
                elif selected<0:stats['nonpick']+=1
                if not any(v[2] for v in choices):
                    quarantine.append([uid,i,'missing_pick'])
                append('reward',choices,sk,selected,[int(bool(bundle)),q['mask'],q['room']])
            if q.get('shop') and ('shop',stage) not in seen:
                seen.add(('shop',stage))
                prices=[];relics={v[0] for v in q['relics']}
                mult=4 if 'TheCourier' in relics else 1
                den=(5 if mult==4 else 1)*(2 if 'MembershipCard' in relics else 1)
                for j,(c,p,sale) in enumerate(q['shop']['cards']):
                    if not c or p>=999999:prices.append([[],0,0,0]);continue
                    k=symbol(c['kind'],c['level'],c['enchantments'])
                    price=p*mult//den
                    if (f'ShopBuyCard {{ idx: {j} }}' in active)!=(q['gold']>=price):stats['donor_cost_diff']+=1
                    prices.append([[k],price,1,int(sale)])
                append('shop',prices,True,None,[q['gold'],[v[1] for v in q['shop']['cards']],mult,den,q['mask']])
                sums[a]['shops']+=1
            if q['phase']=='RestSite' and ('camp',stage) not in seen:
                seen.add(('camp',stage))
                smith='RestOption { idx: 1 }' in active
                append('camp',[],True,None,[int(smith),opts,q['mask']])
                sums[a]['camps']+=1;stats['smith_button']+=int(smith)
            if command.startswith('ShopBuyCard'):sums[a]['buys']+=1
            if command.startswith('SmithCard'):sums[a]['smith']+=1
            # Last observed noncombat action within the act, before changing act.
            post[a]=(i,f,after,q['after'][2])
        for a,(i,f,end,gold) in sorted(post.items()):
            natural.append([uid,a,i,f,end,gold,sums[a],int(g['status']=='ActionLimit')])
    return put(dest,dict(ref=ref,ids=ids,rows=rows,natural=natural,stats=stats,quarantine=quarantine))
def main():
    safe();p=U/'main/tapes.json';parent=read(U/'closed.json');inv=load(parent['index'])
    assert inv['main/tapes.json']==[p.stat().st_size,sha(p)]
    refs=read(p)['refs'];meta=obj(U/'register.json.gz')
    assert inv['register.json.gz'][1]==sha(U/'register.json.gz')
    for ref in refs:assert inv[open_pin(ref).relative_to(U).as_posix()]==[ref['bytes'],ref['sha256']]
    counter=Counter();names=set();enc=Counter();part=[];allids=[];types=Counter()
    with ProcessPoolExecutor(5,initializer=setup) as pool:
        for n,ref in enumerate(pool.map(export,enumerate(refs)),1):
            v=load(ref);counter.update(v['stats']);part.append(ref);allids+=v['ids']
            for _,_,a,f,t,m,sk,sel,flag in v['rows']:
                types[f'{a}/{f}/{t}']+=1
                for pack,*_ in m:
                    for card in pack:names.add(card);enc[card.split('|')[2]]+=1
            if n%25==0:print(n,counter,len(names),enc,free(),flush=True)
    assert len(allids)==len(set(allids))==57613 and set(allids)=={one(s) for s in meta['ordered']}
    assert counter['reward']==700165 and counter['shop']==122730
    print(dump(Z/'sources.json',dict(parts=part,counts=counter,types=types,cards=sorted(names),enchants=enc,
          n=len(allids),roster=sig(sorted(allids)),source=pin(p),partition='fresh/train',prior=pin(U/'register.json.gz'))))
if __name__=='__main__':main()
