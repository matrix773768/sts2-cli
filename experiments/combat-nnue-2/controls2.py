"""Non-selection diagnostics. Do not replace or rescore the main populations."""
from stats2 import *

def extra():
    guard()
    import model1 as m
    m.torch.set_num_threads(2)
    d=get('real/source.gz')['rows']
    cases=get('verified-menus.gz')
    lookup={(i,p):k for i,p,k,n,w,c in cases}
    keys={lookup[i,p] for i,p,k,n,w,c in cases if d[i]['split']!=2 and c}
    def compact(r):return sha(raw([r['code'],r['state']]))
    training={compact(r) for r in d if r['split']!=2}
    seen={r['public'] for r in d if r['split']!=2}
    series=[]
    for tag,src in [('simple','real'),('enhancedNet','enhanced'),('small','quarter')]:
        ds=m.Samples(OUT/src)
        o=np.load(OUT/src/'sim.npz')['origin']
        mo=m.restore(OUT/tag/'C.pt')
        ix=ds.subset(2)
        pred=m.predict(mo,ds,2)[:,0]
        selected=[];groups=[];cursor=0
        for (start,n),(s,_) in zip(ds.groups[2],ds.view(2),strict=True):
            i,p=o[start,:2]
            if d[i]['public'] in seen or compact(d[i]) in training or lookup[i,p] in keys:continue
            selected.extend(range(s,s+n))
            groups.append((cursor,n))
            cursor+=n
        stats=m.evaluate(groups,pred[selected],ds.y[ix[selected]],ds.fee[ix[selected]])[0]
        series.append(dict(arm=tag,menus=len(groups),count=int(cursor),**stats))
        del ds,mo
    extra={}
    for room in ('Normal','Weak'):
        counts=Counter()
        for r,a in load_runs('noise'):
            if r['room']!=room:continue
            b=get(f"M/{r['rank']}.gz")['rolls']
            for small,large in zip(b,a,strict=True):
                x,y=small['T'],large['Th']
                assert x['salt']==y['salt']
                counts['rolls']+=1
                counts['different_bill']+=int(x['paid']!=y['paid'])
                counts['different_path']+=int([v[3:5] for v in x['steps']]!=[v[3:5] for v in y['steps']])
            counts['roots']+=1
            counts['new_top']+=int(b[0]['T']['steps'][0][3:5]!=a[0]['Th']['steps'][0][3:5])
        extra[room]=counts
    native=set(get('plan.json')['screen']['ranks'])
    for room in ('Normal','Weak'):
        z=[a for r,a in load_runs('L') if r['room']==room and r['rank'] in native]
        extra['same_'+room]=interval([mean(y['mu']['paid']-y['G']['paid'] for y in w) for w in z])
    print(series,extra)
    save(DOC/'CONTROLS.json',dict(unseen=series,noise=extra))
if __name__=='__main__':extra()
