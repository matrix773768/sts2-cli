"""Mechanism check only on tuning donors. No b7 outcomes in sampling or nomination."""
from hostactive import *
from nativego import lineup
def register():
    rows=[];skips=[]
    for i,r in enumerate(lineup()):
        name=f"entrance/dev/main/{r['id']}.gz"
        a=get(name)['runs']['pair']['result']
        offers=[]
        for ix,(step,turn,_,_,q)in enumerate(a.get('log',[])):
            if 'grid'not in q or q['n']!=10 or not q['challenger']:continue
            j=q['challenger'];kx=q['cx']['rule']
            offers.append(dict(r=r,index=ix,step=step,turn=turn,seq=i,bound=digest(OUT/name),
                prefix=a['tape'][:step],challenger=j,plans=[q['options'][z][0]for z in (0,j)],
                native_kind=kx,native_grid=q['cx']['pilot'],native_trials=q['n']))
        if not offers:
            skips.append([r['id'],a['backend'],'no contest']);continue
        rows.append(next((x for x in offers if x['native_kind']),offers[0]))
    cfg=dict(at=now(),items=rows,unused=skips,criterion='first nominated challenger, else first challenger per tuning fight; no score filter',
        keys=[0xc9d1000000000000,0xc9d2000000000000,0xc9d3000000000000],n=[10,34,16])
    info('pairs',len(rows),skips,save('pairs.json',cfg))
def lane(op,lane,total):
    reg=get('pairs.json')
    pn.old.time=pn.Stems()
    with conf(),closing(Wide('j2'))as client:
        for j,t in enumerate(reg['items']):
            if j%int(total)!=int(lane):continue
            guard()
            ident=t['r']['id']
            dest=f'junction/{op}/{ident}.gz'
            if (OUT/dest).exists():continue
            assert digest(OUT/f'entrance/dev/main/{ident}.gz')==t['bound']
            req0=req(t['r']);req0['prefix']+=t['prefix']
            def run(b,kind,offset=0,num=None):
                st=time.perf_counter_ns()
                z=client.wide(req0,step_d=t['index'],cont_ss=[0,1],pairs=t['plans'],
                  serial_ss=reg['keys'][b]+(t['seq']<<24)+(offset<<12),n_ss=num or reg['n'][b],
                  roll_ss=b<2,intervene=kind,diff_ss=b<2)
                return dict(data=z,wall=time.perf_counter_ns()-st)
            if op=='pilot':
                result=run(0,4)
                z=result['data']
                if 'runs' in z:
                    assert len(z['observations'])==20
                    count=[[sum(int(pair[0][k])for pair in z['observations'][i::2])for k in range(3)]for i in (0,1)]
                    gap=[abs(a-b)for a,b in zip(*count)]
                    result.update(hits=count,chosen=gap.index(max(gap))+1 if max(gap)>1 else 0)
                else:info('unmatched',ident,str(z)[:200])
            else:
                assert digest(OUT/f'junction/pilot/{ident}.gz')==get('nominations.json')['files'][ident]
                old=get(f'junction/pilot/{ident}.gz')
                if 'chosen'not in old:continue
                if op=='mu':
                    result={str(k):run(1,k)for k in sorted({0,2,old['chosen'],t['native_kind']})}
                elif op=='judge':
                    result=run(2,0)
                    if 'runs'not in result['data']:info('unresolved',ident,str(result['data'])[:200])
            save(dest,orjson.dumps(result))
            info(op,ident,result.get('chosen'))
def nominations():
    items=get('pairs.json')['items']
    f={t['r']['id']:digest(OUT/('junction/pilot/'+t['r']['id']+'.gz'))for t in items}
    info('locked',save('nominations.json',dict(at=now(),plan=digest(OUT/'pairs.json'),files=f)))
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='register':register()
    elif op=='lane':lane(*args)
    elif op=='nominate':nominations()
    else:lanes(3,'lane',op)
