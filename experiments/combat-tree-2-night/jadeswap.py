"""Order-independent 2^4 switch experiment on visible turn boundaries: same stream."""
from jade import *
def run(dst='jade-mix',tag='w5'):
    import badlands
    w=initjade()
    r=fresh(AREA)['51_7'];arms=lineup('Boss')
    keep(dst+'/lock.json',dict(tag=tag,key=r['key'],masks=list(range(16)),basis='Press on Turn2/3/4/later if bit set, else Leaf. First common Press.'))
    old=match8.open_live;match8.open_live=clock
    base=badlands.quote2
    try:
        with service(tag)as h,observe(tag)as u,closing(Life())as pr:
            for mask in range(16):
                guard();file=f'{dst}/{mask}.gz'
                if (OUT/file).is_file():continue
                which=[];turn=1
                def call(hp,hand,cfg,flags,state):
                    nonlocal turn
                    arm='Press'if turn==1 or mask & (1<<min(turn-2,3))else 'Leaf'
                    y=base(hp,hand,arms[arm],flags,state)
                    d=decode(y)
                    which.append((arm,turn))
                    turn+=int(d['word'].to_bytes(d['length'],'little')[-1]==0)
                    return y
                badlands.quote2=call
                v=live(h,pr,u,tag,r,'switch',arms['Press'],entry=gate)
                assert v['ok'],v.get('error')
                assert [q[1] for q in which]==[v['steps'][q['index']]['turn']for q in v['calls']]
                save(file,dict(v,policy=which))
                print(mask,v['won'],v['paid'],len(v['steps']),flush=True)
    finally:match8.open_live=old;badlands.quote2=base
def check(dst='jade-mix',tag='w5',title='JADE-MIX'):
    w=initjade();r=fresh(AREA)['51_7'];arms=lineup('Boss')
    lastcold.admit=gate;rows=[]
    with service(tag)as h,observe(tag)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        for mask in range(16):
            guard();v=get(f'{dst}/{mask}.gz')
            if mask in (0,15):assert v['steps']==get('jade2/51_7-'+('Leaf'if not mask else'Press')+'.gz')['steps']
            row=lastcold.prove(w,u,r,v,pr,obs)
            series={}
            for ix,((a,t),c)in enumerate(zip(v['policy'],v['calls'],strict=True)):
                s=v['steps'][c['index']]['s']
                y=quote2(h,v['initial'],arms[a],0,s)
                assert y['F']==c['offers'] and decode(y)['j']==c['d']['j']
                series.setdefault(t,[]).extend(c['d']['word'].to_bytes(c['d']['length'],'little'))
            rows.append(dict(mask=mask,T2=mask&1,T3=mask>>1&1,T4=mask>>2&1,rest=mask>>3,**row,
                             segments=' / '.join(' '.join(map(str,q))for q in series.values())))
    table(title+'.csv',rows)
    for j in range(4):
        difference=[v['paid']-rows[i+(1<<j)]['paid']for i,v in enumerate(rows)if not(i>>j&1)]
        print(j,difference,sum(difference)/8)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
