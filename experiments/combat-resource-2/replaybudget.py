
"""Separate native observer, independent payment, price and attribution checks."""
from budgetreader import *
from lockbudget import locked,req,Paired,Connection,closing,api,hp,lanes,base,frames,ticket
import copy
def observe(q,r,env,tape,at):
    return frames(r,env,tape,q,at)if env is not None else q(**req(r),init=True,actions=tape)
def first(log,at):
    return next((x[-1]for x in log if x[0]==at),{})
def omit(x):return {k:v for k,v in x.items()if k!='resource'}
def receipt(seq,tape,at,path):
    state=seq[at]['board']
    t=state['turn'];end=at+len(path);last=seq[end].get('board',{})
    following=[];used=0;turn=[]
    for v,i in zip(seq[end:],tape[end:]):
        if v['board']['turn']!=t:break
        turn.append(caption(v,i))
        x=parse(v,i)
        if x:used+=max(x[0]['cost'],0);following.append(route(v,i))
    return dict(before=state['energy'],energy=last.get('energy')if last.get('turn')==t else None,
        charged=used,prefix=[caption(v,i)for v,i in zip(seq[at:end],path)],next=turn,uses=following,
        turn=t,board=shape(last)if last else None)
def split(g,q,k,label,counters):
    at=g['at'];x=g['head'];n=x.get('resource',{})
    item=get(f"{label}/{g['id']}-{k}.gz")
    r=g['r'];env=ticket(r,k,label+':'+str(at))
    assert item['id']==g['id'] and env==item['ticket']and k==item['col']
    assert item['lock']==digest(OUT/(label+'.gz'))
    idx=set(g['index'].values())
    assert set(item['runs'])==idx|{'A'}
    rows={};seen=None;por=None
    for j,y in item['runs'].items():
        z=y['result'];seq=observe(q,r,env,z['tape'],at)
        assert z['public']==sha(orjson.dumps(seq[0]))and z['last']==sha(orjson.dumps(seq[-1]))
        moves=checkfight(z,seq,0,counters)
        t=first(z['log'],at)
        assert omit(t)==omit(x)
        assert g['tape']==z['tape'][:at]
        if seen is None:seen=seq[at]
        else:assert seen==seq[at]
        if j=='A':
            path=n.get('aa',t.get('path',[]))
            if not path and 'grid'in t:path=t['options'][t['best']][0]
            off=None
        else:
            a=n['pool'][int(j)]
            path=a['path']
            assert t['resource']['bb']==path and t['resource']['aa']==n['aa']
            payments(a,seq[at:at+len(path)+1])
            counters['checkedB']+=1
            left,off=t['resource']['offline']
            if por is None:por=left
            else:assert left==por
            if left is None or off is None:counters['missingPOR']+=1
        assert z['tape'][at:at+len(path)]==path
        rows[j]=dict(h=z['settled'],win=int(z['won']),pot=z['drink'],paid=z['paid'],whole=y['ns'],
            u=utility(z['settled']),moves=moves,por=off,**receipt(seq,z['tape'],at,path))
    rows['A']['por']=por
    if idx and n['source']is not None:
        r0=n['pool'][n['source']]
        refseq=observe(q,r,env,g['tape']+r0['path'],at)
        payments(r0,refseq[at:])
        last=refseq[-1].get('board')
        after=last['energy']if last and last['turn']==refseq[at]['board']['turn']else None
        for j in idx:rows[j]['refenergy']=after
    return rows
def authenticate(g,cfg):
    x=g['head'];s=g['at'];n=x.get('resource',{})
    tree(x,s);bids=n.get('methods',{})
    assert g['index']=={m:str(v['j'])for m,v in bids.items()if m in cfg['styles']}
    assert set(g['ok'])=={m for m in g['index']if bids[m]['quote']['ok']}
def replayroots(q,cfg,ctr):
    f=get('scored.gz');assert f['count']==cfg['columns']
    assert f['freeze']==digest(OUT/'freeze.json')
    assert all(digest(OUT/k)==h for k,h in f['links'].items())
    tickets=[];rows={};domains=set()
    for g in f['cases']:
        authenticate(g,cfg)
        bid(g['head'],ctr)
        for k in range(f['count']):tickets.append(ticket(g['r'],k,'scored:'+str(g['at'])))
        domains.update(keys(g['at']))
        rows[g['id']]=[split(g,q,k,'scored',ctr)for k in range(f['count'])]
        info(g['id'],ctr['fights'])
    assert len(rows)==len(f['cases'])
    assert not set(tickets)&domains and sha(orjson.dumps(tickets))==f['tickets']
    assert len(set(tickets))==len(tickets)
    return rows
def replaynative(h,f,ctr):
    rows={}
    for r in f['native']:
        name=r['id'];root=base(r,h.probe)
        a,b=[get(f'native/full/{p}/{name}.gz')for p in ('main','inverse')]
        assert a['r']==b['r']==r and a['config']==b['config']==f['arms']
        assert set(a['runs'])==set(b['runs'])==set(a['order'])==set(f['arms'])
        assert a['order']==b['order'][::-1]
        data={}
        for m,y in a['runs'].items():
            z=y['result'];back=b['runs'][m]
            assert y['status']=='complete' and y['ns']==z['whole']>0 and back['ns']>0
            assert hp.verify12.cold.physical_replay(h.probe,req(r),z)==root['frame']
            h.independent(root,z);ctr['FULL']+=1
            seq=h.probe(**req(r),init=True,actions=z['tape'])
            assert z['proof']['binding']['status']=='verified'
            moves=checkfight(z,seq,f['arms'][m].get('extra',0),ctr,live=True)
            changes=[];offers=0
            for step,turn,_,_,x in z.get('log',[]):
                n=x.get('resource',{})
                if n.get('methods'):
                    offers+=1
                    if n['aa']!=n['committed']:
                        detail=receipt(seq,z['tape'],step,n['committed'])
                        changes.append(dict(at=step,actual=detail,before=n['aa'],chosen=n['committed']))
            if 'rule'in f['arms'][m]:assert offers<=f['arms'][m]['rule']['limit']
            data[m]=dict(h=z['settled'],win=int(z['won']),pot=z['drink'],paid=z['paid'],u=utility(z['settled']),
                moves=moves,changes=changes,offers=offers,times=[y['ns'],back['ns']],cpu=[z['cpu'],back['cpu']])
        if r in f['rows']:
            z=get('registered/'+name+'.gz')['shadow']['result']
            left=a['runs']['T']['result']
            assert left['tape']==z['tape']and left['settled']==z['settled']
            assert [(x[0],omit(x[-1]))for x in left['log']]==[(x[0],omit(x[-1]))for x in z['log']]
            ctr['shadow']+=1
        rows[name]=data;info(name,ctr['FULL'])
    return rows
def rerun(label,kind):
    f=locked();ctr=Counter()
    if kind=='score':
        with closing(Paired())as obs:rows=replayroots(obs,f,ctr)
    else:
        with closing(api.pv.Verify())as ref:rows=replaynative(ref,f,ctr)
    info(ctr,save(f'read/{label}/{kind}.gz',orjson.dumps(dict(rows=rows,counters=ctr))))
if __name__=='__main__':rerun(*sys.argv[1:])
