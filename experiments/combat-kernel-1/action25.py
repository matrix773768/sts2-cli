from cold25 import *
from metrics25 import table
def review(tag,dest):
    folder=T/tag;chosen=load(folder/'start.json')['indices'];files=load(folder/'complete.json')
    matrices=[];seen=[];size=None
    for i in chosen:
        f=folder/f'{i}.gz'
        assert digest(f)==files[str(i)]
        a=load(f);r=load(T/'pilot.gz')[i];m=r['world_key']
        orig=next(x for x in load(T/'replay/parts'/(m+'.gz'))['rows']if x['i']==i)
        verify(a);eq(a,orig['reference'])
        y=a['world']['search_log'][0]['nplan']['micro'];x=np.array(y['rows'])
        if size is None:size=y['bytes']
        assert y['bytes']==size and y['checks']==orig['stats']['native']
        assert np.all(x[:,:,:,0].sum(axis=(1,2))==y['checks'])
        assert np.all(x[0,:,:,0]==x[1,:,:,0])and np.all(x[0,:,:,0]==x[2,:,:,0])
        matrices.append(x);seen.append(i)
    x=np.sum(matrices,axis=0);labels=['StrikeIronclad','DefendIronclad','Power','unknown_draw_card','known_draw_card','choice','EndTurn','other_attack','other_card','other_action']
    kinds=['continue','reject','C','unknown_draw','rng','terminal']
    out=[]
    def put(label,kind,v):
        t=v.sum(axis=0)
        if t[0]:out.append([label,kind,t[0]//3,*(t[1:8]/t[0]/1000).tolist(),*(t[8:]/t[0]).tolist(),*(v[:,1]/v[:,0]/1e3).tolist()])
    for j,label in enumerate(labels):
        put(label,'all',x[:,j].sum(axis=1))
        for i,kind in enumerate(kinds):put(label,kind,x[:,j,i])
    put('ALL','continue',x[:,:,0].sum(axis=1))
    put('ALL','mixed',x.sum(axis=(1,2)))
    table(dest/'actions.csv',['action','stop','unique_edges','wall_us','take_action_us','apply_us','menu_us','board_us','history_copy_us','frame_us','allocations','bytes_requested','round1_us','round2_us','round3_us'],out)
    facts=dict(roots=chosen,layout=dict(zip(['driver','combat','frame','player','combat_align'],size)),
      total=sum(q[2]for q in out if q[1]=='all'),binary=load(folder/'start.json'),review=digest(folder/'complete.json'))
    (dest/'diagnostic.json').write_bytes(orjson.dumps(facts,option=orjson.OPT_INDENT_2|orjson.OPT_SERIALIZE_NUMPY))
    print(facts['layout'])
    for q in out:
        if q[1]in ('all','mixed','continue') and (q[1]!='continue'or q[0]=='ALL'):print(*q[:3],*[round(float(y),3)for y in q[3:10]])
if __name__=='__main__':review(sys.argv[1],Path(sys.argv[2]))
