"""P live CPU and original tape proof on newly authorized natural entries."""
from dock2 import *
from acquire import human
from source import blocked
def protected(r):
    return blocked(dict(cards={v['kind']for v in r['frame']['deck']},pots=r['frame']['board']['potions']))
def screen(f):
    return [k for k,r in f.items()if protected(r)]
class Reference:
    def __init__(self,u,cfg,dir):
        self.c=u;self.cfg=cfg;self.host=dir.relative_to(OUT).as_posix()
        host=u.lab.live.nv.LAB
        self.original=host.run
        def one(q,*a,**kw):
            result=self.original(q,*a,**kw)
            if q.get('por_entry'):
                assert self.last is None
                self.last=stamp()
            return result
        host.run=one
    def battle(self,r):
        assert not protected(r)
        self.last=None
        b=r['prefix']
        start=stamp()
        test=self.c.battle(b,self.cfg)
        finish=stamp()
        assert self.last and test['verified']and test['verification']=='FULL'
        timing=duration(start,self.last)
        assert 0<test['wall']<=timing['wall']*1e-9+.0001
        w=test['world']
        assert w['por']['cap']==192 and w['por']['counts'][0]==0
        assert w['status']in ['BattleVictory','Boss1Clear','Death'] and all(v['stats']['steps']<=192 for v in w['search_log'])
        assert w['status']!='Boss1Clear' or b['room']=='Boss'
        return dict(arm='P',ok=True,won=w['status']!='Death',whole=timing['wall'],cpu=timing['cpu'],proof_time=finish[0]-self.last[0],engine=test['wall'],
            actions=len(w['tape']),search=sum(v['stats']['steps']for v in w['search_log']),tape=w['tape'],
            settled=w['settled'][0]['hp'],proof=sha(self.c.lab.encode(test['proof'])),host=self.host)
def inspect(r,rec,probe):
    p=r['prefix']
    frames=probe(seed=p['seed'],prefix=p['prefix'],init=True,actions=rec['tape'])
    assert frames[0]==r['frame']and len(frames)==len(rec['tape'])+1
    assert rec['settled']==frames[-1]['settled']and (rec['settled']>0)==rec['won']
    paid=[sum(max(0,a-b)for a,b in f['paid'])for f in frames[1:]]
    actions=[frame['detail'][i]for frame,i in zip(frames[:-1],rec['tape'],strict=True)]
    assert [f['index']for f in frames[1:]]==rec['tape']
    return dict(fees=paid,paid=sum(paid),drink=sum(a.startswith('DrinkPotion')for a in actions),
       discard=sum(a.startswith('DiscardPotion')for a in actions),projection=[sha(raw(f))for f in frames])
def test():
    fam=fresh()
    print('protected',screen(fam))
    w=projector()
    import gates8
    with human()as info,closing(gates8.Probe('g3'))as probe:
        p=Reference(*info)
        for k in ['0_2','0_7','5_8','28_5']:
            r=fam[k]
            v=p.battle(r)
            v.update(inspect(r,v,probe))
            print(k,v['won'],v['paid'],v['drink'],v['whole']/1e6,flush=True)
            save('natural-price/'+k+'.gz',v)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
