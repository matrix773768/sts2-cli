"""Follow-up development hypothesis. Simulate both freezes from public information, then charge all native replays."""
from sense_apply import *
from sense_grade import lockcheck,evaluate,MEAS
from sense_audit import recover,check
T=V/'readback'
METHODS=['original','same_write'];PANELS=['failure','reverse','attack','skill']
def variant():
    old=js(V/'old.json')
    before=old['partial'];after=old['model']
    report=[];changed=[]
    for k,p in after.items():
        for j,v in enumerate(p['rules']):
            if before[k]['rules'][j][0]!=None:continue
            pool=[u for u,r in before.items()if r['rules'][j][0]!=None]
            def distance(u):
                n=before[u];x,y=p['face'],n['face']
                return (bool(n['start'][j])!=bool(p['start'][j]),bool(x[1])!=bool(y[1]),abs(x[0]-y[0]),bool(x[2])!=bool(y[2]))
            d=min(map(distance,pool))
            tied=[u for u in pool if distance(u)==d]
            votes=Counter(before[u]['rules'][j][0]for u in tied)
            choose=min(votes,key=lambda h:(-votes[h],h))
            if choose!=v[0]:changed.append((k,j))
            report.append(dict(name=k,channel=j,old=v[0],new=choose,neighbors=','.join(tied)))
            v[0]=choose
    assert sorted(changed)==sorted((k,1)for k in both('Bash Uppercut'))
    return after,report
def design():
    rng=np.random.default_rng(2228196)
    deck=js(V/'face.json')
    rn=lambda u,v:int(rng.integers(u,v+1))
    def pair(names):return str(rng.choice(names.split()))+'+'*rn(0,1)
    records=[];seen=set()
    for kind in PANELS:
        for f in range(4):
            for spare in range(3):
                for r in range(12):
                    a=pair('Pounce')
                    b=both('Uppercut Bash')[f]
                    if kind=='reverse':a,b=b,a
                    if kind=='attack':b=['IronWave','Dash+','Thunderclap','Squash+'][f]
                    if kind=='skill':b=['Dominate','Tremble+','RageCard','DefendIronclad+'][f]
                    c=pair('DefendIronclad Impervious Dominate Taunt IronWave Anger Dismantle TwinStrike')
                    skill=pair('Dominate Taunt DefendIronclad Impervious')
                    attack=pair('IronWave TwinStrike Bully Anger Dash StrikeIronclad')
                    names=[a,b,c,skill,attack]
                    x=[deck[a][1]+deck[b][1]+spare,rn(67,80),rn(5,27),rn(0,5),rn(0,4),rn(0,4),0,0,0]
                    assert x[0]<=6
                    key=raw([names,x]);assert key not in seen
                    seen.add(key)
                    pressure=[rn(2,7),rn(10,24)]
                    seq=97617220+len(records)
                    dd=[deck[n]for n in names]
                    commands=[bridge.cmd(seq,q,x)for q in (dd[:3],dd[:4],dd[:3]+[dd[4]])]
                    records.append(dict(kind=kind,offset=spare,form=f,example=r,names=names,commands=commands,x=x,pressure=pressure))
    return records
def commit():
    lockcheck()
    assert not (D/'turn/multiple/mid').exists()and fh('multiple-account.json')==js('multiple-verified.json')['receipt']
    cases=design()
    versions={};face=js(V/'face.json')
    for method in METHODS:
        if method=='same_write':
            model,diff=variant()
            table('recovery-neighbors',diff)
        else:model=js(V/'old.json')['model']
        code={face[k][0]:v for k,v in model.items()}
        out=[]
        for row in cases:
            trees=[generate_tree(row['x'],[code[i]for i in cmd[14:]],'independent',[])[0]for cmd in row['commands']]
            paths=[{s[2:]:v for s,v in g.items()if s.startswith('12')}for g in trees]
            assert all(''in g and g[''][1]>0 for g in paths)
            moves=[choose(paths,p,row['x'][1])for p in row['pressure']]
            out.append((paths,moves))
        versions[method]=dict(codes=put(T/(method+'.json'),code),pred=put(T/(method+'.gz'),out))
    print(put('recovery-lock.json',dict(plan=fh('RECOVERY-PLAN.md'),source=fh('sense_recover.py'),audit=fh('sense_audit.py'),prior=fh('multiple-verified.json'),public=put(T/'input.gz',cases),versions=versions,at=now())))
def validate():
    lockcheck()
    rec=js('recovery-lock.json')
    assert rec['source']==fh('sense_recover.py')and rec['plan']==fh('RECOVERY-PLAN.md')and rec['audit']==fh('sense_audit.py')
    assert rec['public']==fh(T/'input.gz')and rec['prior']==fh('multiple-verified.json')
    for a,r in rec['versions'].items():
        assert fh(T/(a+'.gz'))==r['pred']and fh(T/(a+'.json'))==r['codes']
    return unpack(T/'input.gz')
def simulate():
    cases=validate()
    results=bridge.dual('multiple/mid',[c for q in cases for c in q['commands']],'tree')
    projected=[{str(v[0])[2:]:projection(v)for v in row if str(v[0]).startswith('12')}for row in results]
    assert all(''in g and g[''][1] for g in projected)
    print(put(T/'reference.gz',projected),len(results))
def readout():
    cases=validate();answers=unpack(T/'reference.gz')
    by={};effects=[];note=[]
    for a in METHODS:
        entry=unpack(T/(a+'.gz'))
        by[a]=[]
        for j,(row,(paths,moves))in enumerate(zip(cases,entry,strict=True)):
            s=evaluate(row['x'],row['pressure'],paths,answers[j*3:j*3+3],moves)
            by[a].append(s)
        by[a]=np.asarray(by[a])
    rng=np.random.default_rng(157799)
    for kind in PANELS:
        for extra in (-1,0,1,2):
            ix=np.array([r['kind']==kind and (extra<0 or r['offset']==extra)for r in cases])
            for a,v in by.items():note.append(dict(group=kind,extra=extra,arm=a,n=ix.sum(),**dict(zip(MEAS,v[ix].sum(0)))))
            for j,k in enumerate(MEAS[:4]):
                z=(by['same_write']-by['original'])[ix,j]
                lo,hi=np.quantile(rng.choice(z,size=(5000,len(z))).mean(1),[.025,.975])
                effects.append(dict(group=kind,extra=extra,metric=k,n=len(z),win=(z>0).sum(),loss=(z<0).sum(),delta=z.mean(),lo=lo,hi=hi))
    print([r for r in note if r['extra']==-1])
    print(put('recovery-account.json',dict(lock=fh('recovery-lock.json'),native=fh(T/'reference.gz'),scores=save_np(T/'scored.npz',**by),results=table('recovery-results',note),effects=table('recovery-paired',effects))))
def verify():
    cases=validate()
    proof=js('recovery-account.json')
    assert proof['native']==fh(T/'reference.gz')and proof['lock']==fh('recovery-lock.json')and proof['scores']==fh(T/'scored.npz')
    commands,trees,data=recover('mid')
    assert commands==[c for r in cases for c in r['commands']]
    cut=[{s.removeprefix('12'):v for s,v in g.items()if s.startswith('12')}for g in trees]
    assert cut==unpack(T/'reference.gz')
    for i in range(0,len(cut),3):assert cut[i]['']==cut[i+1]['']==cut[i+2]['']
    obj=get_np(T/'scored.npz')
    for a in METHODS:
        rows=unpack(T/(a+'.gz'))
        y=[check(cut[i*3:i*3+3],p,r,m)for i,(r,(p,m))in enumerate(zip(cases,rows,strict=True))]
        assert np.array_equal(y,obj[a])
    for r in readtab('recovery-results'):
        m=[v for c,v in zip(cases,obj[r['arm']])if c['kind']==r['group']and int(r['extra'])in (-1,c['offset'])]
        assert len(m)==int(r['n'])and list(np.sum(m,0))==[int(r[v])for v in MEAS]
    # Read-only retrospective replay with the same estimates on existing old menu.
    original=unpack(V/'public.gz')[:576];actual=unpack(V/'native.gz')
    more=[]
    for a in METHODS:
        model=js(T/(a+'.json'));results=[]
        for j,r in enumerate(original):
            pred=[generate_tree(r['x'],[model[str(x)]for x in c[14:]],'independent',[])[0]for c in r['commands']]
            plan=[choose(pred,p,r['x'][1])for p in r['pressure']]
            results.append(check(actual[j*3:j*3+3],pred,r,plan))
        more.append(dict(arm=a,n=len(original),**dict(zip(MEAS,np.sum(results,0)))))
    print(more)
    print(put('recovery-verified.json',dict(proof=fh('recovery-account.json'),raw=data,n=len(cases),review=table('recovery-previous',more))))
if __name__=='__main__':
    mode=sys.argv[1]
    with job('recover-'+mode):{'commit':commit,'simulate':simulate,'readout':readout,'verify':verify}[mode]()
