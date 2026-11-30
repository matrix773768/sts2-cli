"""Exercise the actual compiled reward path on controlled terminal fixtures."""
from run import *
def prepare():
    root=WORLD/'fw5-build/spire-engine/src/bin'
    code=(root/'fw5.rs').read_text(encoding='utf8').replace('use spire_engine::','use crate::')
    for name in ('fw4_rest.inc','fw4_features.inc'):
        fixture='terminal_'+name
        (root/fixture).write_text((root/name).read_text().replace('spire_engine::','crate::'))
        code=code.replace(name,fixture)
    code=code.replace('let mut env=Environment::new(job.seed);','''let mut env=Environment::new(job.seed);
    let act=(job.rng%3+1) as u8;
    env.rm.debug_park_at_act_entrance(act,0).unwrap();
    let map=env.rm.run_state.current_act_map.as_ref().unwrap();
    let boss=map.point(map.boss.unwrap()).coord;
    let prev=map.points_in_row(boss.row-1)[0].coord;
    env.rm.debug_place_on_map(act,prev,vec![prev],prev.row,0).unwrap();
    env.rm.debug_set_player(Some(500),Some(500),None);''')
    code=code.replace('let mut next=env.observe();','''if !combat && env.rm.phase()==sts2_core::run_manager::Phase::Combat {
            let c=env.rm.combat.as_mut().unwrap();
            for uid in &c.enemy_uids {
                let enemy=c.creatures.iter_mut().find(|creature|creature.id==uid.0).unwrap();
                enemy.current_hp=1;
            }
        }
        let mut next=env.observe();''')
    (root/'fw5_terminal.rs').write_text('include!("../lib.rs");\n'+code,encoding='utf8')
def test():
    exe=WORLD/'fw5-build/target/release/fw5_terminal.exe'
    runner=Runner(exe,WORK/'terminal-fixtures',1)
    model,_,_=init(SOURCE);model.export(runner.weights)
    jobs=[dict(job(81000001,i,task=t,mode='greedy' if i==2 else 'root'),contract='repair') for i in range(3) for t in ('A','C')]
    # Unique RNG keys matter to the ordinary sharded collector.
    for idx,j in enumerate(jobs):j['rng']+=3*(idx+1)
    rows,_=runner.collect(jobs)
    proof=[]
    for r in rows:
        act=r['rng']%3+1
        expected=[0.,0.,0.,0.]
        expected[act-1]=[.1,.3,.5][act-1]
        if act==3:expected[3]=1.
        assert np.allclose(r['components'][1:],expected,atol=1e-7)
        assert r['status']==('Victory' if act==3 else 'BattleVictory')
        assert not r['skips'] and r['boss_seen']==r['boss_pass']
        proof.append(dict(task=r['task'],act=act,passes=r['boss_pass'],components=r['components'],status=r['status'],decisions=len(r['actions'])))
    write(HERE/'terminal-fixtures.json',proof)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:test()
