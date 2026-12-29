"""Fresh restorations, interleaved P and independent engine checks. No previous controller in policy calls."""
from run8 import *
from plan8 import *
sys.path.insert(0,str(HERE.parent/'combat-tree-2-night'))
import acquire as ac
t=ac.base()
import gates8 as g,human2 as h
from clocks8 import stamp,duration
ac.OUT=h.OUT=OUT
h.stamp=stamp;h.duration=duration
def slim(w,i):
    e=w['ov_fights'][i];a=w['settled'][i];n=e['step']
    assert a['entry_step']==n and e['enc']==a['enc']
    return dict(seed=w['world'],act=e['entry']['act'],enc=e['enc'],room=e['room'],floor=e['floor'],boss=a['boss'],
        entry=a['entry'],public=e['entry'],prefix=w['tape'][:n],idx=i,expected={k:a[k]for k in ('floor','enc','room','boss','before')},
        hash=sha(raw([w['world'],w['tape'][:n]])))
def hdr(b):return dict(seed=b['seed'],prefix=b['prefix'])
def from_p2(probe,group,p):
    assert group=='dev'or group=='fixed'and (OUT/'freeze.json').is_file()
    i,j=p;z=get(f'p2/{group}/{i:04}.gz');b=slim(z['world'],j)
    f,=probe(**hdr(b),init=True)
    assert f['enc'][:2]==[b['enc'],b['room']] and f['board']['hp']==b['entry'] and f['deck']==b['public']['deck']
    return dict(prefix=b,frame=f,public=g.sha(g.raw(f)),donor=sha(z['master'].encode())[:16],new_origin=group)
class Verify:
    def __init__(self):
        self.buf=ExitStack()
        self.c,self.cfg,self.dir=self.buf.enter_context(ac.human())
        self.probe=self.buf.enter_context(closing(g.Probe('g3')))
        self.nv=self.c.lab.live.nv
        self.lab=self.nv.LAB
        self.ref=h.Reference(self.c,self.cfg,self.dir)
    def close(self):self.buf.close()
    def battle(self,b,cfg):
        self.test=self.c.battle(b,cfg)
        return self.test
    def original(self,r):
        assert not h.protected(r)or r.get('new_origin')in ('dev','fixed')
        self.ref.last=None
        start=stamp();z=self.battle(r['prefix'],self.cfg);stop=stamp()
        assert self.ref.last and z['verified'] and z['verification']=='FULL'
        timing=duration(start,self.ref.last);w=z['world']
        assert w['por']['cap']==192 and w['por']['counts'][0]==0
        assert w['status']in ('BattleVictory','Boss1Clear','Boss2Clear','Death') and all(s['stats']['steps']<=192 for s in w['search_log'])
        assert z['proof']['actual']and z['proof']['outside']
        v=dict(arm='P',won=w['status']!='Death',whole=timing['wall'],cpu=timing['cpu'],proof_time=stop[0]-self.ref.last[0],
            engine=z['wall'],policy_ns=z['policy_ns'],tape=w['tape'],settled=w['settled'][0]['hp'],proof=z['proof'],
            steps=[q['stats']['steps']for q in w['search_log']],status=w['status'])
        check=time.perf_counter_ns()
        v.update(h.inspect(r,v,self.probe))
        v['g3_ns']=time.perf_counter_ns()-check
        v['proof_time']+=v['g3_ns']
        return v
    def independent(self,r,u):
        # Three proof binaries check native binding and settlement, lifted tape, and run boundary.
        start=time.perf_counter_ns();b=r['prefix'];tape=u['tape'];n=len(b['prefix'])
        job=dict(self.nv.fight_job(b['seed'],b['prefix'],b['expected']),act=b['act'])
        full=b['prefix']+tape
        a,=self.lab.proof.check([dict(job,search=False,open=True,audit_root=False,paired_audit=tape)])
        assert a['status']=='verified'and len(a['actions'])==len(tape)
        assert a['hp']==u['settled']and a['win']==u['won']and a['entry']==b['entry']
        v,=self.lab.act_proof.check([dict(seed=b['seed'],native_tape=full)])
        assert v['entries'][-1]==[n,b['floor'],b['enc'],b['room'],b['boss'],b['entry']]
        assert v['settlements'][-1]==[len(full)-1,u['settled']]
        assert [x for x in v['actions']if x[0]>=n]==[[n+i,j]for i,j in enumerate(tape)]
        end,=self.lab.boundary_proof.check([dict(seed=b['seed'],act2_replay=full)])
        assert end['steps']==len(full)and end['death']==(not u['won'])
        from scope8night import live
        def observe(**q):
            frames=self.probe(**q)
            u['mechanism']=live(frames)
            return frames
        z=h.inspect(r,u,observe)
        assert a['potions']==z['drink']
        if 'rows'in u:
            assert [q['a']for q in u['rows']]==tape
            assert [sum(max(0,x-y)for x,y in q['paid'])for q in u['rows']]==z['fees']
            assert (u['drinks'],u['discards'],u['paid'])==(z['drink'],z['discard'],z['paid'])
        if 'math'in u:
            x=u['math'];assert x['paid']==z['fees']
            assert len(x['law'])==len(tape)and all(0<p<=q for p,q in x['law'])
        u.update(z,proof=dict(binding=a,trace=v,boundary=end),proof_time=time.perf_counter_ns()-start)
def test():
    plan=cohort('dev',192)
    with closing(Verify())as v,closing(Host('pilot'))as native:
        for k in CELLS:
            r=from_p2(v.probe,'dev',plan[k][0])
            z=v.original(r)
            start=stamp()
            x=native.ask(**hdr(r['prefix']),cfg=PILOT)
            y=duration(start,stamp())
            x.update(tape=[q['a']for q in x['rows']],settled=x['hp'],whole=y['wall'],cpu=y['cpu'])
            v.independent(r,x)
            info('proof',k,z['settled'],x['settled'],round(z['whole']/1e6),round(x['whole']/1e6),z['paid'],x['paid'])
            save(f'probes/{time.time_ns()}.gz',orjson.dumps(dict(cell=k,p=z,t=x)))
if __name__=='__main__':test()
