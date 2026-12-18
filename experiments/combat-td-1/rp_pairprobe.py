from paired import *
def pilot(s,tag):
    gate(1500000000)
    setup()
    source=pin(X/'engineering'/f'{s}.json.gz')
    q=obj(open_pin(source))
    counts=Counter();rows=[]
    for room in TIERS:
        r=next(x for x in q['entries'] if x['room']==room)
        acts=[];traces=[]
        for name in (*ARMS,'P0'):
            ans,f=isolated(r,name);acts.append(ans);traces.append(f)
            counts.update(ans['lanes'])
        assert all(v['world']['audit_root_public']==acts[0]['world']['audit_root_public'] for v in acts)
        assert traces[0]==traces[-1]
        assert nv.without_times(acts[0]['world']['search_log'])==nv.without_times(acts[-1]['world']['search_log'])
        assert nv.without_times(acts[0]['info']['b_receipts'])==nv.without_times(acts[-1]['info']['b_receipts'])
        root=slate(next(x for x in q['roots'] if x['room']==room))
        physical(root,q['data']['world'])
        keys=sample_keys('pilot',root,1)
        c=common(root,keys);dup=common(root,keys)
        for x,y in zip(c['observations'][0]['results'],dup['observations'][0]['results'],strict=True):
            assert x['tape']==y['tape'] and x['settlement']==y['settlement'] and x['proof']==y['proof']
            counts.update(x['lanes'])
        print(room,counts,flush=True)
        rows.append(dict(root=root,entry=r,arms=acts,common=c,repeat=dup))
    return put(HOME/f'pilot-{tag}.json.gz',dict(source=source,rows=rows,coverage=counts,cold=pin(COLD)))
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(1) as pool:print(pool.submit(pilot,int(sys.argv[1]),sys.argv[2]).result())
