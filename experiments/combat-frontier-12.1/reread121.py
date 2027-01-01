"""Second numerical implementation. Consumes only immutable records and tensors."""
from lab121 import *
import numpy as np
D=W/'v4'
def check(a,b,e=2.e-6):
    assert np.allclose(a,b,rtol=0,atol=e),(str(a)[:90],str(b)[:90])
def graph():
    out=[]
    for h in sorted((D/'back').glob('*_*.gz')):
        if h.name.startswith('check'):continue
        z=read(h);a,b,c,p,q,u,v=z['runs']
        assert a['req']==b['req']==c['req']==p['req']==q['req']
        assert a['den']==b['den']==c['den']and a['other']==b['other']
        assert a['raw']==b['raw'] and a['used'] and not b['used']
        assert p['after']!=a['after']and b['after']==q['after']and u['after']==v['after']
        assert a['before']==b['before']==c['before']
        assert all(min(g[2:])>0 for g in c['partial'])and len(c['partial'])==12
        path=next(f for f in (W/'exports2').glob('*.npz')if digest(f)==z['archive'])
        with np.load(path,allow_pickle=False)as g:
            start=0
            for name,shape,j,k,res in z['table']:
                assert j==start and k-j==math.prod(shape)
                d=g['g_on'][j:k]-g['g_off'][j:k]
                e=g['g_only'][j:k]*g['weight'].item()
                assert np.all(abs(d-e)<=2.e-6+2.e-5*abs(e))
                check(abs(d-e).max(),res,1.e-8)
                start=k
            assert start==len(g['g_on'])
            check(g['loss_on']-g['loss_off'],g['weight']*g['p4_loss'])
            if h.stem.startswith('joint'):
                j=int(h.stem.split('_')[1])
                step=read(D/'models/M120/train.gz')['steps'][j-1]
                assert a['req']==step['req']
                check(step['loss'],a['loss'])
                check(step['p4'],c['loss'])
            out.append([h.stem,start,float(max(abs(g['g_on']-g['g_off']))),max(s[-1]for s in z['table']),a['loss']-b['loss']])
    assert len(out)==4
    return out
def readlife():
    src=F/'inputs/value_dev';keys=read(src/'keys.gz')
    ids=[i for i,k in enumerate(keys)if k[1]in ('N','G')]
    values=np.load(src/'y.npy').flatten().astype(float)*80
    raw=np.load(src/'z.npy').astype(float)
    event=read(W/'frozen/ledger.gz')
    assert [x[0]for x in event]==ids
    out={}
    for p in sorted((W/'frozen').glob('*_full.gz')):
        baseline=read(p);log=read(F/'review/outputs'/p.name)
        proof=[]
        for k in range(3):
            y=[];vals=[];groups=defaultdict(dict)
            for i,h,data,*_ in event:
                paid,gain,left,alive,tail=data[k]
                assert h+gain-paid==left
                check([h,tail+left],[80*raw[i,0],values[i]],2.e-5)
                pred=log['z'][i][k]
                l,r,d,t=[pred[j]*scale for j,scale in ((0,25),(1,15),(2,80),(11,60))]
                reconstruct=80*raw[i,0]+r-l
                assert abs(reconstruct-left)<=abs(l-paid)+abs(r-gain)+2.e-5
                vals.append([log['mu'][i][0]*80,d+t,reconstruct+t,80*raw[i,0],d,reconstruct,l,r,t])
                y.append([values[i]]*4+[left,left,paid,gain,tail])
                _,kind,donor,root,side,col,at,_=keys[i]
                if kind=='G'and at==0:groups[root,col][side]=len(vals)-1
            ref=baseline['life'][k]
            check(vals,ref['raw'],.0002)
            diff=np.subtract(vals,y)
            mae=np.abs(diff).mean(0)
            check(mae,ref['all']['mae'],.0002)
            by=defaultdict(list)
            for (r,w),g in groups.items():
                a,b=sorted(g)
                # The frozen gap table prices every readout against final settlement.
                by[r].append(np.subtract(vals[g[a]],vals[g[b]])-(y[g[a]][0]-y[g[b]][0]))
            err=np.mean([abs(np.mean(v,axis=0))for v in by.values()],0)
            check(err,ref['gaps']['per_root']['mae'],.0002)
            proof.append([mae,err])
        shapes=[];query=np.load(F/'inputs/ability_dev/q.npy');f=np.load(F/'inputs/ability_dev/f.npy')
        for mode,r in baseline['arms'].items():
            strength=np.array([0,20,30,10,1,30,5])[query[:,:,3].astype(int)]
            prob,val,sq=np.array(r['f']).transpose(2,0,1)
            val=val*strength;sq=sq*strength**2
            greater=(val**2>sq*prob+1.e-6)
            invalid=(prob<0)|(prob>1)|(val< -1.e-6)|(sq< -1.e-6)|greater|((prob==0)&((val!=0)|(sq!=0)))
            invalid|=(query[:,:,3]==4)&((val>prob+1.e-6)|(sq>val+1.e-6))
            assert int(invalid.sum())==sum(x['bad']for x in r['groups'])
            q=(f[:,6,3]>0)&(f[:,7,3]>0);amount=int((prob[q,7]>prob[q,6]+1.e-6).sum())
            assert q.sum()==531
            if p.stem==KB and mode=='raw':assert amount==95
            if mode=='both':assert not invalid.any() and amount==0
            check(np.mean(abs(np.array(r['value'])-values[ids])),r['mae'])
            stats=Counter({name:float(m)for name,m in [('violations',invalid.sum()),('negative',np.sum(sq<0)),('pair',amount)]})
            cm=f[:,:,4]>0
            stats.update(brier=float(np.mean((prob[f[:,:,3]>0]-f[:,:,0][f[:,:,3]>0])**2)),
               m1=float(np.mean(abs(val[cm]-f[:,:,1][cm]*strength[cm]))),
               m2=float(np.mean(abs(sq[cm]-f[:,:,2][cm]*(strength[cm]**2)))))
            shapes.append([mode,stats])
        out[p.stem]=dict(life=proof,moments=shapes)
    assert len(out)==6
    return out
def learn():
    out={}
    for g in ('dev','train'):
        folder=D/f'tensors/{g}/pairs'
        keys=read(folder/'keys.gz')[::2];goals=np.load(folder/'y.npy')[:,0]
        hit=set();units={'R1':30,'R2':20,'R3':30,'R4':20};groups=Counter()
        for i,key in enumerate(keys):
            path=D/f'labels/{g}/{key[2]}.gz';v=read(path);r=v['r']
            assert r['donor']==key[3]and r['task']==key[6]and r['source']==key[5]
            assert r['root']not in hit;hit.add(r['root'])
            assert len(v['rows'])==8
            mat=np.zeros((2,3))
            for w in v['rows']:
                for j,item in enumerate(w['sides']):
                    a=item['answer'];assert a['hit']is not None
                    if a['hit']:
                        num=a['value']/units[key[6]];mat[j]+=np.array([1,num,num*num])/8
            groups[key[5]+' '+key[6]]+=1
            check(mat,goals[i*2:i*2+2])
        assert len(groups)==16 and min(groups.values())>=2 and len(hit)>=(128 if g=='train'else 48)
        out[g]=groups
        if g=='train':continue
        for seed in (120,121,122):
            ref=read(D/f'learn/stats{seed}.gz');vals=[]
            for a in 'FCNM':
                preds=read(D/f'learn/{a}{seed}_{0 if a=="F"else 240}.gz')
                z=np.array(preds['pairs'])
                check(z,preds['swap'])
                residual=z-goals
                vals.append(abs(residual[1::2]-residual[::2]).mean(1))
                q=read(D/'tensors/dev/time/queries.gz');answer=np.load(D/'tensors/dev/time/y.npy')
                xx=read(D/'tensors/dev/time/keys.gz');brier=defaultdict(lambda:defaultdict(list))
                for j,items in enumerate(q):
                    for k,t in enumerate(items):
                        brier[t['task']][xx[j][2]].append((preds['time'][j][k][0]-float(answer[j,k,0]))**2)
                for task,v in brier.items():
                    check(np.mean([np.mean(h)for h in v.values()]),ref['temporal'][task]['metrics']['FCNM'.index(a)][0])
            for task in ['all',*units]:
                sel=[i for i,v in enumerate(keys)if task in ('all',v[6])]
                value=np.asarray(vals)[:,sel].mean(1)
                check(value,ref['groups'][task]['score'])
                check(value[-1]-value[-2],ref['groups'][task]['ci']['M-N'][2])
    return out
def evidence():
    natural=read(W/'frozen/natural.gz');fit=read(F/'evidence/fit.gz')['dev']
    old=read(F/f'review/outputs/{KB}.gz')
    coefs=read(F/'evidence/beta.json')['modes']['both_residual']
    errors=[];matches=0
    for a,base in zip(natural['rows'],fit,strict=True):
        ix,donor,y,h,reported,_,_,_,design=a
        v,near,_=base['base'];t=old['z'][ix][0];u=t[11]*60
        adj=np.dot(design,coefs)if design else np.zeros(2)
        v1,near1=base['both_residual']
        check(adj,[v1-v,near1-near],.00002)
        recon=base['b']['hp']-t[0]*25+t[1]*15
        prices=[v,v1,v+near1-near,near+u,near1+u,recon+u,base['metadata_residual'][0]]
        check(prices,reported,.0002)
        matches+=bool(base['plan']and base['plan']['strict'])
        assert [y,h]==base['yp']
        errors.append(abs(np.array(prices)-y))
    assert matches==1 and len(errors)==222
    check(np.mean(errors,0),natural['stats']['all']['mae'][:7],.0002)
    fixed=read(W/'frozen/matched.gz');real=read(W/'results/history.gz')
    roster=read(F/'common/fixed.gz');frames=Counter();comp=defaultdict(list);changes=Counter()
    stages=[];reject=Counter()
    for item in roster:
        k=item['root'];live=read(W/f'decisions/{k}.gz');offline=read(W/f'offline/{k}.gz')
        common=read(W/f'common/{k}.gz');candidates=common['scores']
        keys=read(F/f'aligned2/{k}.gz')
        assert keys['key']==common['key'] and all(x['key']==common['key']for x in keys['trials'].values())
        for name,v,h,hp,settled,u,l,g,current,inputs,reported in common['leaves']:
            delta=np.dot(inputs,coefs)if inputs is not None else [0.,0.]
            check([v+delta[0],h+delta[1]],[settled,hp])
            check([v,settled,v+delta[1],h+u,hp+u,current-l+g+u],reported[:6])
            frames['priced']+=1
        for _,i,_,sign,before,after,den in common['inject']:
            for j,w in enumerate(before):
                if w is None:assert after[j]is None
                else:check(after[j]-w,sign/den if j==i else 0.)
            frames['shock']+=1
        baseline=live['arms']['Plan'];picks={}
        for a,row in live['arms'].items():
            root=row['trace']['f6'];dec=root['result7']
            assert live['t']['words']==root['offer']['words']
            assert live['t']['prefix']+root['commit']==row['tape'][:len(root['commit'])+live['t']['step']]
            assert row['pick']==root['pick']==dec['pick']
            assert dec['steps'][0]['job']==baseline['trace']['f6']['result7']['steps'][0]['job']
            for s in dec['steps']:
                if s['job']['depth']!=1:continue
                for e,y in zip(s['evidence'],s['values'],strict=True):
                    allscores=[r['score']for r in e if r.get('score')is not None]
                    if len(allscores)==len(e):check(math.fsum(allscores)/len(e),y,.0002)
                    else:reject['missing']+=1
            picks[a]=[dec['initial'],dec['base'],dec['pick']]
        stages.append(picks)
        prices=defaultdict(dict)
        for r in read(F/f'proof/fixed/{k}.gz')['rows']:
            prices[item['actions'][r['a']]][r['key']]=r['hp']
        base=picks['Plan'][-1]
        for choice,u in prices.items():
            if choice==base:continue
            assert set(u)==set(prices[base])and len(u)==16
            dy=math.fsum(u[w]-prices[base][w]for w in u)/16
            for tag,series in [('frozen',[candidates[t]for t in ('B','E','H','T0','T1','L','meta')]),
                               ('new',[offline[t]for t in ('Plan','F','C','N','M','H')])]:
                ok=all(s['values'][choice]is not None and s['values'][base]is not None for s in series)
                for name,idx,accept in [('before','c',True),('after','values',ok),('matched','c',ok)]:
                    if not accept:continue
                    vec=[abs(s[idx][choice]-s[idx][base]-dy)for s in series]
                    comp[tag,name,k].append(vec)
    for pair,ev in real['changes'].items():
        a,b=pair.split('-')
        change=sum(np.not_equal(v[a],v[b]).astype(int)for v in stages)
        check(change,ev['change'])
    for (a,y)in [('new',real['metrics']),('frozen',fixed['groups'])]:
        for level in ('before','after','matched'):
            rows0=[v for (tag,z,k),v in comp.items()if tag==a and z==level]
            if a=='frozen'and level!='before':continue
            ref=y[level]if a=='new'else y['C1']
            check(np.mean([np.mean(x,0)for x in rows0],0),ref['mae'if a=='new'else 'mean'])
            assert sum(len(v)for v in rows0)==ref['pairs']
    # Independently reconstruct the common post intersection of all historical endpoints.
    original=read(F/'brief/gatebook.json')['fixed']
    passed=[]
    for item in roster:
        k=item['root'];pred=read(W/f'common/{k}.gz')['scores'];z=item['picks']['Plan']
        vals=defaultdict(list)
        for line in read(F/f'proof/fixed/{k}.gz')['rows']:vals[item['actions'][line['a']]].append(line['hp'])
        for j in item['actions']:
            if j==z:continue
            if any(None in (item['same'][tag]['values'][j],item['same'][tag]['values'][z])for tag in original):continue
            series=[pred[t]for t in ('B','E','H','T0','T1','L','meta')]
            if any(None in (s['values'][j],s['values'][z])for s in series):continue
            truth=np.mean(vals[j])-np.mean(vals[z])
            passed.append([k,[[abs(v[level][j]-v[level][z]-truth)for v in series]for level in ('c','values')]])
    assert len(passed)==144
    by=defaultdict(list)
    for k,v in passed:by[k].append(v)
    mean=np.mean([np.mean(v,0)for v in by.values()],0)
    for i,name in enumerate(('matchedC1','matchedAfter')):check(mean[i],fixed['groups'][name]['mean'])
    return dict(stages=len(stages),natural=len(errors),strict=matches,common=mean,frames=frames,invalid=reject)
if __name__=='__main__':
    guard()
    results={}
    for fn in (graph,readlife,learn,evidence):
        results[fn.__name__]=fn()
        print(fn.__name__,'OK',flush=True)
    save(D/'audit/independent.gz',results)
