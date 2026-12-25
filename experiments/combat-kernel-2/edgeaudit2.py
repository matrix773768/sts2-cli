from reader2 import *
labels='strike defend power hidden_draw known_draw choice EndTurn attack other_card potion_or_other'.split()
returns='continue native_error C hidden_draw other_rng settlement'.split()
def audit():
    out=[];events=collections.Counter()
    edges=np.zeros((3,3,10,6,18),dtype=np.int64)
    for x in load(K/'edges/pass.json'):
        f=K/'edges/proof'/f"{x['i']}-RC-0.gz";assert x['proof']==digest(f)
        a=load(f);verify(a)
        u=a['world']['search_log'][0];m=u['nplan']['micro']
        c=load(K/'cuts.gz')[x['i']]
        equivalent(a,load(K/'anchors/cuts'/f"{c['i']}-{c['n']}.gz"))
        assert x['n']==u['stats']['steps']==m['checks'] and len(m['matrix'])==9
        for rd,arm,v in m['matrix']:
            z=np.asarray(v);assert z[:,:,0].sum()==x['n']
            edges[rd,arm]+=z
        s=u['stats'];enc=s['stops'].get('C',0)-s['duplicates']
        assert enc+s['terminal']==u['count']
        events.update(baseline_roots=1,prefix_json=len(u['prefixes']),end_json=u['count'],terminal_json=s['terminal'],encode=enc,duplicate=s['duplicates'],logical=x['n'])
    assert np.all(edges[:,:,:,:,0]==edges[0,0,:,:,0])
    for rd in [-1,0,1,2]:
        for a,arm in enumerate(('RC','V','H')):
            e=edges[:,a].sum(0)if rd<0 else edges[rd,a]
            for i,typ in enumerate(labels+['all']):
                for j,result in enumerate(returns+['all']):
                    v=e[i:i+1 if i<10 else None]if i<10 else e
                    if j<6:v=v[:,j:j+1]
                    line=v.sum((0,1));n=int(line[0])
                    if not n:continue
                    item=dict(round='combined'if rd<0 else rd,arm=arm,action=typ,result=result,edges=n//(3 if rd<0 else 1))
                    for k,val in zip(('rule','advance','setup','fork_drop','queue'),line[1:6]):
                        item[k+'_us']=round(float(val)/n/1e3,5)
                        item[k+'_per_s']=round(1e9*n/val,2)if val else ''
                    for k,idx in zip(('allocs','requested_B','queue_allocs','queue_B'),(6,7,14,15)):
                        item[k]=round(float(line[idx])/n,4)
                    for k,idx in zip(('full','reduced','board','perfect','known_cards','resets_two_passes'),(8,9,10,12,13,16)):
                        item[k+'_per_k']=round(1000*float(line[idx])/n,4)
                    item['project_us']=round(float(line[11])/n/1e3,4)
                    out.append(item)
                    if rd<0 and typ=='all'and result in ('all','continue'):print(arm,result,*[item[k]for k in ('edges','rule_us','advance_us','setup_us','fork_drop_us','queue_us','allocs','requested_B','full_per_k','reduced_per_k','board_per_k')])
    print(events)
    save(K/'edges/audit.json',dict(events=events,csv=save(K/'edges/matrix.csv',flat(out)),code=digest(Path(__file__))))
if __name__=='__main__':audit()
