"""Cold observers after the repairs. No planning or neural oracle used."""
from late import *
from coldframe import prior,audit,receipt
from northproof import mandatory
import shelter
from fractions import Fraction
def controls():
    ready53()
    data=[]
    with closing(gates8.Probe('g3'))as pr:
        for dst in ['relay-end','duet','wash']:
            group=get(dst+'/lock.json')['items'];total=0;long=0
            for i,r in enumerate(group):
                v=get(f'{dst}/{i}.gz');assert v['ok']
                seq=v['steps'];indices=[t['native'if 'native'in t else'index']for t in seq]
                frames=pr(**r,actions=indices)
                assert frames[0]==v.get('initial',v.get('init'))
                assert frames[1:]==[t['frame']for t in seq]
                for t in seq:
                    assert 0<t['num']<=t['den']
                    assert t['paid']==sum(max(0,a-b)for a,b in t['frame']['paid'])
                total+=len(seq);long+=bool(seq)
            data.append(dict(group=dst,openings=len(group),active=long,commands=total))
    print(data)
    table('CONTROL-RECEIPTS.csv',data)
def prove(w,u,r,v,live,observer,all_edges=True):
    tape=[q['index']for q in v['steps']]
    cmd=receipt(r,v)
    first=r['frame']|v['facts']
    seq=observer(**cmd,actions=tape)
    obs=live(**cmd,actions=tape,history=True)
    prior(obs[0])
    for x,y in zip(seq,obs,strict=True):
        assert x=={j:y[j]for j in x}
        assert set(y)-set(x)<={'wuppy','pet','prior_turns','prior_exhaust','prior_skills','tail_armed'}
    answer=audit(v,first,obs)
    g=admit(first)
    assert list(g.init)==v['initial']['state']and list(g.code)==v['initial']['code']
    n=hold=0;extra=0
    for i,row in enumerate(v['steps']):
        s=tuple(row['s']);a=row['a'];nf=obs[i+1]
        menu=w.compare8(g,s,u,obs[i])
        assert sorted(menu)==row['choices'] and menu[a]==tape[i]
        if not all_edges and a and not shelter.pending(g,s,a):continue
        target=None if i==len(tape)-1 else tuple(v['steps'][i+1]['s'])
        if shelter.pending(g,s,a)and target and not target[27]:
            mass,items=mandatory(g,u,s,a,target,row['paid'])
            assert Fraction(row['num'],row['den'])==mass
            hold+=1;extra+=items
        elif g.enemy==202 and target is None:
            continue
        else:
            if getattr(g,'wide',False):test=advance
            elif getattr(g,'mixed',False):test=ferryhard.visible
            else:test=w.edge8
            z,c,b,d=test(g,s,a,u,s[123],nf)
            assert z==target and c==row['paid']and b*row['den']==d*row['num'],(i,a,b,d,row['num'],row['den'])
        n+=1
    answer.update(full_law=n,expanded=hold,physical=extra)
    return answer
def proof(dst='lateproof',title='LATE-PROOF'):
    w=setup_late();fam=fresh(NAT)
    rows=[]
    with ExitStack()as st:
        units={tag:st.enter_context(observe(tag))for tag in [LARGE,BASE]}
        pr=st.enter_context(closing(Life()));obs=st.enter_context(closing(gates8.Probe('g3')))
        for k,r,a,src,v in slices(fam):
            if src=='north':continue
            guard()
            tag=abi(r['frame'])
            path=OUT/dst/(k+'-'+a+'.json')
            if not path.is_file():
                print(k,a,flush=True)
                result=prove(w,units[tag],r,v,pr,obs)
                save(path,dict(key=k,source=src,arm=a,tag=tag,**result))
            rows.append(get(path))
    print(len(rows),{k:sum(r[k]for r in rows)for k in 'commands wins full_law decisions edges expanded physical'.split()})
    table(title+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
