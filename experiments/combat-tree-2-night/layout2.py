"""Separate follow-up builds for alternate pile encodings. Do not modify frozen tests/hosts."""
import transfer2
from orchard import *
from make2 import patch,b,local
import re
from concurrent.futures import ThreadPoolExecutor
SUPPORT={'w4':'wheel55','w5':'jade2','w6':'rapids3','h2':'hello4','hx2':'hx-c','hn2a':'hn-c','jn1':'jn-c'}
def port(files,hello):
    # Strong precondition checks before any indexing. The external 2-foe
    # mini API isn't used by TREE but its adapter must use logical counts.
    y=files['api.rs']
    y=patch(y,'        self.check_table(version)?;', '''        if self.n>TYPES{return Err(Fault::Limit)}
        self.check_table(version)?;''')
    y=patch(y,'(self.n < TYPES && (hand | bag) >> (8 * self.n) != 0)',
         '(self.n..TYPES).any(|j|count(hand|bag,j)>0)')
    y=patch(y,'v.to_le_bytes().into_iter().map(u16::from).sum::<u16>()',
        '(0..TYPES).map(|k|count(v,k)as u16).sum::<u16>()')
    if hello:
        y=patch(y,'if !seeded(self){', 'if self.n>TYPES || self.cards[..self.n].iter().any(|c|c.kind==253) || !seeded(self){')
    files['api.rs']=y
    y=files['ordered.rs']
    y=patch(y,'    let n=s.x[LENGTH]-1;', '    assert!(j<16,"order memory is four bits");\n    let n=s.x[LENGTH]-1;')
    y=patch(y,'let j=want.trailing_zeros() as usize/8;', 'let j=(0..TYPES).find(|&i|count(want,i)>0).unwrap();')
    y=patch(y,'''let j=if reverse{15-todo.leading_zeros() as usize/8}else{todo.trailing_zeros() as usize/8};
        todo &= !(255*one(j));''','''let hit=|&k:&usize|count(todo,k)>0;
        let j=if reverse{(0..TYPES).rev().find(hit)}else{(0..TYPES).find(hit)}.unwrap();
        todo-=u128::from(count(todo,j))*one(j);''')
    files['ordered.rs']=y
    files['aqua.rs']=patch(files['aqua.rs'],'(17,1,257,0)','(17,1,one(0)+one(1),0)')
    y=files['tests.rs']
    y=patch(y,'    g.n = 17;','    g.n = TYPES + 1;')
    y=patch(y,'    g.n = 16;\n    assert_eq!(generation_capacity(&g), Err(Fault::Limit));',
         '    g.n = TYPES;\n    assert_eq!(generation_capacity(&g), Err(Fault::Limit));')
    y=patch(y,'    g.n = 15;\n    assert!(generation_capacity(&g).is_ok());',
         '    g.n = TYPES - 1;\n    assert!(generation_capacity(&g).is_ok());')
    y+='\n'+local('fields')
    if hello:
        y+='\n'+local('deny_h')
        z=files['dealing.rs']
        z=patch(z,'&[169,173]','&[204,208]')
        z=patch(z,'play(&g,m.state,173)','play(&g,m.state,208)')
        z=patch(z,'&[173,174]','&[208,209]')
        z=patch(z,'let mut b=31*one(24);','let mut b=u128::from(max_h(24))*one(24);')
        files['dealing.rs']=z
    files['tests.rs']=y
    files['generation.rs']+='''
#[test]
fn no_retirement_while_slots_exist(){
    let mut g=Game{n:16,enemy:201,..Game::default()};
    g.cards[15]=Card{kind:OFFER,up:1,energy:0,hit:0,block:0,target:0};
    g.cards[13]=result_at(73).unwrap();
    let mut s=State::default();s.x[ROOM]=201;s.x[CURSE]=1;s.x[0]=150;s.x[LENGTH]=245;
    for h in [one(15),0]{
        s.h=h;
        assert_eq!(gift_slot(&g,&s,result_at(73).unwrap()),Ok(13));
        assert_eq!(gift_slot(&g,&s,result_at(70).unwrap()),Ok(16));
    }
    g.n=TYPES;
    assert_eq!(gift_slot(&g,&s,result_at(70).unwrap()),Err(Fault::Limit));
}
'''
def stage(k,dst):
    ref=OUT/k
    v=get(ref/'build.json')
    assert digest(ref/'full.exe')==v['binary']and digest(ref/'experiment.rs')==v['source']
    assert {n:digest(ref/'engine'/n)for n in v['lib']}==v['lib']
    d=OUT/dst/k
    if (d/'status.json').exists():return get(d/'status.json')
    files={n:(ref/'engine'/n).read_text('utf8')for n in v['lib']}
    hello='hello'in v['tags'];port(files,hello)
    for key,s in files.items():save(d/'engine'/key,s.encode())
    save(d/'experiment.rs',(ref/'experiment.rs').read_bytes())
    b.compile_one(d,'tests',['--test','--crate-name','combat_math_engine','--cfg','feature="meter"',d/'engine/lib.rs','-o','tests.exe'])
    p=subprocess.run([d/'tests.exe','--test-threads=1'],stdout=-1,stderr=-2,cwd=d)
    save(d/'results.txt',p.stdout)
    s=p.stdout.decode('utf8','replace')
    misses=re.findall(r'(?m)^test ([^ ]+) \.\.\. FAILED',s)
    print(k,misses,flush=True)
    m=re.search(r'(\d+) passed; (\d+) failed; (\d+) ignored; .*?(\d+) filtered out',s)
    assert m and len(misses)==int(m[2]) and int(m[3])+int(m[4])==0
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',d/'engine/lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    inputs=0;roots=set();asks=0;obs=0
    with service(d)as h:
        for f in sorted((OUT/SUPPORT[k]).glob('*.gz')):
            if f.stem.startswith('44_6-'):continue
            r=get(f)
            if not isinstance(r,dict)or r.get('build')!=k or not r.get('ok')or not r.get('calls'):continue
            start=r['initial']
            assert len(start['state'])==387
            assert start['code'][0]!=200
            kinds=start['code'][3::6]
            assert 214 not in kinds and (not hello or 253 not in kinds)
            for item in r['steps']:
                st=item['s'];obs+=1
                assert not (st[380]==200 and st[386])
            inputs+=1;roots.add(r['key'])
            for y in r['calls']:
                x=quote2(h,start,Setup(**r['cfg']),0,r['steps'][y['index']]['s'])
                assert x['F']==y['offers']
                q=decode(x)
                assert all(q[z]==y['d'][z]for z in ['quote','word','length','fee','draw','turn','j','sampled'])
                asks+=1
    assert inputs>0 and obs>=asks>0
    expected={'generation::use_retired_slot'}
    if hello:expected.update(['dealing::wide_tests::wide_split','tests::forced_random_never_opens_a_player_turn',
                 'tests::invalid_and_limit_are_distinct','tests::revisit_choice_with_no_repayment','tests::tickets_are_immutable_and_cancel_on_death'])
    assert set(misses)==expected,(k,misses)
    result=dict(tag=k,tests=int(m[1])+int(m[2]),passed=int(m[1]),failed=int(m[2]),fails=' '.join(misses),
                label=SUPPORT[k],roots=len(roots),traces=inputs,commands=obs,quotes=asks)
    print(k,inputs,obs,asks,flush=True);save(d/'status.json',result);return result
def run(dst='abi2',workers='1',names=','.join(SUPPORT)):
    with ThreadPoolExecutor(int(workers))as t:
        rows=list(t.map(lambda k:stage(k,dst),names.split(',')))
    if len(rows)==7:table('LAYOUT.csv',rows)
if __name__=='__main__':run(*sys.argv[1:])
