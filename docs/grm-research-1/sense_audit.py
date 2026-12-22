"""Independent raw trace reader and policy verifier. No access to policy code."""
from lab import *
B=D/'turn/multiple';A=D/'multiple'
def recover(tag):
    local=B/tag
    commands=unpack(local/'commands.gz')
    raws=[];proof={}
    for i in range(0,len(commands),48):
        p,q=[local/f'raw{i}-{j}.gz'for j in [0,1]]
        assert fh(p)==fh(q)
        proof[i]=fh(q)
        raws.extend(unpack(q))
    assert len(commands)==len(raws)
    results=[]
    for cmd,raw0 in zip(commands,raws):
        row={}
        for v in raw0:
            key=str(v[0])if v[0]else ''
            assert key not in row and len(key)==len(set(key))
            assert all(1<=int(t)<=len(cmd)-14 for t in key)
            row[key]=v[3:6]+[v[2]]+v[6:8]+[v[1]]
        assert row['']==cmd[4:7]+[cmd[3]]+cmd[7:9]+[cmd[2]]
        assert all(not key or key[:-1]in row for key in row)
        results.append(row)
    return commands,results,dict(commands=fh(local/'commands.gz'),parts=proof,states=sum(map(len,results)))
def audit_support(tag,face):
    commands,tree,note=recover(tag)
    short=unpack(A/(tag+'.gz'))
    for c,b,(keys,s,d,project)in zip(commands,tree,short,strict=True):
        assert c[7:9]==[s,d] and c[14:]==[face[k][0]for k in keys]
        assert [b['123'[:j]]for j in range(len(keys)+1)]==project
    return note
def worth(x,p,h):return h-x[1]-2*(max(0,p-x[3])if x[1]else 0)
def solve(tree,p,h):
    ranked=[max([(worth(v,p,h),-len(k),tuple(-int(i)for i in k),k)for k,v in u.items()])for u in tree]
    vals=[a[0]for a in ranked]
    return [vals.index(max(vals)),[a[-1]for a in ranked],vals]
def check(raws,pred,row,moves):
    h=row['x'][1]
    same=raws==pred;value=hand=deployed=1
    illegal=loss=0
    for p,ans in zip(row['pressure'],moves,strict=True):
        result=solve(pred,p,h)
        assert result==ans
        j,seq,bid=result
        target=solve(raws,p,h)[-1]
        value&=int(bid==target)
        hand&=int(target[j]==max(target))
        if seq[j]not in raws[j]:
            illegal+=1;deployed=0
        else:
            real=worth(raws[j][seq[j]],p,h)
            loss+=max(target)-real
            deployed&=int(real==max(target))
    return np.array([same,value,hand,deployed,illegal,loss],int)
def trace_errors(i,ps,ts,row):
    r=[]
    for menu,(p,t)in enumerate(zip(ps,ts,strict=True)):
        if p==t:continue
        seq=min((s for s in p.keys()|t.keys()if p.get(s)!=t.get(s)),key=lambda s:(len(s),s))
        deck=row['names'][:3]+([row['names'][menu+2]]if menu else [])
        actions=[deck[int(s)-1]for s in seq]
        r.append(dict(root=i,offer=menu,actions=','.join(actions),path=seq,estimate=p.get(seq),truth=t.get(seq),missing=int(seq not in p)))
    return r
def proof():
    lock=js('multiple-lock.json');cfg=js('multiple-plan.json');ledger=js('multiple-account.json')
    assert ledger['identity']==fh('multiple-lock.json')and lock['plan']==fh('multiple-plan.json')
    assert all(fh(k)==v for k,v in cfg['sources'].items())and fh(A/'public.gz')==cfg['public']
    face=js(A/'face.json');inputs={tag:audit_support(tag,face)for tag in ('scan','identify','old','new')}
    commands,results,inputs['test']=recover('test')
    assert results==unpack(A/'native.gz')and ledger['native']==fh(A/'native.gz')
    data=unpack(A/'public.gz')
    assert commands==[c for row in data for c in row['commands']]
    for row in data:
        for j,c in enumerate(row['commands']):
            hand=row['names'][:3]+([row['names'][j+2]] if j else [])
            assert c[14:]==[face[t][0]for t in hand]
            assert c[4:7]+[c[3]]+c[7:12]==row['x']
    metrics=['tree','values','pick','execute','invalid','loss_valid']
    base={(r['arm'],int(r['id'])):[int(r[k])for k in metrics]for r in readtab('multiple-by-root')}
    out={};fail=[];tests=0
    for a,meta in lock['predictions'].items():
        path=A/'pred'/(a+'.gz')
        assert fh(path)==meta['digest']and fh(A/'pred'/(a+'.json'))==meta['weights']
        pred=unpack(path);obs={}
        for i,paths,coords,moves in pred:
            native=results[3*i:3*i+3]
            if a=='independent':fail.extend(trace_errors(i,paths,native,data[i]))
            v=check(native,paths,data[i],moves)
            assert i not in obs and list(v)==base[a,i]
            obs[i]=v;tests+=1
        out[a]=obs
        safety()
    assert len(base)==tests
    for z in readtab('multiple-results'):
        items=[v for i,v in out[z['arm']].items()if data[i]['panel']==z['panel'] and z['field'] in ('all',data[i]['field'])]
        assert len(items)==int(z['n'])and list(np.sum(items,0))==[int(z[k])for k in metrics]
    for z in readtab('multiple-paired'):
        j=metrics.index(z['metric']);measure=out[z['second']]
        vs=[out['independent'][i][j]-v[j]for i,v in measure.items()if data[i]['panel']==z['panel']]
        assert len(vs)==int(z['n'])and abs(np.mean(vs)-float(z['delta']))<1e-12
        assert vs.count(1)==int(z['gain'])and vs.count(-1)==int(z['loss'])
    print(len(fail),len(set(v['root']for v in fail)),Counter(v['actions'].split(',')[1]for v in fail))
    print(put('multiple-verified.json',dict(receipt=fh('multiple-account.json'),raw=inputs,replayed=tests,roots=len(data),errors=table('multiple-errors',fail))))
if __name__=='__main__':
    with job('multi-verify'):proof()
