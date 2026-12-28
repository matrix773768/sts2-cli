"""Dispatch by public mechanism at the opening. Evaluation never receives rank or donor."""
from fullclock import *
from contextlib import ExitStack
import chaos2,reuse2
BASE='v50'
LARGE='w4'
def names(f):
    return [v['kind']for v in f['deck']]
def abi(f):return LARGE if 'Jackpot'in names(f)else BASE
def profile(f):
    b=f['board'];p=set(b['potions']);c=names(f);w=register()
    e=w.math5.FOES[w.math5.ids(b)]
    if 'Jackpot'in c:return entry
    if 'Havoc'in c and 'NeowsFury'in c or (e==128 and 'Feed'in c and 'DistilledChaos'in p) or (
        e==122 and 'OneTwoPunchCard'in c and 'AttackPotion'in p):return enter48
    if e==122 and p=={'BlessingOfTheForge'} and 'Bludgeon'in c:return bind47
    if e==204 and 'ColorlessPotion'in p:
        return enter51 if 'InfernalBlade'in c else matron
    if e==205 and 'InfernalBlade'in c:return phantom
    if e==205 and 'ExpectAFight'in c and 'GamblersBrew'in p and len(w.Game8(f).data)==16:return gate53
    if e==201 and p=={'PowerPotion'} and 'Offering'in c and len(c)==21:return reuse2.admit
    return repaired
def admit(f):
    return profile(f)(f)
@lru_cache(1)
def setup_late():
    ready53()
    normal=ferryhard.visible
    readyj()
    wide=ferryhard.visible
    w=register()
    def route(g,s,a,u,hp,nf):
        if getattr(g,'wide',False):return wide(g,s,a,u,hp,nf)
        if a==82 and s[29]==43 and g.enemy==128 and g.count[137]and 'board'in nf:
            return chaos2.next_frame(g,s,a,u,hp,nf)
        return normal(g,s,a,u,hp,nf)
    ferryhard.visible=route
    return w
def stage(stack):
    setup_late()
    return {tag:(stack.enter_context(service(tag)),stack.enter_context(observe(tag)))for tag in (BASE,LARGE)}
def act(stackmap,pr,r,a,cfg,tag=None):
    tag=tag or abi(r['frame'])
    h,u=stackmap[tag]
    import match8
    live0=match8.open_live
    try:
        if tag==LARGE:match8.open_live=clocked
        return live(h,pr,u,tag,r,a,cfg,entry=admit)
    finally:match8.open_live=live0
def slices(fam):
    quarantine=set(get('north/lock.json')['quarantine'])
    for k,r in fam.items():
        if k in quarantine:continue
        assert not protected(r)
        for arm in grid(r['prefix']['room']):
            for src in ['wheel55','clock55','cross52','extra53','chain50','chain49','chain48','chain48more','trace47','trace46','trace44','repaired','north']:
                path=OUT/src/(k+'-'+arm+'.gz')
                if path.is_file()and get(path)['ok']:
                    yield k,r,arm,src,get(path)
                    break
            else:raise ValueError(k,arm)
def probe():
    fam=fresh(NAT)
    w=setup_late()
    use=Counter()
    with ExitStack()as stack:
        units=stage(stack)
        for k,r,arm,src,v in slices(fam):
            if arm!='Tree':continue
            f=r['frame']|v['facts'];label=abi(f);h,u=units[label]
            try:
                p=profile(f);g=p(f)
                assert list(g.init)==v['initial']['state']and list(g.code)==v['initial']['code']
                assert set(w.compare8(g,g.init,u,f))==set(v['steps'][0]['choices'])
                use[p.__name__]+=1
            except Exception:print(k,src,traceback.format_exc()[-480:])
    print(use)
def price(dst='late56',label='LATE',skip='0',skipto='100'):
    fam=fresh(NAT);w=setup_late();rows=[];tally=Counter()
    with ExitStack()as stack:
        units=stage(stack)
        for k,r,arm,src,v in slices(fam):
            if not int(skip)<=int(k[:2])<int(skipto):continue
            f=r['frame']|v['facts'];tag=abi(f);h,u=units[tag]
            path=OUT/dst/(k+'-'+arm+'.gz')
            if not path.is_file():
                guard();p=profile(f);g=p(f)
                assert list(g.init)==v['initial']['state']and list(g.code)==v['initial']['code']
                cfg=Setup(**v['cfg'])
                stats=Counter();changes=[]
                for i,q in enumerate(v['calls']):
                    st=tuple(v['steps'][q['index']]['s']);d=quote2(h,v['initial'],cfg,0,st)
                    y=decode(d)
                    diff=[name for name in ('quote','j','word','length','fee','draw','turn','state','exact')if y[name]!=q['d'][name]]
                    if d['F']!=q['offers']:diff.append('offers')
                    if diff:changes.append(dict(j=i,fields=diff,current=d['D'],offer=d['F']))
                    stats.update(diff)
                info=dict(key=k,arm=arm,source=src,profile=p.__name__,room=r['prefix']['room'],enemy=g.enemy,
                         before=v['build'],current=tag,wins=int(v['won']),paid=v['paid'],commands=len(v['steps']),decisions=len(v['calls']),
                         diff=len(changes),quote=stats['quote'],choices=stats['word'],menu=stats['offers'],fee=stats['fee'])
                if changes:print('change',info,flush=True)
                save(path,dict(summary=info,changes=changes))
            d=get(path)['summary'];rows.append(d)
            tally.update({a:d[a]for a in 'commands decisions diff quote choices menu wins'.split()})
    print(len(rows),tally,flush=True)
    if skip=='0'and skipto=='100':table(label+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
