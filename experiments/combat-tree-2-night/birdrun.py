"""Revisit the Byrdonis base failure after the Cartesian development run."""
import acidplay as aa
from dosefast import *
import lastcold,northproof
def init():
    w=setup56()
    aa.SKIP=aa.SKIP-{37,101,128}
    return w
def admit62(f):
    w=init();w.wire7.bind7()
    w.ITEMS8[ACID]=53;w.math5.POT_CODE[ACID]=53;w.math5.SINGLE[53]=ACID
    g=begin(f)
    assert g.enemy==121 and g.code[1]==11 and g.x[26]==53
    assert set(g.rel)=={'BurningBlood','ArcaneScroll','Pocketwatch','Anchor'}
    assert set(g.code[3::6])=={0,1,2,3,18,19,26,37,39,41,101}
    assert not(g.sale or g.tangled or g.razor or g.gen or g.pp or g.touch or g.marks or g.variants)
    assert not any(g.x[374:])and g.x[155]==1
    g.x[37]=g.x[75]=g.x[80]=g.x[132]=1
    g.x[377]=197;g.triple=True;g.init=(*g.init[:3],*g.x)
    return g
def group():
    return lineup('Elite')|{k:v for k,v in roster().items()if k in ('Class','Dose','Pack')}
def run(tag='v62',dst='bird1',arms='Leaf,Tree,Rotate,Press,Class,Dose,Pack'):
    w=init();k='25_4';r=fresh()[k]
    keep(dst+'/plan.json',dict(tag=tag,keys=k,arms={a:asdict(group()[a])for a in arms.split(',')},code=pin(HOME/'birdrun.py')))
    for a in arms.split(','):
        guard();path=f'{dst}/{k}-{a}.gz'
        if (OUT/path).exists():continue
        with service(tag)as h,observe(tag)as u,closing(Life())as pr:
            v=live(h,pr,u,tag,r,a,group()[a],entry=admit62)
            save(path,v)
            print(k,a,v.get('paid'),v.get('won'),round(v['whole']/1e6),[i for i,t in enumerate(v.get('steps',[]))if t['a']==82],flush=True)
            if not v['ok']:print(v.get('trace','?')[-610:])
def proof(dst='bird1',label='BIRD'):
    w=init();rows=[];s=get(dst+'/plan.json');tag=s['tag']
    r=fresh()['25_4'];lastcold.admit=admit62
    with service(tag)as h,observe(tag)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        for arm in s['arms']:
            v=get(dst+'/25_4-'+arm+'.gz')
            assert v['ok'],v.get('error')
            q=lastcold.prove(w,u,r,v,pr,obs)
            head,_,stats=northproof.request(h,v,r,'25_4',arm)
            assert stats['decisions']==q['decisions']
            seen=[t['frame']['board']['hand'][-3:]for t in v['steps']if t['a']==82]
            rows.append(dict(key='25_4',arm=arm,tag=tag,**q,grant=','.join(c['kind'] for cards in seen for c in cards),
               d2=head[0]['D2'],d3=head[0]['D3'],raw=stats['raw'],trials=stats['probes'],wall_ms=v['whole']/1e6))
    table(label+'.csv',rows)
    print(len(rows),sum(r['commands']for r in rows))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
