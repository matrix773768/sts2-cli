"""HX is intentionally disjoint from coupon decks. Block or Touch, one power and Wuppy."""
import greet
from greet import *
from morehello import WIDTH,POS

def slot_x(self,c):
    if [0,1]in c['cost_modifiers']:return self.free_at
    return self.lookup[c['kind'],c['level']]

def make_x(f):
    w=start();w.wire7.bind7();b=f['board'];cards=f['deck']
    assert f['pet']==f['wuppy'] and not b['choice']and b['turn']==1
    g=begin(f)
    assert g.enemy in (122,206)and g.touch==(g.enemy==206)
    assert set(g.rel)=={'BurningBlood','Pomander','Wuppy','Lantern','MeatOnTheBone'}|({'Candelabra'}if g.touch else set())
    assert b['potions']==(['TouchOfInsanity']if g.touch else ['BlockPotion'])
    assert not(g.pp or g.gen or g.variants or g.tangled or g.razor or g.sale or g.marks)
    assert not any(c['cost_modifiers']or c['enchantments']for c in cards)
    assert g.count[251]==1 and g.count[51]==0
    assert not any(g.x[88:104])and not any(g.x[371:374])
    assert g.x[168]==f['pet']
    g.greet=True
    base={w.math5.tag(c):w.math5.val(c)for c in cards}
    vs=normal()
    data=vs[:12]+[base[k]for k in [(0,0),(0,1),(13,1),(48,0)]]+vs[12:]
    data.extend(base[k]for k in [(2,0),(83,0),(251,0),(32,1),(73,0),(3,0),(1,0),(130,0)])
    if g.touch:
        data.append(base[50,0]);g.free_at=33
    assert len(data)==32+g.touch and set(base.values())<=set(data)
    g.tags=[c[:2]for c in data]
    g.names=[w.math5.KINDS[i]+'+'*u for i,u in g.tags]
    g.strikes=sum(int(c['tags'][9:-1])&1 for c in cards)
    g.data=data;g.code=[g.enemy,len(data),g.strikes,*sum(map(list,data),[])]
    g.x[42:44]=[192,249]
    g.lookup={(w.math5.KINDS[i],u):j for j,(i,u) in enumerate(g.tags)}
    g.slot=types.MethodType(slot_x,g);g.bit=types.MethodType(bit,g)
    h=g.bin(b['hand']);bag=sum(g.bit(c)*n for c,n in b['bag'])
    assert h+bag==g.bin(cards)and len(g.lookup)==len(data)
    counts=Counter(map(g.slot,cards))
    assert all(n<1<<WIDTH[k]for k,n in counts.items())
    assert all(((h+bag)>>p)% (1<<WIDTH[j])==counts[j]for j,p in enumerate(POS))
    g.init=(h,bag,0,*g.x)
    return g
def fee_x(g,s,c):
    if [0,1]in c['cost_modifiers']:
        assert s[283] and g.touch and g.lookup[c['kind'],c['level']]+1==s[283] and c['cost']==0
    else:assert not c['cost_modifiers']
def admit_x(g,s,f):
    # Original legal decoder uses 28 to refer to a price reduction in
    # the coupon profile. HX slot 28 is Pillage and lacks that guard.
    v=allowed(g,s,f)
    if 18==s[27]:raise AssertionError('no offers')
    if s[283]and s[283]-1 in (17,20):v.pop(185,None)
    for line in f['detail']:
        if line.startswith('PlayCard'):
            k=int(re.search(r'\d+',line).group())
            c=f['board']['hand'][k]
            if g.slot(c)==33:assert g.enemy==206
    return v
def next_x(w,g,s,a,u,hp,nf):
    if 'board'in nf:
        z,fee,n,d=after(w,g,s,a,u,hp,nf)
        assert z[171]==nf['pet']
        return z,fee,n,d
    cost,_,_,d,seq=u.step(g,s,a)
    assert d==sum(n for n,z in seq)
    paid=sum(max(0,x-y)for x,y in nf['paid'])
    def ok(z):
        if cost-128*int(not z[123])!=paid:return False
        if z[123] and any(z[j]for j in [3,4,5,60]):return False
        heal=6+12*int(2*z[123]<=z[124])
        return (min(z[124],z[123]+heal)if z[123]else 0)==nf['settled']
    n=sum(n for n,z in seq if ok(z));assert n
    return None,paid,n,d
@lru_cache(1)
def start():
    w=readyh();greet.POS=POS;greet.WIDTH=WIDTH
    greet.allowed=admit_x;greet.fee=fee_x
    greet.permitted=lambda s:True
    greet.after=next_x
    return w
def run(tag='hx1',dst='pairhx',keys='29_5,29_6',arms='Leaf,Rotate,Tree,Press'):
    start()
    keep(dst+'/plan.json',dict(tag=tag,proof=pin(executable(tag)),keys=keys,arms=arms,code=pin(HOME/'hxplay.py')))
    for k in keys.split(','):
        r=fresh()[k]
        for a in arms.split(','):
            guard();path=f'{dst}/{k}-{a}.gz'
            if (OUT/path).exists():continue
            with service(tag)as h,observe(tag)as u,closing(Life())as pr:
                v=live(h,pr,u,tag,dict(r,frame={}),a,lineup(r['prefix']['room'])[a],entry=make_x)
                assert not v.get('facts') or {n:v['facts'][n]for n in r['frame']}==r['frame']
                v['tool']=[]
                save(path,v)
                print(k,a,v.get('paid'),v.get('won'),round(v['whole']/1e6),len(v.get('steps',[])),flush=True)
                if not v['ok']:print(v.get('trace',v.get('error')));return
def proof(dst='pairhx',label='HX'):
    import helloproof
    w=start();meta=get(dst+'/plan.json');tag=meta['tag'];rows=[]
    helloproof.make=make_x;helloproof.POS=POS;helloproof.WIDTH=WIDTH
    with service(tag)as h,observe(tag)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        for k in meta['keys'].split(','):
            for a in meta['arms'].split(','):
                v=get(f'{dst}/{k}-{a}.gz');assert v['ok']
                q=helloproof.inspect(w,h,u,fresh()[k],v,pr,obs)
                assert all(t['s'][171]==(v['steps'][j-1]['frame']if j else v['facts'])['pet']for j,t in enumerate(v['steps']))
                q.pop('discount')
                rows.append(dict(key=k,arm=a,**q,free=sum(t['a']==185 for t in v['steps']),pet=v['facts']['wuppy']))
                print(k,a,q['paid'],q['commands'],q['generated'],q['atoms'],flush=True)
    table(label+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
