"""Second reader for the development trial. Cluster resampling independent of rp_effects."""
from night import *
from hashlib import sha256
import csv
from statistics import mean
HOME=X/'paired'
ARM=('P0','P1-MC','P1-TD')
def csvrows(name):
    with (RES/name).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def entry(p):
    rows=[];witness=[];counts=Counter()
    all0=read(HOME/'triple.json')
    assert all0['failed']==0 and all0['passed']==512
    for ref in all0['refs']:
        out=read(open_pin(ref));ix=obj(open_pin(out['index']))
        for r in ix['parents']:
            v=obj(open_pin(r));s=v['item']['seed'];room=v['item']['room'];answers=v['answers']
            assert v['item']==p['entries'][len(rows)]
            values=[]
            for name in ARM:
                game=answers[name]
                f,=game['world']['settled']
                y=int(f['hp']) if f['win'] else 0
                assert game['resource_proof']['steps']==len(f['actions'])+v['item']['start']
                assert game['certified'] and game['summary']['Y']==y
                assert game['info']['invalid']==0 and game['version']==name
                assert game['world']['audit_root_public']==answers['P0']['world']['audit_root_public']
                counts[f'{name}/C']+=len(f['cs'])
                key='B40' if name=='P0' else name
                for k,n in game['lanes'].items():
                    assert k.startswith(f'{key}/2/{room}/')
                    counts[k]+=n
                values.append([int(f['win']),y,f['potions']])
            rows.append((s,room,values))
            for tag in ('P1-MC','P1-TD'):
                z=answers[tag];a=answers['P0']
                old=a['world']['tape'];new=z['world']['tape']
                same=next((i for i,(x,y) in enumerate(zip(old,new)) if x!=y),min(len(old),len(new)))
                def bystep(actor):
                    log={q['step']:q for q in actor['world']['search_log']}
                    return {q['step']:(q,log[q['step']]) for q in actor['info']['b_receipts'] if q['step']<=same}
                left,right=bystep(a),bystep(z)
                for t in sorted(set(left)|set(right)):
                    if t not in left or t not in right:
                        counts[f'{tag}/{room}/unpaired_request']+=1;continue
                    (x,l),(y,h)=left[t],right[t]
                    if x['board']!=y['board']:
                        counts[f'{tag}/{room}/unmatched_board']+=1;continue
                    def gap(q,log):
                        if q['quote'] is None:return None
                        g=log['scores'][q['chosen']]-q['quote']
                        assert (g>1)==q['applied']
                        return g
                    lx,ly=gap(x,l),gap(y,h)
                    route=l['options'][x['chosen']]['actions']!=h['options'][y['chosen']]['actions']
                    witness.append(dict(s=s,room=room,step=t,entry=v['item']['start'],model=tag,
                             old=x['applied'],new=y['applied'],changed=route,old_gap=lx,new_gap=ly,
                             outcome_difference=values[ARM.index(tag)][1]-values[0][1],raw=r['sha256']))
    return rows,witness,counts
def conditions(p):
    results={'C':[],'alternative':[]}
    checked=Counter()
    for it in p['roots']:
        z=obj(HOME/'labels'/f"{it['seed']}.json.gz")
        assert z['ok'] and it==z['allocation']
        for j,g in enumerate(z['data']['observations']):
            assert g['key']==it['keys'][j]
            checked['nested']+=g['proof']['nested']
            for t,c in enumerate(z['root']['candidates']):
                vals=[]
                for n in ARM:
                    r,=[q for q in g['results'] if (q['candidate'],q['version'])==(c['id'],n)]
                    assert r['verified'] and r['proof'] and r['key']==g['key']
                    f=r['settlement']
                    assert f['cs'][0][1]==c['endpoint']
                    end=f['cs'][0][0]
                    use=sum(a[2].startswith('DrinkPotion') for a in f['actions'][end+1:])
                    vals.append([int(f['win']),f['hp'] if f['win'] else 0,use])
                    checked['proofs']+=1
                results[('C','alternative')[t]].append((it['seed'],it['room'],vals))
    return results,checked
def evaluate(panel,results):
    targets=csvrows(('triple' if panel=='entry' else 'common')+'-effects.csv')
    summary=[]
    for room in ('all',*TIERS):
        data=[v for v in results if room=='all' or v[1]==room]
        y=np.asarray([v[2] for v in data],dtype=float)
        fam=sorted(set(r[0] for r in data))
        idx={s:i for i,s in enumerate(fam)}
        ids=[idx[r[0]] for r in data]
        for i,j in ((0,1),(0,2),(1,2)):
            a,b=ARM[i],ARM[j]
            r,=[v for v in targets if (v['panel'],v['room'],v['before'],v['after'])==(panel,room,a,b)]
            d=y[:,j]-y[:,i]
            assert int(r['N'])==len(data) and int(r['families'])==len(fam)
            assert int(r['gain'])==sum(d[:,0]==1) and int(r['lost'])==sum(d[:,0]==-1)
            # Reproduce the empirical draw by multiplicity, without using the producer's aggregated sums.
            seed=int(sha256(orjson.dumps(['paired-data1',[panel,room,a,b]])).hexdigest()[:15],16)
            rng=np.random.default_rng(seed);samples=[]
            for block in range(20):
                x=rng.integers(len(fam),size=(500,len(fam)))
                weight=np.array([np.bincount(row,minlength=len(fam)) for row in x])[:,ids]
                samples.append((weight@d)/weight.sum(1)[:,None])
            lo,hi=np.percentile(np.vstack(samples),[2.5,97.5],axis=0)
            for k,key in enumerate(('win','Y','used')):
                assert np.allclose([float(r[key+t]) for t in ('','_lo','_hi')],[d[:,k].mean(),lo[k],hi[k]],atol=1.e-10)
            if panel!='entry' or room!='all':continue
            rng=np.random.default_rng(260617)
            elite=np.array([v[1]=='Elite' for v in data])
            balanced=[]
            for _ in range(80):
                z=rng.integers(len(fam),size=(250,len(fam)))
                w=np.array([np.bincount(x,minlength=len(fam)) for x in z])[:,ids]
                balanced.append(sum(.5*w[:,mask]@d[mask]/w[:,mask].sum(axis=1)[:,None] for mask in (elite,~elite)))
            bounds=np.quantile(np.vstack(balanced),[.025,.975],axis=0)
            for k,metric in enumerate(('win','Y','used')):
                summary.append(dict(before=a,after=b,metric=metric,mean=d[:,k].mean(),low=bounds[0,k],high=bounds[1,k]))
    return summary
def main():
    gate(1200000000,True)
    p=obj(HOME/'allocation.json.gz')
    rows,witness,counts=entry(p)
    panels,checked=conditions(p)
    extra=evaluate('entry',rows)
    for k,z in panels.items():evaluate(k,z)
    assert len(rows)==512 and len(panels['C'])==512
    table('balanced-pilot.csv',extra)
    emit('shared-prefix.json.gz',witness)
    exposure=[]
    for actor in ARM[1:]:
        for room in TIERS:
            z=[x for x in witness if x['room']==room and x['model']==actor]
            cell=Counter((v['old'],v['new']) for v in z)
            revoked=[v for v in z if v['old'] and not v['new']]
            exposure.append(dict(after=actor,room=room,compared=len(z),both=cell[True,True],neither=cell[False,False],
                cancelled=cell[True,False],added=cell[False,True],different_deterministic=sum(v['changed'] for v in revoked),
                unquoted=sum(v['old_gap'] is None or v['new_gap'] is None for v in z)))
    table('common-B.csv',exposure)
    emit('pair-verification.json',dict(counts=counts,checks=checked,program=sha(HERE/'rp_review.py'),
        aggregates={f:sha(RES/f) for f in ('triple-effects.csv','common-effects.csv','balanced-pilot.csv')},
        sources=pin(HOME/'allocation.json.gz'),crosschecked=27))
    print(extra[7],checked,flush=True)
if __name__=='__main__':main()
