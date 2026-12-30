"""Post hoc intervention on the ordering of the local rule check.
Additional version, original binaries and registered comparisons unchanged."""
from orderss import timing,once,build,price_order
from sumss import *
def instrument():
    v=timing()
    t=v['wide12.rs']
    t=once(t,'let first=if priority==2 && t>0 && pool[0].0==1000000{1}else{0};','let first=0usize;')
    t=once(t,"// In the second policy try the current turn's free stop first.",
      "// Each mode with advice checks the suggested play first.")
    t=once(t,'    let mut pool:Vec<(i32,usize,Binding,Option<LabelSS>)>=vec![];',
        '''    let advice=if priority==2 && left==3 && !ready_to_suggest_ss(advice,|kind,level,cost|
            b.hand.iter().filter(|x|x.kind==kind && x.level as i32==level && x.cost==cost).count()){
                &[][..]
            }else{advice};
    let mut pool:Vec<(i32,usize,Binding,Option<LabelSS>)>=vec![];''')
    v['wide12.rs']=t+'\n'+(HOME/'requirement.rs').read_text('utf8')
    return v
def audit():
    pin=get('bin/route2/pin.json')
    folder=OUT/'bin/route2'
    assert digest(folder/'tree9.exe')==pin['exe']
    for k,h in pin['generated'].items():assert digest(folder/k)==h
    test=Counter()
    for f in sorted((OUT/'order/sufEdge').glob('*.gz')):
        for a in read(f)['arms']:
            for _,_,_,_,visited,plans,c in a['rows']:
                assert c==sum(visited)
                test['rule_checks']+=c
    assert test['rule_checks']>0
    old=OUT/'order/locHold'
    files=sorted((OUT/'order/sufHeld').glob('*.gz'))
    assert len(files)==len(list(old.glob('*.gz')))==368
    for f in files:
        before=read(old/f.name);after=read(f)
        assert before['hash']==after['hash']and after['tag']=='route2'
        for a,b in zip(before['arms'],after['arms'],strict=True):
            assert a['j']==b['j']and a['path']==b['path']
            test['laws']+=1
            for z,q in zip(a['rows'],b['rows'],strict=True):
                assert z[:3]==q[:3]
                if z[2]!=2:
                    assert z[4:]==q[4:]
                    test['controls']+=1
                if q[:3]==[1,8,2]and f.stem=='w0072Boss-2' and b['j']==1:
                    test['recovery']=int(q[5][5]==[5,1])
                    test['tries']=q[4][5]
                    assert 0<=test['tries']<=8
    assert test['laws']==654 and test['controls']==654*12*3
    rows=price_order('sufHeld',False)
    assert rows==get('score/sufHeld-order.gz')['rows']
    summary=[]
    for cap in (4,6,8,12,16,24):
        base=[v for v in rows if v['cap']==cap and v['mode']==0]
        carry=[v for v in rows if v['cap']==cap and v['mode']==1]
        for m,mode in enumerate(['direct','carry','requires']):
            group=[v for v in rows if v['cap']==cap and v['mode']==m]
            total=lambda table,key:sum(v[key]for v in table)
            n=total(group,'truth');hits=total(group,'found')
            assert len(group)==654
            pairs=[]
            for root,x,y in zip(base,carry,group,strict=True):
                assert all(root[k]==x[k]==y[k]for k in ('key','donor','j','truth'))
                pairs.append(dict(donor=y['donor'],gain=y['found']-x['found'],msdelta=(y['cost']-x['cost'])*1e-6))
            entry=dict(edges=cap,mode=mode,laws=len(group),possible=fmt(n),found=fmt(hits),share=fmt(hits/n,6),
                 helped=fmt(total(group,'improve')),hurt=fmt(total(group,'loss')),calls=total(group,'edges'),
                 ms=fmt(total(group,'cost')/1e6),**interval(pairs,'gain'),**interval(pairs,'msdelta'))
            summary.append(entry)
    output('SUFFIX',summary)
    test['pin']=digest(folder/'pin.json')
    test['sheet']=digest(DOC/'SUFFIX.csv')
    info(test)
    if not (OUT/'verify/suffix.json').is_file():save('verify/suffix.json',dict(test))
    else:assert get('verify/suffix.json')==dict(test)
if __name__=='__main__':
    if sys.argv[1]=='make':build('route2',instrument())
    else:audit()
