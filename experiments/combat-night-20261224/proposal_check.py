"""Compare per-route projected resources with the true board BEFORE stopping. No synthetic C input."""
from nbase import *
def check_data(z):
    a=z['nplan'];pub=z['submission']['public'];b=pub['board']
    if a['scope']!='used':return [],[]
    assert len(b['enemies'])==1
    enemy=b['enemies'][0]
    life=enemy['hp']+enemy['block']
    edges={tuple(x[1]):x for x in a['edges']}
    stops={tuple(x[1]):x[2]for x in a['stops']}
    assert len(edges)==len(a['edges'])==z['stats']['steps']
    rows=[];deviations=[]
    for keys,admitted,est,score,win,rng,idx in a['paths']:
        path=tuple(admitted)
        if idx is not None:assert z['options'][idx]['actions']==admitted and idx in a['pure']
        if len(keys)!=len(path) or path not in edges:
            rows.append(['not_executed',idx,[]]);continue
        actual_keys=[edges[path[:i+1]][2] for i in range(len(path))]
        assert actual_keys==keys,(actual_keys,keys)
        paid=sum(10<=x<15 for x in keys)
        stop=stops.get(path)
        resource=[]
        if win:
            # Death also emits terminal; check retained HP, or Death must never count.
            ok=stop=='terminal' and idx is not None and z['options'][idx]['end']['hp']>0
            status='hit_kill' if ok else 'reveal_before_predicted_kill' if stop in ('mechanism_rng','unknown_draw') else 'false_kill'
        elif rng:
            status='reveal' if stop in ('mechanism_rng','unknown_draw') else 'other_stop'
        else:
            assert keys[-1]==15
            _,_,_,hp,energy,block,strength,dex,e,nib,bag,hand,code=edges[path]
            assert code=='EndTurn'
            if len(e)!=1:
                status='changed_target'
            else:
                foe,armor,vul,weak=e[0]
                real=dict(hp=hp,e=energy,block=block,strength=strength,dex=dex,damage=life-foe-armor,vul=vul,weak=weak)
                for k,v in real.items():
                    if est[k]!=v:resource.append([k,est[k],v])
                if len(bag)!=len(b['potions'])-paid:resource.append(['potion_count',len(b['potions'])-paid,len(bag)])
                realnib=dict(b['relics']).get('PenNib')
                if realnib is not None and nib!=(realnib+est['swings'])%10:resource.append(['nib',(realnib+est['swings'])%10,nib])
                status='pre_mismatch' if resource else 'pre_exact'
        if status in ('pre_mismatch','false_kill','other_stop','changed_target'):
            deviations.append([list(path),[b['hand'][i]['kind'] if i<10 else i for i in keys],status,resource,stop,idx])
        rows.append([status,idx,resource])
    return rows,deviations
def inspect(tag,arm):
    path=T/'roots'/tag
    d=read(path/'done.gz');cfg=read(path/'lock.json');assert cfg['flags']=='detail'
    rows=[];scope=Counter();summ=Counter();issues=[];made=Counter();mechanisms=Counter();broken=Counter()
    for i in range(cfg['detail']):
        f=path/f'full/{i}-{arm}.gz'
        if not f.exists():
            assert read(path/f'items/{i//128:04d}/{i}.gz')['force'] is None
            continue
        a=read(f)
        z=a['world']['search_log'][0];p=z['nplan'];pub=z['submission']['public']['board']
        assert not z['stats']['invalid']
        r,e=check_data(z)
        src=read(path/f'items/{i//128:04d}/{i}.gz')
        assert src['pub']==z['submission']['public']
        sc=Counter(q[0]for q in r)
        scope[p['scope']]+=1
        made.update({'nominated':len(p['paths']),'matched':len(p['pure']),'has_plan':int(p['scope']=='used'),
               'changed_roots':int(bool(p['counter']['changed'])),'at_least_one':int(bool(p['pure'])),
               'saturated':int(p['counter']['truncated'])})
        summ.update(sc)
        if e:
            issues.append([i,src['enc'],e])
            mechanisms.update(q[0]for q in pub['enemies'][0]['powers'])
            broken.update(k for k,_,_ in [diff for op in e for diff in op[3]])
        rows.append([i,fh(f),r])
    p=path/f'{arm}-projection.gz'
    put(p,dict(method=fh(Path(__file__)),scope=scope,made=made,status=summ,issues=issues,rows=rows,broken=broken,fields=mechanisms))
    print(tag,arm,len(rows),scope,made,summ,'roots',len(issues),broken,mechanisms.most_common(6),flush=True)
if __name__=='__main__':
    for t in sys.argv[2:]:inspect(t,sys.argv[1])
