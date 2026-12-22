"""Mechanical independent replay of precommitted predictions and two raw result streams."""
from lab import *
def verify():
    root=D/'native';old=E/'grm-4/main'
    z=js('native-lock.json')
    assert all(fh(k)==v for k,v in z['code'].items())
    assert z['forecast']==fh(root/'forecast.gz')and z['total']==1536
    assert z['engines']==[fh(old/('trace'+str(i)+'.exe'))for i in (0,1)]
    assert z['source']==fh(R/'docs/grm-4/micro4.rs')
    cases=unpack(root/'forecast.gz')
    tab={r['card']:r for r in readtab('native-transfer')}
    assert set(cases)==set(tab)
    proof={};tested=[];details=[];seeds=set()
    stamp=Path('native-lock.json').stat().st_mtime_ns
    for name,case in cases.items():
        raw0=[]
        for i in (0,1):
            f=root/(name+str(i)+'.gz')
            assert f.stat().st_mtime_ns>=stamp
            proof[f.name]=fh(f)
            raw0.append(unpack(f))
        assert raw0[0]==raw0[1]and len(raw0[0])==128
        values=[];mistakes=[]
        for j,states in enumerate(raw0[0]):
            cmd=case['commands'][j]
            a,h,g,ex,s,d,f,m,armor,hp=case['public'][j]
            assert [s,d,f,m,armor,hp]==[0,0,cmd[9],0,cmd[6],cmd[5]]
            assert [case['pred'][k][j] for k in ('single','matched')]==([0,0] if a>=armor+hp else [g+f,g+ex*f])
            form=case['forms'][cmd[-1]%2]
            assert a==form['attack']and g==form['block']and ex==form['exhaust']
            if j%2==0:
                nextcmd=case['commands'][j+1]
                assert cmd[9]==0 and nextcmd[9]>0 and cmd[:9]+cmd[10:]==nextcmd[:9]+nextcmd[10:] and cmd[0]not in seeds
                seeds.add(cmd[0])
            assert states[0][:10]==[0,cmd[2],cmd[3],cmd[4],hp,armor,0,0,f,0]
            if not states[0][18]&1:
                assert len(states)==1
                values.append(None);continue
            assert len(states)==2
            before,after=states
            delta=after[2]-cmd[3];numbers=[]
            for k in range(23,len(after),4):
                if after[k]==-401:break
                if after[k+1]==3:numbers.append(after[k+3])
            assert sum(numbers)==delta and after[0]==1
            values.append(delta)
            if delta!=case['pred']['matched'][j]:
                mistakes.append(j)
                details.append(dict(card=name,id=j//2,side=j%2,command=' '.join(map(str,cmd)),visible=repr(case['public'][j]),single=case['pred']['single'][j],matched=case['pred']['matched'][j],observed=delta,raw_events=' '.join(map(str,after[23:after.index(-401,23)]))))
        assert values==unpack(root/(name+'-proof.gz'))['labels']
        outcome=Counter()
        for j in range(0,128,2):
            pair=values[j:j+2]
            if None in pair:outcome['unknown']+=1;continue
            a,b=[case['pred'][k][j:j+2]==pair for k in ['single','matched']]
            outcome.update(dict(single=int(a),matched=int(b),won=int(b and not a),lost=int(a and not b),changed=int(pair[0]!=pair[1])))
        assert all(outcome[k]==int(tab[name][k])for k in 'unknown single matched won lost changed'.split())
        tested.append(outcome)
    trial=sum(tested,Counter());assert len(seeds)==z['total']
    put('native-verified.json',dict(lock=fh('native-lock.json'),streams=proof,seeds=len(seeds),summary=trial,errors=len(details),trace=table('native-errors',details)))
    print(trial,len(details))
if __name__=='__main__':
    with job('native-independent'):verify()
