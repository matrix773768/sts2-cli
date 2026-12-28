"""Restricted-domain dev checks. No reading locked donors during tuning."""
from hardrun import *
from extend import manifest,restore
import market,details,visitors
from source import blocked
def load_new(spec):
    w=market.install()
    if spec=='visit':
        details.install()
        return {'card.'+c for c in visitors.CARDS+visitors.EXIST}
    if spec=='order':
        details.install()
        return {'card.DualWield'}
    if spec=='belt':return {'potion.'+name for name in market.MARKET}|{'pair.codec'}
    if spec=='market':return {'potion.'+name for name in market.MARKET}
    raise KeyError(spec)
def enter(f):
    w=market.install()
    g=market.binding(f) if set(f['board']['potions'])&set(market.MARKET) else details.binding(f)
    b=f['board']
    assert not ('ExpectAFight' in [c['kind'] for c in f['deck']] and ('PowerPotion' in b['potions'] or any(c['kind']=='HellraiserCard' for c in f['deck'])))
    assert 0<b['hp']<=b['max_hp']<=120
    if 'RedSkull'in g.rel:g.x[122]=1+int(b['hp']<=b['max_hp']//2)
    g.x[120:122]=[b['hp'],b['max_hp']]
    g.x[377]=199 if getattr(g,'visitor',False) else 200
    g.init=(*g.init[:3],*g.x)
    return g
def batch(label,tag,spec,arm,limit,keys,phase='development'):
    wh=load_new(spec)
    from life8 import Life
    counts=Counter()
    with observe(label)as u,service(label)as h:
        probe=Life()
        try:
            for r in manifest(wh,phase):
                if spec=="belt" and "pair.codec" not in r["issues"]:continue
                key=r['rank']
                if keys and key not in keys:continue
                path=f'{tag}/{key}-{arm}.gz'
                if (OUT/path).exists():continue
                v=dict(key=key,arm=arm,limit=limit,build=label,ok=False,phase=r['phase'])
                at=now()
                try:tested(r,probe,h,u,arm,limit,v,enter=enter)
                except (ValueError,KeyError,TypeError,OverflowError,IndexError,AssertionError,RuntimeError,AttributeError,ZeroDivisionError,BrokenPipeError) as e:
                    v['error']=exc(e);v['trace']=traceback.format_exc()[-1400:]
                v['whole']=now()-at
                save(path,v)
                gifted=[a['a']for a in v.get('steps',[])if 98<=a['a']<=101]
                counts['ok' if v['ok']else v['error'][:37]]+=1
                if keys or not v['ok'] and v.get('bound'):
                    print(key,len(v.get('steps',[])),len(v.get('calls',[])),gifted,v.get('paid'),v.get('won'),round(v['whole']/1e6,1),v.get('error',''),flush=True)
                if h.poll() is not None or u.p.poll() is not None:raise RuntimeError(key)
        finally:probe.close()
    print(counts)
if __name__=='__main__':
    label,tag,spec,arm,limit,*keys=sys.argv[1:]
    batch(label,tag,spec,arm,int(limit),keys)
