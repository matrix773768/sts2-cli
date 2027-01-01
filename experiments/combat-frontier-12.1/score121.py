"""Root-balanced learning effects on the exposed development split."""
from frozen121 import ci
from lab121 import *
import numpy as np
D=W/'v4'
ARMS='FCNM'
SCALE=dict(damage=30.,paid=20.,pressure=30.,power=5.,binary=1.)
def arr(path,k):
    return np.load(path/(k+'.npy'),allow_pickle=False).astype(float)
def masks():
    key=read(D/'tensors/dev/pairs/keys.gz')[::2];exact=read(D/'challenge.gz')
    for label in ('all','retested','confirmed'):
        yield label,np.array([True if label=='all'else x[2]in exact and (label=='retested'or max(exact[x[2]]['replicate'])>0)for x in key])
    for j in (3,5,6):
        for name in sorted(set(v[j]for v in key)):yield name,np.array([v[j]==name for v in key])
    for s in sorted(set(v[5]for v in key)):
        for t in sorted(set(v[6]for v in key)):yield s+'_'+t,np.array([v[5]==s and v[6]==t for v in key])
def summary(v):
    return np.asarray(v).mean(0)
def stats(seed):
    predictions=[read(D/f'learn/{a}{seed}_{0 if a=="F"else 240}.gz')for a in ARMS]
    def stack(name):return np.stack([p[name]for p in predictions],1)
    p=D/'tensors/dev/pairs'
    keys=read(p/'keys.gz')[::2];qs=read(p/'queries.gz')[::2]
    donor=np.array([k[3]for k in keys]);units=np.array([[1,SCALE[q[0]['unit']],SCALE[q[0]['unit']]**2]for q in qs])
    truth=arr(p,'y')[:,0];pred=stack('pairs')
    assert np.max(abs(stack('swap')-pred))<2.e-6
    delta=truth[::2]-truth[1::2];x=pred[::2]-pred[1::2]
    loss=abs(x-delta[:,None,:]);joint=loss.mean(2)
    std=[];reasons=Counter();sides=[];census=Counter()
    for src in sorted((D/'labels/dev').glob('*.gz')):
        v=read(src);r=v['r'];w=v['est']
        for row in v['rows']:
            for s in row['sides']:
                a=s['answer'];reason=a['status']
                reasons[r['task']+'/'+reason]+=1
        if r['root']in set(k[2]for k in keys):
            std.append(w['se']);sides.append(w['means']);census[r['task']]+=1
    assert np.allclose(truth.reshape(-1,2,3)*units[:,None],sides,rtol=2e-6,atol=2e-6)
    band=np.maximum(1.5*np.array(std)/units,.01)
    direction=np.where(abs(delta)>band,np.sign(delta),0.)
    decided=np.where(abs(x)>band[:,None],np.sign(x),0.)
    wrong=direction[:,None,:]*decided<0
    cols={};examples=[]
    for i,key in enumerate(keys):
        examples.append(dict(k=key,q=qs[i],labels=truth[2*i:2*i+2],pred=pred[2*i:2*i+2],units=units[i],band=band[i],
                             delta=delta[i],test=x[i],reverse=wrong[i,-1],risk=joint[i,-1]))
    for key,ix in masks():
        if not ix.any():continue
        u=units[ix];s=loss[ix];j=joint[ix];r=direction[ix,None];d=decided[ix];m=delta[ix];v=x[ix]
        both=np.repeat(ix,2)
        common={a+'-'+b:ci(j[:,ARMS.index(a)]-j[:,ARMS.index(b)],donor[ix])for a,b in ('MN','MC','NC','MF')}
        physical={a+'-'+b:[ci((s[:,ARMS.index(a),l]-s[:,ARMS.index(b),l])*u[:,l],donor[ix])for l in range(3)]for a,b in ('MN','MC','NC','MF')}
        error=abs(pred[both]-truth[both,None,:])
        cols[key]=dict(n=int(ix.sum()),equal=(m==0).sum(0),bandZero=(r==0).sum((0,1)),unitComparable=bool((u==u[0]).all()),
            base=summary(abs(m)*u),baseNorm=summary(abs(m)),score=summary(j),dev=summary(s),mae=summary(s*u[:,None]),
            deltaBrier=summary(s[:,:,0]**2),sideBrier=summary(error[:,:,0]**2),sideMae=summary(error*np.repeat(u,2,axis=0)[:,None]),
            right=(d*r>0).sum(0),wrong=(d*r<0).sum(0),unknown=(d==0).sum(0),false=((r==0)&(d!=0)).sum(0),
            directReverse=(v*m[:,None]<0).sum(0),ci=common,physical=physical)
    old={}
    folder=F/'inputs/pairs_dev';raw=arr(folder,'m');out=stack('old')
    assert len(raw)==104
    dif=raw[::2]-raw[1::2];guess=out[::2]-out[1::2]
    old['P4']=dict(n=len(dif),base=summary(abs(dif)),mae=summary(abs(dif[:,None]-guess)),zero=(dif==0).sum(0))
    folder=F/'inputs/ability_dev';raw=arr(folder,'f');out=stack('ability');q=arr(folder,'q')
    for typ in range(1,7):
        filt=q[:,:,0]==typ
        e=np.abs(out.transpose(0,2,1,3)[filt]-raw[filt][:,None,:3])
        old['Q'+str(typ)]=dict(n=len(e),p=summary(e[raw[filt][:,3]>0,:,0]**2),mae=summary(e[raw[filt][:,4]>0]))
    folder=F/'inputs/value_dev';k=read(folder/'keys.gz')
    valid=np.array([x[1]!='T'for x in k]);v=stack('value');goal=arr(folder,'y').reshape(-1)
    old['value']=dict(n=int(valid.sum()),mae=summary(abs(v[valid]-goal[valid,None])*80))
    panel=timed(stack('time'))
    print(seed,'value',old['value']['mae'].round(4),'P4',cols['all']['score'].round(6),flush=True)
    for key in ['all','R1','R2','R3','R4','confirmed']:
        z=cols[key];print(key,np.round(z['ci']['M-N'],6),z['equal'],z['wrong'][-1],flush=True)
    save(D/f'learn/stats{seed}.gz',dict(groups=cols,regression=old,temporal=panel,reasons=reasons,samples=examples))
def timed(out):
    base=D/'tensors/dev/time';raw=arr(base,'y');qs=read(base/'queries.gz');keys=read(base/'keys.gz')
    groups=defaultdict(lambda:defaultdict(list))
    for i,(key,questions)in enumerate(zip(keys,qs)):
        for j,q in enumerate(questions):
            goal=raw[i,j];p=out[i,:,j];s=SCALE[q['unit']]
            task=q['task'];kind=q['op'];y=goal[0]
            hold=(kind=='joint'and q['window']==2 or q['other']is not None and q['other']<q['target'] and q['window']==4)
            e=abs(p-goal)*[1,s,s*s]
            stats=np.column_stack((e[:,0]**2,e[:,1:],((p[:,0]>.5)!=y)))
            for group in (task,task+'_'+key[5],kind,kind+'_'+str(q['window']),*([task+'_unseen']if hold else [])):
                groups[group][key[2]].append(stats)
    result={}
    for g,v in groups.items():
        a=[summary(o)for o in v.values()]
        result[g]=dict(n=len(a),metrics=summary(a))
    return result
if __name__=='__main__':
    for s in [120,121,122]:stats(s)
