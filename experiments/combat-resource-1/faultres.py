"""Compile operator tests against the frozen matcher, with assertions on."""
from regresource import *
def build(tag):
    import compileplan as b
    ref=b.source('r3')
    assert ref==(b.BASE/'r3/look10.rs').read_bytes()
    def src(_):
        s=b.once(ref.decode(),'    let mut path=plans[best].path.clone();',
            '''    if step==0 {receipt["fault_tests"]=json!(fault_tests(v));}
    let mut path=plans[best].path.clone();''')
        s=b.once(s,'    let spec=&cfg["resource"];','''    let spec=&cfg["resource"];
    let mut swapped;
    let root=if !rm.pending.is_empty(){
        swapped=Driver::from_environment(root.environment().paired_world(mix(step as u64^0x70ebc126a59104dd)));
        let obs=swapped.observe();let q=obs.view();
        assert!(q.combat==v.combat && q.menu==v.menu && q.masked==v.masked && q.run.deck==v.run.deck);
        &swapped
    }else{root};''')
        return (s+'\n'+(HOME/'faults.rs').read_text('utf8')).encode()
    b.source=src
    sys.argv[1]=tag
    b.make(tag)
def test(tag):
    with closing(Connection(tag))as h:
        result={}
        for r in development()[:10]:
            key=r['id']
            x=h.run(r,dict(rule=DEFAULT))
            y=get(f"pilot/r1/{key}.gz")['runs']['link']
            assert x['result']['tape']==y['result']['tape']
            result[key]=front(x)['fault_tests']
        assert max(result.values())==16 and sum(result.values())>=100
        tested={}
        import scoregrid as grid
        f=locked()
        for r in f['rows']:
            d=grid.loadcase(r)
            old=get(f"score/{r['id']}-0.gz")
            case=grid.conditions(d,f)['11']
            x=h.run(r,dict(case,ticket=old['ticket']))
            y=old['runs']['11']
            front(x).pop('fault_tests',None)
            equivalent(x,y)
            assert x['result']['log']==y['result']['log']
            tested[r['id']]=[e['resource']['state']for *_,e in x['result']['log']if e.get('resource',{}).get('phase')=='future']
        assert sum(map(len,tested.values()))>=30
        info(result,save('faults.json',dict(tag=tag,inputs=compileplan.binary(tag),assertions=result,swaps=tested)))
def accepted(tag):
    import scoregrid as grid,csv
    f=locked();t=[]
    with closing(Connection(tag))as h:
        for row in csv.DictReader((DOC/'FUTURE.csv').open(encoding='utf8')):
            ident=row['id'];arm=row['arm'];k=row['col']
            old=get(f"score/{ident}-{k}.gz")
            d=grid.loadcase(old['r'])
            case=grid.conditions(d,f)[arm]
            x=h.run(old['r'],dict(case,ticket=old['ticket']))
            y=old['runs'][arm]
            front(x).pop('fault_tests',None)
            equivalent(x,y)
            assert x['result']['log']==y['result']['log']
            hit,=[s['resource']for *_,s in x['result']['log']if s.get('resource',{}).get('state')=='accept']
            t.append(dict(id=ident,arm=arm,k=k,hit=hit['suggestion'],post=x['result']['settled']))
    assert len(t)==get('audit.json')['scores']['accept']==21
    info(save('accepted.json',dict(tag=tag,rows=t)))
if __name__=='__main__':
    locked();globals()[sys.argv[1]](sys.argv[2])
