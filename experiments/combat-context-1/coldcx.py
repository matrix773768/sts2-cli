"""Independent diagnostics outside the online binary. No edits to previous receipts."""
from nativecx import *
from fixedcx import locked
import verifyss,copy
import numpy as np
def review(s,c):
    a=s['ss']
    if isinstance(a,dict)and 'log'in a:
        pre=s['risk'][0][0]if s['risk']else s['j']
        assert pre==a['pre']
        prior=[q[2]for q in s['menu']]
        used=set()
        for i,old,n,count,p,g,change,trace,sources in a['log']:
            assert i not in used and 0<=p<=1+1e-9 and -1e-10<=g and p+g<=1+1e-9
            assert abs(prior[i]-(old+change))<1e-6
            if count:assert n>0 and n+count<=s['menu'][i][4]
            used.add(i);prior[i]=old
        assert abs(prior[a['before']]-min(prior))<1.e-5
        s=dict(s,ss=None)
    verifyss.decision(s,c)
def blindc(lane,total):
    import stream,blind
    from stream import encoder
    cfg=locked()
    weights=[[np.array(v,np.float64)for v in w['weights']]for w in get('model/group.json')['models']if w['name']=='V4']
    assert len(weights)==2
    with ExitStack()as handles:
        lab=handles.enter_context(closing(Client()))
        baseline=handles.enter_context(closing(Client()))
        encode=handles.enter_context(encoder())
        for i,r in enumerate(roots('h')):
            if i%int(total)!=int(lane):continue
            k=r['key'];path='blind/'+k+'.gz'
            if (OUT/path).exists():continue
            live=get('live/trial/'+k+'.gz')['runs']
            q=Counter();maxerr=0.;test=None
            for m in ('same','V4'):
                with settingcx(m,True):
                    h=ask(lab if m=='V4'else baseline,r,audit_salt=184723,trace=True,inspect=i%8==0)
                s=h['s']
                assert all(s[k0]==live[m]['s'][k0]for k0 in ['risk','columns','menu','j','nodes','fuel','steps'])
                review(s,q)
                if m=='same':continue
                evidence=[];expected=[];order=[];amounts=[]
                for row in s['ss']['log']:
                    j,old,n,c,p,g,deb,trace,src=row
                    assert len(src)==n and c==len(trace)
                    assert abs(old-live['same']['s']['menu'][j][2])<1e-7
                    unique={raw(b['pub']['h']) for b in src};assert len(unique)==len(src)
                    for b in src:
                        ds=b['bills'];vals=[a[2]for a in b['menu']]
                        assert abs(min(ds)-ds[b['chosen']])<2.e-9 and ds[b['chosen']]==b['deep']
                        assert abs(min(vals)-b['base'])<2.e-9
                    q['senders']+=len(src)
                    if not c:continue
                    debit=0.
                    for mass,ghost,lo,hi,value,fix,b in trace:
                        assert set(b)==set(('base','via','pub','menu','first'))and raw(b['pub']['h'])not in unique
                        assert abs(b['base']-min(m[2]for m in b['menu']))<2e-9
                        y=min(hi if hi is not None else 1.e9,max(lo,b['base']+value))-b['base']
                        assert abs(y-fix)<1e-7
                        debit+=mass*y
                        q['targets']+=1
                        fit=sum(z['deep']-.5*z['base']for z in src)/len(src)-.5*b['base']
                        order.append(sum(amounts)+b['first']);amounts.append(len(b['menu']))
                        expected.append(value-fit)
                    assert abs(debit-deb*.001)<1e-7
                    assert abs(sum(v[0]for v in trace)-p)<1e-9 and abs(sum(v[1]for v in trace)-g)<1e-9
                    evidence.append([src,[row[-1]for row in trace]])
                if evidence:
                    x=encode(evidence).astype(float)
                    from checkfeatures import match
                    q['feature_error']=match(evidence,x)
                    q['features']=len(x)
                    qx=encode([[u[::-1],w]for u,w in evidence]).astype(float)
                    assert abs(x-qx).max()<1e-5
                    x[:,62:]=0.
                    pred=sum(blind.net(x[order],w)[:,0]for w in weights)*5.
                    maxerr=float(abs(pred-expected).max())
                    assert maxerr<.001,(k,maxerr)
                    test=evidence[0]
                if not i%8:test=s['ss']['log']
            save(path,orjson.dumps(dict(checks=q,maxerr=maxerr,exemplar=test,match=digest(OUT/f'live/trial/{k}.gz'))))
            if i%9==0:info(k,maxerr,q['targets'])
def compact(tag):
    locked()
    candidates=[]
    for r in eligible('e').values():
        p='base/'+r['id']+'.gz'
        if 'run01/'+p not in manifest():continue
        x=historical(p)
        if x.get('result',{}).get('arm')=='M'and r['donor']not in [q['donor']for q in candidates]:candidates.append(r)
        if len(candidates)>=3:break
    assert len(candidates)==3
    with settingcx('V4'),closing(Client(tag))as api1,closing(api.pv.Verify())as check:
        for r in candidates:
            if (OUT/'m'/(r['id']+'.gz')).exists():continue
            y=api1.fight(req(r),True)
            assert y['status']=='complete',(tag,r['id'],y.get('failed'))
            z=y['result'];old=historical('base/'+r['id']+'.gz')['result']
            assert all(z[k]==old[k]for k in ['arm','won','settled','tape'])
            root=api.pv.from_p2(check.probe,'dev',(r['i'],r['j']))
            check.independent(root,z)
            verifyss.validate(orjson.loads(orjson.dumps(y)))
            save('m/'+r['id']+'.gz',orjson.dumps(y))
            info('M',r['id'],len(z['math']['quotes']),z['settled'])
if __name__=='__main__':
    if sys.argv[1]=='run':lanes(3,'part')
    elif sys.argv[1]=='m':compact(sys.argv[2]if len(sys.argv)>2 else 'mguard')
    else:blindc(*sys.argv[2:])
