"""Retest every development hard encounter and all five streams for the
interrupted-death mechanism. Case selection here affects regression only."""
from hub7 import *
from f7_projector import launch,version
from play7 import run1
from delivery7 import expand
import truth7
def start():
    group=[r for r,b in panel('hard')if b['enc']=='WATERFALL_GIANT_BOSS']
    assert len(group)==10
    pack('interrupted',group)
    stamp('INTERRUPT',dict(reason='Native HP >= Creature::is_beaten_sentinel threshold cannot be projected as a demand. Deactivate demand hint on that comparison only. Continue all native pricing. Unchanged menu and thresholds.',
        plan='Replay all 226 development hard entries plus four extra internal streams on the ten affected opponent fights. One offline forced-prefix regression for the original failing comparison.',
        old='G_full_mix_2_3_0 and named seeds remained in PHASE4B. Check the impact of the change in a separate table.'),
        extra=[H/'beforeProtection.json',H/'failures/checkExchange.json',H/'interrupted.gz',D/'PHASE4B.json'],
        modules=['f7_projector.py','phase7.py'])
def go():
    checkpins('INTERRUPT')
    rows=panel('hard')
    names={r['id']for r,b in panel('interrupted')}
    ref=get(W/'crossover/3/w0711Boss.gz')
    with closing(launch('quick1'))as e:
        def execute(folder,m,r,b,offline=None):
            return run1(e,r,b,m,version(m),W/folder/m/(r['id']+'.gz'),offline)
        execute('special7','Plan',ref['case'],ref['b'],ref['offline'])
        for i,(r,b)in enumerate(rows):
            execute('phase7','Plan',r,b)
            if r['id']in names:
                for j in range(1,5):execute('morePhase','Plan'+str(j),r,b)
            if i%20==0:print('phase',i,flush=True)
            pulse('coverage7')
        log(H/'jobs/phaseplay.json',dict(entries=len(rows),only=len(names),identity=e.identity(),end=pulse('phaseend')))
def check():
    truth7.run('phaseVerify','hard','phase7/Plan')
    truth7.run('extraVerify','interrupted','morePhase/Plan1,Plan2,Plan3,Plan4')
    z=get(W/'special7/Plan/w0711Boss.gz')
    with closing(pv.Verify())as p:
        cold=truth7.cold(p,entry(z['case'],p.probe),z['b'],z)
        counts=truth7.validate_native(z,cold)
        log(W/'specialVerify/plan.gz',cold)
        assert counts['interruptedPhase']>0
    print('offline regression',counts['interruptedPhase'],flush=True)
    rows=[]
    for name,label,raw in [('phaseVerify','phase7','hard'),('extraVerify','morePhase','interrupted')]:
        for result in get(H/'jobs'/(name+'_0_0.json'))['results']:
            id=result['id'];m=result['mode'];seed=m[4:]or'0'
            z=get(W/label/m/(id+'.gz'))
            prev=get(W/('mix'+seed)/expand(m)/(id+'.gz'))
            assert z['cfg']==dict(prev['cfg'],forecast_guard=True)
            a,hp,v,end=truth7.lens(z);b,y,win,_=truth7.lens(prev)
            count=result['metrics'].get('interruptedPhase',0)
            if not count:
                assert result['hp']==y and a==b
                assert truth7.stable(z['result']['world']['search_log'])==truth7.stable(prev['result']['world']['search_log'])
            rows.append(dict(id=id,cell=z['case']['cell'],stream=seed,skipped=count,changed=int(a!=b),old=y,safe=hp,delta=hp-y))
    table('PHASE',rows)
    print(len(rows),sum(r['skipped']for r in rows),sum(r['changed']for r in rows),sum(r['delta']for r in rows))
if __name__=='__main__':dict(start=start,run=go,check=check)[sys.argv[1]]()
