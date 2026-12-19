"""Index SI1 natural W tapes and reproduce candidate evidence on the frozen native engine."""
from live_co import *
import itertools
from functools import lru_cache
@lru_cache(None)
def origin(g):
    p=SI/'main'/f'g{g:02d}'
    roots=load(read(p/'roots.json')['raw'])
    return {t['entry']:(t,z) for t,z in zip(roots,load(read(p/'certified.json')['proof'][W]),strict=True)}
def base(t):
    g,i,env,seed=t;r,s=origin(g)[i]
    assert r['env']==env and r['seed']==seed and r['source']=='natural' and s['root']==r['root']
    assert s['hash']==WEIGHT['hash'] and s['producer']==W
    return r,s
def native_check(v,base,actor=None):
    ids=v['ids'];m=np.array(base,dtype='f4')
    assert len(ids)==len(set(ids))==len(v['u'])==len(v['hidden'])
    assert all(j!=v['mask'] and 0<=j<v['size'] for j in ids)
    x=np.array([z[0] for z in v['hidden']],dtype='f4')
    def predict(w):
        logits=np.full(len(ids),w[0],dtype='f4')
        for col,a in zip(x.T,w[1:],strict=True):logits+=col*a
        for k in [1,2]:logits+=np.array([z[k] for z in v['hidden']],dtype='f4')
        return logits
    original=predict(m)
    assert np.allclose(original,v['u'],rtol=0,atol=4e-5)
    scores=v['u']
    if actor is not None:
        assert np.allclose(predict(np.array(actor,dtype='f4')),v['a'],rtol=0,atol=4e-5)
        scores=v['a']
    ranked=sorted(ids,key=lambda k:-scores[ids.index(k)])
    if v['ref']:
        best=ids[int(np.argmax(v['u']))];ranked.remove(best);ranked.insert(0,best)
    assert ranked==v['order']
    return x
def encode(l,edges,features):
    cfg=l['co'];w=cfg['weights'];me={};record=[]
    for v in cfg['menus']:
        k=tuple(v['path'])
        if k in me:assert me[k][1]==v;continue
        me[k]=(len(record),v)
        x=native_check(v,w)
        record.append([v['ids'],x.tolist(),v['u'],v['bind'],v['mask'],v['size'],list(k)])
    routes={};missing=[];valid,h=features
    for j in sorted({v for e in edges for v in e[:2]}):
        path=l['options'][j]['actions'];ix=[]
        for step,u in enumerate(path):
            pos,v=me[tuple(path[:step])]
            if u not in v['ids']:break
            ix.append([pos,v['ids'].index(u)])
        if len(ix)==len(path):routes[str(j)]=ix
        else:missing.append(j)
    xs={str(j):h[valid.index(j)].tolist() for j in sorted({v for e in edges for v in e[:2]})}
    return dict(step=l['step'],edges=edges,paths=routes,menus=record,x=xs,missing=missing,
                base=w,co=sig(cfg['menus']),options=sig(l['options']))
def transform(t,s):
    a=load(s['packet'])['a'];w=a['world']
    assert a['certified'] and a['tensor']==WEIGHT['hash'] and a['version']==W
    logs=w['search_log'];capture={};stats=[];selected={}
    for l in logs:
        v,edges=census(l)
        stats.append([l['step'],l['turn'],v])
        if edges:
            selected[l['step']]=edges
            capture[str(l['step'])]=[l['options'][j]['actions'] for j in sorted({u for e in edges for u in e[:2]})]
    b=replay(t,capture);same_w(a,b)
    it=iter(nv.LAB.features);rows=[]
    for l in b['world']['search_log']:
        if 'scores' not in l:continue
        data=next(it)
        if l['step'] in selected:
            rows.append(encode(l,selected[l['step']],data))
    assert next(it,None)==None and len(rows)==len(selected)
    return dict(rows=rows,stats=stats,digest=sig(w['tape']),parent=s['packet'],entry=t['entry'],
       room=t['room'],enc=t['enc'],source=t['source'],hp=t['hp'],max=t['max'],C=s['C'],Y=s['Y'],
       offers=s['offered'],played=s['played'],post=s['post'],inner=b['conditional']['submitted'])
def extract(args):
    role,item,cold=args;t,s=base(item)
    dest=Z/role/'inputs'/f"{t['entry']}.gz"
    if s['status']!='FULL':return dict(status=s['status'],raw=s['packet'],entry=t['entry'])
    if not cold and dest.exists():
        assert obj(dest)['parent']==s['packet'];return pin(dest)
    v=transform(t,s)
    if cold:
        orig=obj(dest)
        assert packed(v)==packed(orig)
        return [pin(dest),len(v['rows']),sum(len(r['edges']) for r in v['rows'])]
    return put(dest,v)
def main(role,cold=False):
    safe();q=Z/role;roster=obj(Z/'slate.json.gz')[role]
    if role=='train':roster=roster[:plan()['n']]
    if role=='dev':roster=roster[:plan()['dev']]
    stable(q/'order.json.gz',roster)
    out,t=runpool([(role,r,cold) for r in roster],extract,historical,(),workers=8,batch=64)
    if cold:print(put(q/'admitted.json.gz',dict(rows=out,n=len(out),source=pin(q/'index.json.gz'),**t)))
    else:print(put(q/'index.json.gz',dict(rows=out,n=len(out),size=sum(r.get('bytes',0) for r in out),**t)))
if __name__=='__main__':main(sys.argv[1],len(sys.argv)>2)
