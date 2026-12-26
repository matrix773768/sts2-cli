from pilot7 import *
def fixtures():
    pins()
    p=Probe('g3');rows={};decks={};menus=[];examples=[]
    try:
        names=[x[2]for x in pool()]
        for sd in domain('diagnostic')[:640]:
            inp=case(sd,7,[]);inp['control']['potions']=[PP]
            f,=p(**inp);i=next(i for i,x in enumerate(f['detail'])if x.startswith('DrinkPotion'))
            nf,=p(actions=[i]);c=nf['board']['choice'];opts=[x[0]for x in c['options']]
            assert c['kind']=='AddGeneratedFreeToHand'and c['skip'] and len(set(opts))==3 and set(opts)<=set(names)
            menus.append(opts)
            for j,k in enumerate(opts):
                if k in rows:continue
                y=p(**inp,actions=[i,j])[-1]
                card=y['board']['hand'][-1]
                assert card['kind']==k and card['cost']==0 and card['level']==0
                play=next(h for h,t in enumerate(y['detail'])if t.startswith('PlayCard')and y['board']['hand'][int(re.findall(r'\d+',t)[0])]['kind']==k)
                z,=p(actions=[play])
                rows[k]=dict(inp=inp,opts=opts,pick=j,tape=[i,j,play],card=card,powers=z['board']['powers'],pre=sha(raw(nf)),post=sha(raw(z)))
            if len(rows)==18:break
        assert len(rows)==18
        for k in names:
            for lv in [0,1]:
                for sd in domain('diagnostic')[:50]:
                    inp=case(sd,7,[k+'+'*lv]);f,=p(**inp)
                    js=[j for j,t in enumerate(f['detail'])if t.startswith('PlayCard')and f['board']['hand'][int(re.findall(r'\d+',t)[0])]['kind']==k]
                    if not js:continue
                    card=next(c for c in f['board']['hand']if c['kind']==k)
                    y,=p(actions=js[:1]);b=y['board']
                    decks[k+'+'*lv]=dict(inp=inp,idx=js[0],card=card,powers=b['powers'],post=sha(raw(y)))
                    break
            print(k,[(decks[k+'+'*i]['card']['base_cost'],decks[k+'+'*i]['powers'])for i in [0,1]],rows[k]['powers'])
        print(len(menus))
    finally:p.close()
    src=[CORE/k for k in ('hooks.rs','lib.rs','combat_loop.rs','cards.rs','card_effects.rs','powers/ironclad.rs','dotnet_rng.rs')]
    save('lead.gz',dict(at=now(),rows=rows,menus=menus,decks=decks,source={s.relative_to(CR).as_posix():hashfile(s)for s in src}))
if __name__=='__main__':fixtures()
