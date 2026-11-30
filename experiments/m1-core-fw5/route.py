"""Read-only route and campfire audit, verified against all recorded policy actions."""
from run import *
def prepare():
    src=WORLD/'fw5-build/spire-engine/src/bin/fw5.rs'
    code=src.read_text(encoding='utf8').replace('let mut rest_picks=Vec::new();','let mut rest_picks=Vec::new();let mut route_picks=Vec::new();')
    code=code.replace('if o.run.phase=="RestSite" {rest_picks.push(o.menu[idx].clone());}', '''
        if let RunAction::RestOption{idx:slot}=native_action {
            rest_picks.push(o.run.rest_options[slot].clone());
        }''')
    code=code.replace('        o=next;', '''
        if let RunAction::Move{col:chosen}=native_action {
            if let Some(actual)=next.run.route.last() {
                let mut types=Vec::new();
                let mut complete=true;
                for binding in bindings {
                    if let RunAction::Move{col}=binding {
                        let mut classes=o.run.map.iter().filter(|p|p.0==(*col,actual.1)).map(|p|p.1.as_str());
                        if let Some(k)=classes.next(){
                            if classes.any(|other|other!=k) {complete=false}
                            types.push((*col,k));
                        } else {complete=false}
                    }
                }
                if complete && actual.0==chosen && types.iter().any(|p|p.1=="Elite") && types.iter().any(|p|p.1!="Elite") {
                    route_picks.push(types.contains(&(chosen,"Elite")));
                }
            }
        }
        o=next;''').replace('"rest":rest_picks','"route_picks":route_picks,"rest":rest_picks')
    code=code.replace('let mut skip_resources=vec![];', 'let mut skip_resources=vec![];let mut exposure=Vec::new();').replace('let after=env.observe();','''let after=env.observe();
                        exposure.push(json!([next.run.deck.iter().map(|c|c.kind.as_str()).collect::<Vec<_>>(),
                            next.run.potions,after.run.potions,next.run.relics,after.run.relics]));''').replace('"skip_resources":skip_resources','"skip_resources":skip_resources,"exposure":exposure')
    (src.parent/'fw5_route.rs').write_text(code,encoding='utf8')
def audit():
    out={}
    engine=WORLD/'fw5-build/target/release/fw5_route.exe'
    for label in ('initial','A','B'):
        model,_,_=init(SOURCE if label=='initial' else HERE/label/'latest.pt')
        runner=Runner(engine,WORK/('route-'+label),4)
        model.export(runner.weights)
        for mode in ('greedy','stochastic'):
            with gzip.open(HERE/f'{label}-{mode}.json.gz','rt') as f: original=json.load(f)
            rest=collections.Counter();picked=offered=0
            for off in range(0,len(original),128):
                block=original[off:off+128]
                rows,_=runner.collect([r['job'] for r in block])
                for a,b in zip(block,rows):
                    assert a['actions']==b['actions'] and a['status']==b['status'] and a['components']==b['components']
                    rest.update(b['rest']);picked+=sum(b['route_picks']);offered+=len(b['route_picks'])
            out[f'{label}-{mode}']=dict(rest=rest,elite_chosen=picked,mixed_offers=offered,verified_worlds=len(original))
    write(HERE/'route.json',out)
    model,_,_=init(SOURCE)
    model.export(runner.weights)
    with gzip.open(HERE/'pilot-C.gz','rt') as f: pilot=json.load(f)
    exposures=[]
    for off in range(0,len(pilot),32):
        block=pilot[off:off+32]
        rows,_=runner.collect([r['job'] for r in block])
        for a,b in zip(block,rows):
            assert a['skips']==b['skips'] and a['actions']==b['actions'] and len(a['skips'])==len(b['exposure'])
            exposures.extend(dict(seed=a['seed'],skip=x,deck=ex[0],belt_before=ex[1],belt_after=ex[2],
                relics_before=ex[3],relics_after=ex[4]) for x,ex in zip(a['skips'],b['exposure']))
    save_gz(HERE/'skip-exposure.gz',exposures)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:audit()
