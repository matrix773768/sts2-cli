"""Mirrored native whole-fight runs, plus independent cold readers."""
from panelres import *
from statistics import mean
def rulepick(name,mode):
    s=dict(REVISED[name],mode=mode,detail=False,limit=2,end=28)
    return s
def first16():
    z=regrows();return z[:10]+z[10::4][:6]
def settings(label):
    if label=='pace':
        return first16(),dict(T={},x8=dict(extra=8),x24=dict(extra=24),x48=dict(extra=48),
           broad=dict(rule=rulepick('broad','whole')),early=dict(rule=rulepick('broad','one')),
           one=dict(rule=rulepick('cost','one')),whole=dict(rule=rulepick('cost','whole')),
           accurate=dict(rule=rulepick('reprice','whole')),all=dict(rule=rulepick('all','one')))
    from regresource import locked
    cfg=locked()
    return cfg['native'],cfg['arms']
def runpath(label,i,rev=False):
    return f"native/{label}/{'inverse'if rev else'main'}/{i}.gz"
def order(i,methods):
    names=list(methods)
    random.Random(708915+i).shuffle(names)
    return names
def competition(label,lane,total):
    rows,cfg=settings(label)
    with ExitStack()as stack:
        fork=stack.enter_context(closing(Connection('r3')))
        if 'P'in cfg:ref=stack.enter_context(closing(api.pv.Verify()))
        original=stack.enter_context(closing(Connection('confirm1')))if label!='pace'else fork
        for rev in [False,True]:
            for i,r in enumerate(rows):
                if i%int(total)!=int(lane):continue
                key=runpath(label,r['id'],rev)
                if (OUT/key).exists():continue
                guard()
                first=get(runpath(label,r['id']))if rev else None
                if 'P'in cfg:root=base(r,ref.probe)
                names=order(i,cfg)
                if rev:names.reverse()
                out={}
                for m in names:
                    if m=='P':
                        z=ref.original(root)
                        x=dict(status='complete',result=z,ns=z['whole'])
                    else:x=(original if m=='T'else fork).run(r,cfg[m])
                    if first:
                        y=first['runs'][m]
                        for k in ('won','settled','tape','drink','fees','paid','log','backend','projection'):
                            assert x['result'].get(k)==y['result'].get(k),(r['id'],m,k)
                        out[m]=x['ns']
                    else:out[m]=x
                save(key,orjson.dumps(dict(r=r,runs=out,order=names,config=cfg)))
                info(label,int(rev),r['id'],[round((x if rev else x['ns'])/1e6)for x in out.values()])
def table(label='pace',partial=False):
    rows,cfg=settings(label)
    for m in cfg:
        pairs=[];diff=[];admitted=0
        for i,r in enumerate(rows):
            b=runpath(label,r['id'],True)
            if partial and not (OUT/b).exists():continue
            a=get(runpath(label,r['id']))['runs'];c=get(b)['runs']
            x=a[m]['result'];y=a['T']['result']
            pairs.append([a[m]['ns']/1e6,c[m]/1e6])
            diff.append((x['won']-y['won'])*46+x['settled']-y['settled'])
            admitted+=sum(d.get('resource',{}).get('state')=='buy'for *_,d in x.get('log',[]))
        if pairs:
            print(m,len(pairs),[round(mean(v))for v in zip(*pairs)],round(mean(map(mean,pairs))),round(mean(diff),2),admitted)
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='race':competition(*args)
    elif op=='table':table(*args)
    else:lanes(int(args.pop()),'race',op)
