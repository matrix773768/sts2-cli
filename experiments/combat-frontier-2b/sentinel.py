"""Physical support audit. Read each receipt with a different native replay process.
No policy sees these conditional trajectories. Flag possible invalid pin assumptions.
"""
from boundary import *
def has_pin(b):
    return len(b.get('top',()))+len(b.get('bottom',()))
def audit(seq,y):
    assert len(seq)==len(y['tape'])+1
    u=port.evidence(seq,y['tape'])
    assert all(u[k]==y[k]for k in u)
    assert seq[-1]['settled']==y['settled']
    roots=[v[0]for v in y['log']]
    suspect=[];live=None
    for i,(v,t)in enumerate(zip(seq,seq[1:])):
        b=v.get('board');a=t.get('board')
        if not b or not a or a.get('terminal'):continue
        if not has_pin(b):
            live=None
            continue
        if live is not None and has_pin(a)<has_pin(b):
            x=suspect[live];x['reveal']=i;x['rebind']=int(i+1 in roots)
            x['cross']=int(any(p>i for p in roots)and not x['rebind'])
            x['order']=[c['kind']for c in a['hand']]
            live=None
        if a['top']==b['top']and a['bottom']==b['bottom']and len(a['bag'])>len(b['bag']):
            act=y['moves'][i]
            tag=act
            if 'PlayCard'in act:
                import re
                j=int(re.search(r'hand_idx: (\d+)',act).group(1))
                tag=b['hand'][j]['kind']
            live=len(suspect)
            suspect.append(dict(at=i,turn=b['turn'],action=tag,top=[c['kind']for c in b['top']],
                bottom=[c['kind']for c in b['bottom']],bag0=len(b['bag']),bag1=len(a['bag']),
                reveal=-1,rebind=0,cross=0,order=[]))
    return suspect
def read_receipt(label,name,k):
    sub=f'{label}/{name}-{k}.gz'
    if (OUT/('recheck/'+sub)).exists():return 'frozen',data('recheck/'+sub)
    if (OUT/('fail/'+sub)).exists()and (OUT/('diagnostic/'+sub)).exists():return 'diagnostic',data('diagnostic/'+sub)
    return None,None
def run_audit(label,lane,total,limit=0):
    check()
    pre=data(f'recheck/{label}.gz')
    n=pre['n'];counter=0;t=time.time();flagged=0
    with closing(port.Paired())as probe:
        for k in range(n):
            for j,g in enumerate(pre['cases']):
                if (k*len(pre['cases'])+j)%total!=lane:continue
                target=f"verified/{label}/{g['name']}-{k}.gz"
                if (OUT/target).exists():continue
                if now()>=HAND:return
                guard()
                where,rec=read_receipt(label,g['name'],k)
                if not rec:continue
                assert rec['ticket']==ticket(label,g,k)and rec['j']==j and rec['col']==k
                assert len(rec['runs'])==len(g['paths'])
                hits=[];items=[];work=0
                for i,(y,path)in enumerate(zip(rec['runs'],g['paths'],strict=True)):
                    assert y['tape'][:g['at']+len(path)]==g['prefix']+path
                    assert strip(point(y,g['at']))==g['prior']
                    seq=port.frames(g['r'],rec['ticket'],y['tape'],probe,g['at'])
                    issues=audit(seq,y)
                    work+=len(y['tape'])
                    if issues:hits.append(dict(position=i,items=issues))
                    items.append(y['settled'])
                flagged+=len(hits)
                put(target,dict(k=k,j=j,tag=g['j'],source=where,settled=items,work=work,hits=hits,
                    ticket=rec['ticket'],sha=digest(OUT/('recheck'if where=='frozen'else 'diagnostic')/label/f"{g['name']}-{k}.gz")))
                counter+=1
                if counter%100==1:print(label,lane,k,j,counter,round(time.time()-t,1),flagged,flush=True)
                if limit and counter>=limit:return
    print('complete',label,lane,counter,round(time.time()-t,1),flagged,flush=True)
def total(label):
    u=[];v=[];pre=data('recheck/'+label+'.gz')
    for k in range(pre['n']):
        for j,g in enumerate(pre['cases']):
            fname=f"{g['name']}-{k}.gz"
            item=data(f'verified/{label}/'+fname)
            assert item['ticket']==ticket(label,g,k)
            q=OUT/('recheck'if item['source']=='frozen'else 'diagnostic')/label/fname
            assert digest(q)==item['sha']
            u.append(dict(source=item['source'],n=len(item['settled']),steps=item['work'],flag=len(item['hits'])))
            for h in item['hits']:
                for y in h['items']:v.append(dict(column=k,case=g['j'],position=h['position'],source=item['source'],**y))
    acc=[]
    for s in dict.fromkeys(x['source']for x in u):
        group=[x for x in u if x['source']==s]
        acc.append(dict(label=label,source=s,blocks=len(group),**{x:sum(q[x] for q in group)for x in ('n','steps','flag')},
            risk=sum(x['source']==s for x in v),cross=sum(x['cross']for x in v if x['source']==s)))
    if v:save(DOC/f'ALERT-{label.upper()}.csv',v)
    save(DOC/f'VERIFIED-{label.upper()}.csv',acc)
    print(acc)
if __name__=='__main__':
    if len(sys.argv)==2:total(sys.argv[1])
    else:run_audit(sys.argv[1],*map(int,sys.argv[2:]))
