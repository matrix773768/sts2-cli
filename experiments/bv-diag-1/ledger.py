"""Read only allocated IDs. Verify immutable observations, witnesses and pairing before aggregation."""
from physical import *
from sources import index
SCORES=R.parent/'V8-BOSS-1-run-d4aafd69'
P=W/'plans/principal'
def prior():
    assert digest(SCORES/'predictions.json')=='23cf982f19cdac4084fda6a67a4985c2d279064daf98f2dd6b2aab80e6697f70'
    z=load(SCORES/'lock.json')
    assert z['scores']==digest(SCORES/'predictions.json') and z['model']==WEIGHT and z['index']==digest(OUT/'boss-index.json.gz')
    assert digest(SCORES/'eligibility.json')=='e2babd53efe4e92a0f2fc7180b764c699105f721be0fa86f9cbd0cddbe8d00e0'
    meta=load(SCORES/'eligibility.json')
    scores=load(SCORES/'predictions.json')
    old=index()
    assert len(scores)==len(meta)==len(old)==1019
    ex={int(x['world']) for x in readcsv(RES/'population.csv') if x['allocation']=='N/PetrifiedToad'}
    assert ex=={int(i) for i,v in meta.items() if any(x['toad'] for x in v.values())}
    assert 97==sum(any(q['opening']!=q['hp'] for q in v.values()) for v in old.values())
    return scores,old
def frozen():
    reg=load(RES/'design.json')
    z=load(RES/'lock.json')
    assert digest(RES/'design.json')==z['design']
    assert digest(RES/'forecasts.gz')==z['pred'] and digest(RES/'growth-allocation.gz')==z['assign']
    assert digest(W/'frame.gz')==reg['frame'] and digest(RES/'keys.json.gz')==reg['keys']
    assert binaries()==reg['native']
    for n,h in reg['source'].items():assert digest(D/n)==h
    for name,h in z['files'].items():assert digest(P/name)==h
    return load(P/'allocation.gz')
def observe(plan,receipt,path):
    receipts,markers=receipt
    r=plan['r']
    out={};errs=[]
    for idx,q,t in jobs(plan,False):
        i,z=receipts[tuple(idx)]
        assert markers[i]==[idx,sig(q)] and idx==z['id']
        f=path/f'{i:04d}.gz'
        assert digest(f)==z['hash']
        v=load(f)
        assert v['id']==idx and v['request']==sig(q)
        if not z['ok'] or z['blocked']:
            errs.append([idx,z.get('blocked') or z.get('failure')])
            continue
        assert v['attempted'] and v['proof']=='FULL' and v['boundary']==z['retrace'] and z['actions']==sig(v['tape'])
        assert not v.get('blocked') and not v.get('failure')
        assert v['net']==v['hp']-v['end'] and bool(v['win'])==bool(v['end']>0)
        for k in 'bc':assert v['counts'].get(k+'_passed',0)==v['counts'].get(k+'_submitted',0)
        if q['hp']=='full':assert not v['spent']
        arm=idx[-1]
        src=plan['evidence'][arm[-1]]['source'] if 'tasks' in plan else t['endpoint']
        assert t['build']==pub.fingerprint(src) and t['source']==sig(src)
        assert v['hp']==src['max' if q['hp']=='full' else 'hp']
        assert v['initial']['deck']==src['deck'] and v['initial']['instances']==src['instances']
        out[tuple(idx[1:])]={k:v[k] for k in ('win','net','opening','hp','end','spent')}
    return out,errs
def export():
    assignments=frozen();run=load(RES/'production.json')
    scores,old=prior()
    losses=[];growth=[];all_b=[];all_g=[];rejections=[]
    volume=Counter();seen=set();book=set();donors=set()
    for turn in range(run['cycles']):
        for k,n in [('B',32),('G',8)]:
            name=f'{k}{turn:02}'
            path=W/'work'/name
            assert digest(path/'verified.gz')==run['verified'][name]
            z=load(path/'verified.gz');assert digest(path/'lock.gz')==z['lock']
            y=load(path/'lock.gz')
            expected=assignments[k.lower()][turn*n:(turn+1)*n]
            assert len(y['refs'])==n and len(y['ids'])==z['assigned']==z['dispatched']==len(z['rows'])
            volume[k+'_assigned']+=z['assigned']
            rows={tuple(x['id']):(i,x) for i,x in enumerate(z['rows'])}
            assert len(rows)==len(z['rows'])
            for (rel,h),a in zip(y['refs'],expected,strict=True):
                assert W/rel==P/(a['id']+'.gz') and digest(W/rel)==h
                plan=load(W/rel)
                r=plan['r']
                assert all(r[key]==val for key,val in a.items())
                uid=r['id']
                assert uid not in seen
                seen.add(uid)
                cells,errors=observe(plan,(rows,y['ids']),path)
                volume[k+'_valid']+=len(cells)
                if errors:rejections.extend(errors)
                valid=[]
                for (_,m,j),key,tasks in units(plan):
                    assert tuple(key) not in book
                    book.add(tuple(key))
                    if any((m,j,t) not in cells for t in tasks):continue
                    res={t:cells[m,j,t] for t in tasks}
                    valid.append(dict(m=m,k=j,key=key,cells=res))
                if k=='B':
                    s=r['world'];pred=plan['pred']
                    prior_pred={x['arm']:x for x in scores[str(s)]}
                    assert all(old[s][a]['fingerprint']==r['arms'][a]['fingerprint'] for a in 'LP')
                    assert all(ev['opening']==old[s][a]['opening'] for a,ev in plan['evidence'].items())
                    all_b.append(dict(id=uid,world=s,boss=r['boss'],pred=pred,original=old[s],scores=prior_pred,rows=valid,complete=not errors))
                    if errors:continue
                    for v in valid:
                        losses.append(dict(world=uid,key=v['k'],**{t:v['cells'][t]['net'] for t in ('N_L','N_P','R_L','R_P')},
                            **{'pred_'+t:pred[t]['loss'] for t in ('N_L','N_P','R_L','R_P')}))
                else:
                    donors.update(d['seed'] for d in r['suffix'])
                    info=dict(root=uid,stage=r['stage'],horizon=r['horizon'])
                    all_g.append(dict(**info,world=r['rc']['seed'],h=r['h'],requested=r['requested'],t=r['start']['t'],
                        boss=r['start']['boss'],first=[r[t] for t in 'ABL'],suffix=r['suffix'],rows=valid,complete=not errors,
                        supply=[x['supply'] for x in plan['pairs']],edit=[x['edit'] for x in plan['pairs']],
                        drift=sum(len(y['drift']) for x in plan['pairs'] for tag in 'AB' for y in x[tag]['moves']),
                        split=sum(a['pick']!=b['pick'] for x in plan['pairs'] for a,b in zip(x['A']['moves'],x['B']['moves'],strict=True)),
                        skips={t:sum(y['pick']==3 for x in plan['pairs'] for y in x[t]['moves']) for t in 'AB'}))
                    if errors:continue
                    for v in valid:
                        growth.append(dict(**info,m=v['m'],k=v['k'],A=v['cells']['A']['net'],B=v['cells']['B']['net']))
    assert donors.isdisjoint({x['world'] for x in all_b+all_g})
    assert volume['B_assigned']+volume['G_assigned']==len(rejections)+volume['B_valid']+volume['G_valid']
    volume.update(B_analysis=4*len(losses),G_analysis=2*len(growth))
    return dict(B=all_b,G=all_g,volume=volume,rejections=rejections),losses,growth
def main():
    z,b,g=export()
    dest=RES/'observations.gz'
    if dest.exists():assert sig(load(dest))==sig(z)
    else:
        save(dest,z)
        writecsv(RES/'boss-loss.csv',b)
        writecsv(RES/'growth-loss.csv',g)
    print(z['volume'],len(z['rejections']),stamp())
if __name__=='__main__':main()
