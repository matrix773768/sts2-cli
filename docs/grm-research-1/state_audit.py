"""Independent verification of projected entries and scores; no imports of policy, truth construction or model."""
from lab import *
V=D/'response';L=D/'turn/response'
def native(tag):
    folder=L/tag
    cmds=unpack(folder/'commands.gz')
    output=[]
    for i in range(0,len(cmds),48):
        p=[folder/f'raw{i}-{j}.gz'for j in [0,1]]
        assert fh(p[0])==fh(p[1])
        if tag=='exam':assert all(t.stat().st_mtime_ns>=Path('response-lock.json').stat().st_mtime_ns for t in p)
        for z in unpack(p[0]):
            cmd=cmds[len(output)]
            assert z[0][1:10]==[cmd[2],cmd[3],cmd[4],cmd[5],cmd[6],*cmd[7:11]]
            e={}
            for row in z:
                name=str(row[0]).lstrip('0')
                e[name]=[row[3],row[4],row[5],row[2],row[6],row[7],row[1]]
            assert len(e)==len(z)
            for row in z:
                path=str(row[0]).lstrip('0')
                assert {s for s in e if s and s[:-1]==path}=={path+str(a+1)for a in range(4)if row[18]&(1<<a)}
            output.append(e)
    assert len(output)==len(cmds)
    return cmds,output
def proof():
    plan=js('response-plan.json');ref=js('response-lock.json')
    assert ref['plan']==fh('response-plan.json')and ref['derived']==fh(V/'derived.json')
    assert ref['public']==fh(V/'public.gz')
    for path,k in ((plan,'code'),(ref,'sources')):assert all(fh(p)==h for p,h in path[k].items())
    assert all(fh(V/f)==h for f,h in plan['inputs'].items())
    assert all(fh(V/'witness'/(f+'.gz'))==h for f,h in ref['answers'].items())
    deck=js(V/'face.json')
    exposure={}
    for tag in ('old','calibrate','support'):
        t=unpack(V/(tag+'.gz'))
        cmds,raw0=native(tag)
        exposure[tag]=len(raw0)
        pairs=t if tag=='support'else t['requests']
        obs=None if tag=='support'else t['observed']
        for i,((names,x),c,u)in enumerate(zip(pairs,cmds,raw0,strict=True)):
            assert c[14:]==[deck[n][0]for n in names]
            assert c[3:11]==[x[3],*x[:3],*x[4:8]]
            stop='1234'[:len(names)]
            y=[u[stop[:l]]for l in range(len(stop)+1)]if stop in u else None
            if tag=='support':
                k=names[1];old=dict(unpack(V/'witness'/(k+'.gz')))[names[0]]
                assert y==old
                seen=js(V/'derived.json')[k][names[0]]
                assert seen[-1]==bool(y)
                if y and k=='Dominate':assert seen[0]==y[2][4]-y[1][4]-1
            else:assert y==obs[i]
    cmds,truth=native('exam')
    questions=unpack(V/'public.gz')
    audit=unpack(V/'audit.gz')
    assert truth==unpack(V/'reference.gz')and len(truth)==3*len(questions)
    assert len(set(q['seed']for q in questions))==672
    assert cmds==[c for u in questions for c in u['commands']]
    data=js(V/'derived.json')
    view=[];out={};eligible=[];recorded=0
    for arm,h in ref['pred'].items():
        f=V/'pred'/(arm+'.gz')
        assert fh(f)==h
        rows=[r for r in audit if r['arm']==arm]
        out[arm]=[]
        for i,(q,u,z)in enumerate(zip(questions,unpack(f),rows,strict=True)):
            assert z['index']==i and q['entity']==z['entity']
            obs=data[arm if arm in data else 'Dominate'][q['entity']][3]
            r=truth[3*i:3*i+3];ts=u['paths']
            assert len(r)==len(ts)==3
            ready=any(str(q['position']+1)in p for p in r[1])
            assert int(ready)==z['known']and obs==z['available']
            if not out or arm==ref['keys'][0]:eligible.append(bool(ready and obs))
            assert bool(ready and obs)==eligible[i]
            assert int(r==ts)==z['all_paths']
            values=[];hands=[];executed=[];regret=0;legal=True
            for j,b in enumerate(q['pressure']):
                def val(v):
                    hp=v[1]
                    cost=0 if hp<=0 or v[3]>=b else (b-v[3])*2
                    return q['x'][1]-hp-cost
                ev=[max(map(val,z0.values()))for z0 in r]
                predicted=[max(map(val,z0.values()))for z0 in ts]
                best=ev.index(max(ev))
                ix=predicted.index(max(predicted))
                p=[min((k for k in state if val(state[k])==predicted[l]),key=lambda s:(len(s),s))for l,state in enumerate(ts)]
                assert u['choices'][j]==[ix,p,predicted]
                plan=p[ix]
                trace=max((k for k in r[ix]if plan.startswith(k)),key=len)
                endpoint=r[ix][trace]
                ok=trace==plan or endpoint[1]==0
                legal &= ok
                values.append(ev==predicted);hands.append(ev[ix]==max(ev))
                executed.append(ok and val(endpoint)==max(ev));regret+=max(ev)-val(endpoint)
            expect=[int(all(values)),int(all(hands)),int(all(executed)),int(executed[0]),int(executed[1]),int(legal),regret]
            assert expect==[z[k]for k in ('value','hand','both','low','high','legal','loss')]
            out[arm].append([int(r==ts),*expect]);recorded+=1
    eligible=np.array(eligible)
    assert eligible.sum()==528
    clean=np.array([all(n.rstrip('+')!='Dominate'for n in t['hand'])for t in questions])
    assert all(len(set(a[-1]for a in (data[j][k]for j in data)))==1 for k in data['Dominate'])
    for name,values in out.items():
        arr=np.array(values)
        for desc,mask in [('resolved',eligible),('disjoint',eligible&clean),('other',~eligible),('all',np.ones(len(arr),bool))]:
            full=int(mask.sum());cnt=arr[mask].sum(0)
            view.append(dict(arm=name,group=desc,n=full,**dict(zip(['entire','values','hand','both','low','high','valid','loss'],cnt))))
            if desc=='resolved':
                row=next(r for r in readtab('response-arms')if r['arm']==name and r['split']==desc)
                assert np.array_equal(cnt,[int(row[k])for k in ('all_paths','value','hand','both','low','high','legal','loss')])
    table('response-verified',view)
    delta=np.array(out['Dominate'])[eligible]-np.array(out['StrikeIronclad'])[eligible]
    assert (delta[:,0].sum(),delta[:,2].sum(),delta[:,3].sum())==(226,26,36)
    # Check whether a different, post-hoc numerical inversion recovers the same coordinates.
    mod=js(V/'model.json')
    estimates=[]
    for k in ('Dominate+','Bully','Bully+'):
        for nm,r in unpack(V/'witness'/(k+'.gz')):
            if not r:continue
            x=r[1];y=r[2];obs=(x[1]+x[2]-y[1]-y[2],y[4]-x[4])
            _,(mult,inc,n,d),(s,aff,offset)=mod['params'][k]
            assert s=='linear'
            values=[]
            for i in range(17):
                face=deck[k][2]
                harm=mult*((face+inc*i)*n//d)if i else face
                if (harm,aff*i+offset)==obs:values.append(i)
            estimates.append(dict(k=k,entity=nm,possible=str(values),target=data['Dominate'][nm][0],same=int(values==[data['Dominate'][nm][0]])))
    table('response-inverse',estimates)
    result=dict(lock=fh('response-lock.json'),source=fh('state_audit.py'),exposure=exposure,trees=len(cmds),nodes=sum(map(len,truth)),outcomes=recorded,known=int(eligible.sum()),new_reader=int((eligible&clean).sum()),after_inverse=sum(k['same']for k in estimates),total_inverse=len(estimates))
    print(put('response-verified.json',result),result)
if __name__=='__main__':
    with job('response-independent'):proof()
