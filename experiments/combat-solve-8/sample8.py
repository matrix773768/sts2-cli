"""Build-only communication test. Construction/public strata, never actions, outcomes or timing."""
from scope8 import *
def sample(tag='m22a',label='early',without=()):
    arms=read(Z/'donors.gz');rows=preflight()
    pool=[]
    for r,a,v in zip(rows,read(Z/'scan'/f'{tag}.gz')['rows'],read(Z/'census.gz'),strict=True):
        if v['hold'] or not a['menu'] or v['donor']in without:continue
        assert r['donor']not in arms['reserved'] and key(r)==v['id']==a['key']
        pool.append(v)
    seen=set();unique=set();out=[]
    def pick(room,rule,op):
        candidates=[v for v in pool if v['room']==room and v['donor']not in seen and op(v)]
        if not candidates:raise ValueError(rule)
        v=min(candidates,key=lambda v:(v['prior'],v['area']in unique,sha(raw(['S8-dev',label,rule,v['id']]))))
        unique.add(v['area']);seen.add(v['donor'])
        out.append(dict(key=v['id'],room=room,rule=rule,rank=v['rank'],area=v['area'],donor=v['donor'],old=not v['bars']))
    pick('Normal','warm',lambda v:v['targets']==1 and not v['bars'] and len(v['deck'])<=14)
    fresh=lambda v:bool(v['bars'])
    in_deck=lambda v,names:any(c.rstrip('+')in names for c in v['deck'])
    pick('Normal','single',lambda v:v['targets']==1 and fresh(v))
    pick('Normal','pair',lambda v:v['targets']==2 and fresh(v))
    pick('Normal','draw',lambda v:in_deck(v,{'BattleTrance','PommelStrike','Offering','ShrugItOff','Pillage'}))
    pick('Normal','crowd',lambda v:v['targets']>=3 and v['area']!='TWO_TAILED_RATS_NORMAL')
    pick('Normal','generation',lambda v:bool(set(v['pots'])&{ATT,PP})or BL in v['extra'])
    pick('Normal','cross',lambda v:len(v['bars'])>=3 and len(v['deck'])>=14)
    pick('Normal','power',lambda v:in_deck(v,{'Inflame','RuptureCard','JuggernautCard','DemonFormCard','InfernoCard','StampedeCard'}))
    pick('Normal','queue',lambda v:in_deck(v,{'Havoc','Headbutt','NeowsFury','Brand','DaggerThrow','Cascade','Cinder'}))
    pick('Normal','rats',lambda v:v['area']=='TWO_TAILED_RATS_NORMAL')
    pick('Weak','prior',lambda v:not fresh(v))
    pick('Weak','new',fresh)
    pick('Weak','layered',lambda v:len(v['bars'])>=2)
    save('schedule/'+label+'.json',dict(scan=tag,rows=out,order=['PWA','WAP','APW']))
    print([(v['rule'],v['area'][:12],v['rank'])for v in out])
if __name__=='__main__':sample(*sys.argv[1:])
