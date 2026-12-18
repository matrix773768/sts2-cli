"""Independent reconstruction of unconditioned public first views, including empty shops."""
from diversity import *
from library import split
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():gc.disable()
def check(ref):
    safe()
    p=load(ref);base=load(p['ref']);ledger=iter(p['rows']);c=Counter();disagree=[];ancestors=[];menus=set()
    for g in base['rows']:
        assert split(g['seed'])=='train'
        uid=one(g['seed']);ancestors.append(uid)
        if 'failure' in g:continue
        keys=set()
        for q in g['outside']:
            a=q['act'];f=q['floor'];i=q['i']
            enabled={name for j,name in enumerate(q['menu']) if j!=q['mask']}
            for kind,show in [('reward','cards' in q),('shop',bool(q.get('shop'))),('camp',q['phase']=='RestSite')]:
                key=kind,a,f
                if not show or (kind!='reward' and key in keys):continue
                keys.add(key);u,step,act,floor,k,opts,leave,pick,extra=next(ledger)
                assert (u,step,act,floor,k)==(uid,i,a,f,kind)
                c[kind]+=1
                if kind=='reward':
                    assert leave==('PickCardReward { idx: None }' in enabled)
                    assert len(opts)==len(q['bundles'] or q['cards'])
                    for j,(ids,price,on,_) in enumerate(opts):
                        assert (f'PickCardReward {{ idx: Some({j}) }}' in enabled)==bool(on)
                        if q['bundles']:assert [x.split('|')[0] for x in ids]==q['bundles'][j]
                        else:
                            name,up,ench=ids[0].split('|')
                            assert [name,bool(int(up))]==q['cards'][j]
                            # Same absence semantics as the native card_reward_enchantments().get(i).
                            if j>=len(q['ench']):c['implicit_empty_enchant']+=1
                            assert ench==','.join(key+'='+str(v) for line in q['ench'][j:j+1] for key,v in line)
                    if pick>=0:assert q['menu'][q['raw']]==f'PickCardReward {{ idx: Some({pick}) }}'
                    c['no_skip']+=1-leave;c['masked']+=q['mask']!=None
                if kind=='camp':
                    assert extra[0]==('RestOption { idx: 1 }' in enabled)
                    c['camp_special']+=len(enabled)!=2
                if kind=='shop':
                    assert len(opts)==len(q['shop']['cards'])
                    if not opts:c['empty_shop']+=1
                    for j,(ids,price,on,sale) in enumerate(opts):
                        card,base_price,promo=q['shop']['cards'][j]
                        if not on:continue
                        assert [card['kind'],str(card['level'])]==ids[0].split('|')[:2] and sale==promo
                        relics=dict(q['relics']);expected=base_price
                        if 'TheCourier' in relics:expected=expected*4//5
                        if 'MembershipCard' in relics:expected//=2
                        assert price==expected
                        if (price<=q['gold'])!=(f'ShopBuyCard {{ idx: {j} }}' in enabled):
                            disagree.append(dict(donor=uid,step=i,slot=j,floor=f,gold=q['gold'],price=price,base=base_price,
                                        mask=q['mask'],buttons=q['menu'],relics=sorted(relics),card=card['kind']))
    assert ancestors==p['ids'] and next(ledger,None)==None
    return c,disagree
def main():
    safe();s=read(Z/'sources.json');count=Counter();out=[]
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for i,(c,x) in enumerate(pool.map(check,s['parts'])):
            count.update(c);out.extend(x)
            if i%30==0:print(i,count,len(out),flush=True)
    for k in ('reward','shop','camp'):assert count[k]==s['counts'][k]
    print(count,out,flush=True)
    print(dump(Z/'sourcecheck.json',dict(counts=count,variants=out)))
if __name__=='__main__':main()
