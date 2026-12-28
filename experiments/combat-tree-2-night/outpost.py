"""After South. Keep frozen transfers separate. Project newly arrived attack prices by fee class."""
import transfer2
from south2 import *
import lastcold,match8
@lru_cache(1)
def ready57():
    w=setup_late()
    view0=w.wire6.view
    def view(g,s):
        z=view0(g,s)
        if z is g or not (g.enemy in (122,204)and g.count[51]and g.count[76]and s[139] and not s[140] and s[139]<=33):
            return z
        c=list(w.wire6.catalog().values())[s[139]-1]
        if c[0]not in (23,29,48,73) or c not in g.data:return z
        assert len(g.data)<16 and not g.sale and not g.razor and s[91+len(g.data)]==1
        t=copy.copy(z)
        t.names=z.names+[z.names[g.data.index(c)]+'/-1']
        t.tags=z.tags+[c[:2]]
        t.data=z.data+[c]
        t.sale={c[:2]:[len(g.data)]}
        return t
    w.wire6.view=view
    return w
def prepare(f):
    ready57()
    return admit(f)
def play(tag,dst,keys,adapter=prepare,arms='Leaf,Rotate,Tree,Press',script='outpost'):
    fam=fresh(AREA)
    keep(dst+'/plan.json',dict(role='Post South development',tag=tag,src=pin(OUT/'south/lock.json'),keys=keys,proof=pin(executable(tag)),
          adapter=adapter.__name__,arms=arms,source=pin(HOME/(script+'.py'))))
    with service(tag)as h,observe(tag)as u,closing(Life())as pr:
        for k in keys.split(','):
            r=fam[k];cfg=lineup(r['prefix']['room'])
            assert k not in get('south/lock.json')['quarantine']
            for a in arms.split(','):
                guard();path=f'{dst}/{k}-{a}.gz'
                if (OUT/path).is_file():continue
                v=live(h,pr,u,tag,r,a,cfg[a],entry=adapter)
                save(path,v)
                print(dst,k,a,len(v.get('steps',[])),v.get('paid'),v.get('won'),round(v['whole']/1e6),v.get('error','')[:105],flush=True)
def run(tag='v51',dst='strata57',keys='49_5,49_6,60_6',arms='Leaf,Rotate,Tree,Press'):
    ready57();play(tag,dst,keys,prepare,arms)
def prove(w,dst,label,adapter=prepare):
    fam=fresh(AREA);info=get(dst+'/plan.json');rows=[]
    tag=info['tag'];assert pin(executable(tag))==info['proof']
    lastcold.admit=adapter
    from northproof import request
    with service(tag)as h,observe(tag)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        for k in info['keys'].split(','):
            r=fam[k]
            for arm in info['arms'].split(','):
                guard()
                path=OUT/dst/(k+'-'+arm+'.gz');v=get(path)
                assert v['ok'],v.get('error')
                q=lastcold.prove(w,u,r,v,pr,obs)
                head,first,stats=request(h,v,r,k,arm)
                assert stats['decisions']==q['decisions']
                old=get('south/'+path.name)
                row=dict(key=k,arm=arm,room=r['prefix']['room'],tag=tag,source=dst,before=int(old['ok']),**q,
                     d2=head[0]['D2'],d3=head[0]['D3'],raw=stats['raw'],trials=stats['probes'],wall_ms=v['whole']/1e6)
                print(k,arm,row['paid'],row['wins'],row['commands'],row['edges'],flush=True)
                rows.append(row)
    print(len(rows), {x:sum(q[x]for q in rows)for x in 'wins commands edges decisions full_law'.split()})
    table(label+'.csv',rows)
def proof(dst='strata57',label='STRATA'):prove(ready57(),dst,label)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
