"""Score sealed estimates against withheld deeper continuations, never the game future."""
from envss import *
import math,statistics,collections
from statistics import mean
def avg(rows,name):
    return mean(r[name]for r in rows)
def decode(a):
    rows=a['rows'];out=[]
    right=0.
    for i,(l,h,stratum,x,b) in enumerate(rows):
        left=right
        right=1. if i+1==len(rows)else .5*(h+rows[i+1][0])
        assert -1e-10<=left<=l+1e-10 and right>=h-1e-10 and right<=1.+1e-10
        p=max(h-l,0.);w=right-left
        if a['full']:assert abs(w-p)<1e-10
        out.append((w,p,b))
    return out
def run(version):
    ck='guess/'+version+'/'
    lock=get(ck+'commit.json')
    series=lock['series']
    assert not (OUT/'score'/(version+'.gz')).exists()
    summary=[];effects=[];cases=[]
    tally=Counter()
    for key,h in lock['files'].items():
        p=OUT/ck/(key+'.gz')
        f=OUT/'grid'/series/(key+'.gz')
        item=read(p)
        assert digest(p)==h and digest(f)==item['hash']
        obs=read(f);r=obs['r']
        arms=obs['data']['arms']
        exact=all(a['full']for a in arms)
        kind='closed' if exact else 'proxy'
        where='long'if r['cell'].endswith('Boss')else 'short'
        meta=dict(key=key,donor=r['donor'],cell=r['cell'],where=where,kind=kind)
        data=[decode(a) for a in arms]
        def diff(k):
            return sum(sign*sum(w*(t[k]+t['via'])for w,_,t in arr)for sign,arr in zip((1,-1),data))
        answer=diff('deep');base=diff('base')
        tally[kind]+=1
        one=diff('one')
        fixed=sum(sign*sum(w*(t.get('fixed1',0.)+t['via'])for w,_,t in arr)for sign,arr in zip((1,-1),data))
        for j,arm in enumerate(data):
            def get_sum(fn):return sum(w*fn(t)for w,p,t in arm)
            bx=get_sum(lambda t:t['base']);change=get_sum(lambda t:t['deep']-t['base'])
            effects.append(dict(**meta,side=j,name=arms[j]['name'],turn=int(arms[j]['turn']),full=int(arms[j]['full']),
                n=len(arm),mass=sum(p for w,p,t in arm),dBase=base,dFixed=fixed,dOne=one,dDeep=answer,
                base=bx,fix=get_sum(lambda t:t.get('fixed1',0.)-t['base']),
                reselect=get_sum(lambda t:t['one']-t.get('fixed1',0.)),deeper=get_sum(lambda t:t['deep']-t['one']),
                switch=get_sum(lambda t:0 if t['end'] else int(t['chosen']!=t['first'])),
                change=change,avgabs=get_sum(lambda t:abs(t['deep']-t['base'])),
                scatter=get_sum(lambda t:abs(t['deep']-t['base']-change)),term=get_sum(lambda t:t.get('term',1.)),
                exact=abs(answer)>1e-8))
        for s,k,ids,answers,out in item['pred']:
            for j in (0,1):
                assert answers[j]==[data[j][i][2]['deep']-data[j][i][2]['base']for i in ids[j]]
                assert out[j]['grid']==out[j]['mask']
            for method in ['shallow']+[u for u in out[0]if u!='mask']:
                delta=base;mae=0.;hidden=0.;better=0.;worse=0.;physical=0.;query=0.;signerr=0.;power=0.;receipt=0.;public_ms=0.;sim_ms=0.
                for j,side in enumerate(data):
                    vv=out[j][method] if method!='shallow'else [0.]*len(side)
                    for i,((w,p,t),estimate) in enumerate(zip(side,vv,strict=True)):
                        assert math.isfinite(estimate)
                        target=t['deep']-t['base']
                        delta+=(-1 if j else 1)*w*estimate
                        tt=t.get('times',[0,0,0])
                        public_ms+=tt[0]/1e6
                        if i in ids[j]:
                            if method not in ('point','draw','shallow'):assert estimate==target
                            physical+=p;query+=w;sim_ms+=sum(tt[1:])/1e6
                        elif not t['end']:
                            error=abs(estimate-target)
                            mae+=w*error
                            hidden+=w
                            better+=w*(error+1e-8<abs(target))
                            worse+=w*(error>abs(target)+1e-8)
                            power+=w*(abs(target)>1e-8)
                            signerr+=w*(estimate*target< -1e-8)
                            receipt+=w*(abs(estimate)>1e-8)
                regret=max(0.,-answer if delta>1.e-8 else answer)
                if abs(answer)<1.e-8:regret=0.
                r0=max(0.,-answer if base>1.e-8 else answer)
                summary.append(dict(**meta,select=s,k=k,method=method,probe=sum(map(len,ids)),physical=physical/2,
                    assigned=query/2,hidden=hidden/2,mae=mae/2,better=better/2,worse=worse/2,
                    wrong=signerr/2,active=power/2,sent=receipt/2,abs=abs(answer-delta),regret=regret,
                    wrongPick=int(regret>1e-8),gain=r0-regret,target=answer,estimate=delta,base=base,public=public_ms,sim=sim_ms))
    save('score/'+version+'.gz',orjson.dumps(dict(lock=digest(OUT/ck/'commit.json'),cases=summary,arms=effects)))
    info(version,len(effects),len(summary),tally)
    compact(summary,effects)
def compact(summary,effects):
    def group(x):return [r for r in summary if r['select']==x[0]and r['k']==x[1]and r['method']==x[2]]
    choices=sorted({(r['select'],r['k'],r['method'])for r in summary})
    for s,k,m in choices:
        if k!=4 or (s!='uniform'and m not in ['kernel','mean','grid']):continue
        a=group((s,k,m));print(s,k,m,*(round(avg(a,f),4)for f in ['mae','abs','regret','wrongPick','gain']))
    print('means',[(k,round(avg(effects,k),4))for k in ['fix','reselect','deeper','switch','change','avgabs','scatter','mass']])
if __name__=='__main__':run(sys.argv[1])
