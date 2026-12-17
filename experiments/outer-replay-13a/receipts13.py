"""Decode existing FULL records. No collector, backend process, simulation or model calls."""
from base13 import *
sys.path.insert(0,str(E12))
import check12 as raw
import gc
def iter12(g):
    z=raw.load('batches/'+g+'.json.gz')
    second=raw.load('second/'+g+'.json.gz')
    assert second['source']['sha256']==sha(job(12)/'batches'/f'{g}.json.gz')
    q=raw.load(z['lock'])
    assert z['complete'] and q['policy']==POL and q['phase']==g
    assert q['info']['predictions']['sha256']==sha(job(12)/'model/predictions.json.gz')
    for f,t,v,a in zip(z['refs'],q['tasks'],z['audit'],second['results'],strict=True):
        yield f,t,v,a
def older(n,g,z):
    db=z['roots']['db']
    raw.root=lambda k:db[k]
    obs=read(verified(n,f'observations-{g}.json.gz'))
    assert obs['g']==g
    for block in obs['blocks']:
        if block['key'][-1]!=3:continue
        a=block['audit']
        assert a['lock']==z['decision'] and a['ok']
        for r,v,h in zip(a['refs'],a['rows'],block['shards'],strict=True):
            t=h['task']
            if t['depth']!=3:continue
            assert t['g']==g and t['id']==t['root']==block['key'][0]
            assert r==h['receipt'] and raw.load(r)['rows']==h['rows']
            yield r,t,v,[[[x['net'],1-int(x['won'])] for x in h['rows']],v['counts']['B'],v['counts']['C']]
def recover(n,short=False):
    manifest(n)
    assert raw.ROOT==job(12)
    gc.disable()
    if n==12:
        z=None
        assert raw.registered(['PN','PO','K1','K3','dev','A','B','TA','TB'])==38936
    else:
        z=read(verified(n,'held.json.gz'))
        assert raw.load(z['decision'])==z['lock']
    groups=['A','B','TA','TB'] if n==12 else ['A','B']
    meta=[]; allkeys={}; actors={}; engines={}
    for g in groups:
        clock=time.time();data={};missing=[]
        count=Counter();hashes=[]
        d=1 if n==12 and len(g)==1 else 3
        for i,(f,t,v,a) in enumerate(iter12(g) if n==12 else older(n,g,z)):
            if i%150==0:
                print('read',n,g,i,round(time.time()-clock),flush=True)
                gc.collect()
            assert t['n']==8 and len(t['moves'])==4 and len(t['moves'][0])==d
            side=raw.read_one((f,t,v))
            assert side==a
            if short:
                print('pilot',n,g,t['id'],len(side[0]))
                break
            key=(t['id'],t['enemy'])
            y=data.setdefault(key,np.full((4**d,8,2),np.nan))
            hashes.append(f['sha256'])
            if a[0] is None:
                assert n==12 and g=='A' and t['seed']==1841300213
                missing.append(key)
                continue
            count.update(B=a[1],C=a[2],games=len(a[0]))
            for k in range(8):
                engine,actor=raw.keys(t,k)
                origin=(g,*key,k)
                assert allkeys.setdefault(origin,(engine,actor))==(engine,actor)
                assert actors.setdefault(actor,origin)==engines.setdefault(engine,origin)==origin
            for j,o in enumerate(t['moves']):
                assert np.isnan(y[index(o)]).all()
                y[index(o)]=a[0][j*8:j*8+8]
        if short:continue
        order=sorted(data)
        x=np.stack([data[k] for k in order])
        assert len(order)=={10:48,11:72,12:580 if d==1 else 32}[n]
        assert np.isfinite(x).sum()==count['games']*2==x.size-64*len(missing)
        dst=f'raw{n}{g}.npz'
        array(dst,WORK,key=np.array(order),y=x,conditions=np.array([[list(map(str,allkeys.get((g,*r,k),('','')))) for k in range(8)] for r in order]))
        meta.append(dict(panel=n,phase=g,groups=len(order),batches=len(hashes),hash=sig(hashes),missing=missing,
                         result=sha(WORK/dst),**count))
        print('done',n,g,count,flush=True)
    if not short:emit('receipts'+str(n)+'.json',dict(rows=meta,keys=len(actors),closed=OLD[n]))
if __name__=='__main__':recover(int(sys.argv[1]),'--sample' in sys.argv)
