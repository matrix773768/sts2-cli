"""Summaries that retain the registered denominator, including equal choices."""
from meterss import *
from effects import price,ledger,menu,u
from collections import defaultdict
from lockss import locked
def supplement():
    # Several inherited studies add their directories to sys.path.
    import runpy
    module=runpy.run_path(str(HOME/'diagnose.py'),run_name='additional_ss')
    return module['supplement']()
def unique(keys):return list(dict.fromkeys(keys))
def output(filename,rows):
    assert rows,filename
    keys=unique(k for x in rows for k in x)
    export(filename+'.csv',[{k:z.get(k)for k in keys}for z in rows])
def avg(x,k):return fmt(mean(y[k]for y in x),6)if x else None
def brief(x,names):return {k:avg(x,k)for k in names.split()}
def groups(rows,keys):
    z=defaultdict(list)
    for r in rows:z[tuple(r[k]for k in keys.split())].append(r)
    return sorted(z.items())
def serial():
    out=[]
    targets={}
    for tag in ['tune1','tune2','held','extra']:
        v=get(f'clock/{tag}.gz');d=v['rows']
        for (m,),xs in groups(d,'variant'):
            v0=np.array([x['ns']for x in xs])/1e6
            v1=np.array([x['wall']for x in xs])/1e6
            a=dict(group=tag,method=m,roots=len({q['key']for q in xs}),donors=len({q['donor']for q in xs}),
              calls=len(xs),avg=fmt(v0.mean()),p95=fmt(tail(v0.tolist())),worst=fmt(v0.max()),
              wall=fmt(v1.mean()),wall95=fmt(tail(v1.tolist())),**brief(xs,'nodes steps net columns'))
            out.append(a)
            if tag in ('held','extra'):
                for e in xs:
                    key=(m,e['key'])
                    assert targets.setdefault(key,(e['pre'],e['post'],e['action']))==targets[key]==(e['pre'],e['post'],e['action'])
    assert all(targets[('fast',k)]==v for (name,k),v in targets.items()if name=='same')
    output('TIMING',out)
    for a in out:
        if a['group']in ('held','extra'):print(a['group'],a['method'],a['avg'],a['wall'],a['p95'])
def simulations():
    p=locked()
    z=native('held')
    assert len(z)==(1+len(p['combat']))*442
    pairs=unique([('same',k)for k in p['combat']if k!='same']+
        [('noforce','same'),('plus','sibling'),('match','expanded'),('rank0','rank1'),('own9','brake'),
         ('cap9','brake'),('P','b7'),('P','sibling'),('P','rank0'),('b7','sibling'),('b7','expanded'),
         ('b7','rank0'),('b7','rank1'),('drawplus','expanded'),('sibling','rank0')])
    a,b,d=combat_tables(z,pairs,['all','H','M','H-Boss','H-short','1Boss','2Boss','Weak','Elite','Normal'])
    output('COMBAT',a)
    output('PAIRS',b)
    output('NATIVE',[dict(id=q['id'],cell=q['cell'],donor=q['donor'],code=q['code'],enc=q['enc'],
        method=q['method'],status=q['status'],win=q['win'],hp=q['hp'],paid=q['paid'],pots=q['pots'],
        ms=fmt(q['ms']),vsP=fmt(q['rel']),tape=q['tape'][:16]if q['tape']else'')for q in z])
    ex=[v for v in d if v['old']=='same'and v['new']=='sibling'and v['tape']]
    output('OUTCOMES',ex)
    extra=supplement()
    output('SUPPLEMENT',extra[1])
    tmp=[]
    for f in sorted((OUT/'tails').glob('*.gz')):
        x=read(f)
        for n,q in x['runs'].items():
            prior=next(v for v in z if v['id']==f.stem and v['method']==n)
            u=q['result'];ms=q['ns']/1e6
            tmp.append(dict(id=f.stem,code=prior['code'],name=n,enc=x['enc'],initial=fmt(prior['ms']),
                serial=fmt(ms),priorP=fmt(prior['rel']),serialP=fmt(q['ns']/x['runs']['P']['ns']),
                nodes=sum(v['nodes']for v in u.get('math',{}).get('quotes',[])) if u['arm']=='M'
                 else sum(v['s']['nodes']for v in u.get('rows',[])if v['s']),tape=prior['tape'][:16]))
    output('TAILS',tmp)
    for r in b+extra[1]:
        if r['group']=='H'and r['old']in ('plus','same','match','rank0','solo'):
            print(*[r[k]for k in ('old','new','rescue','lost','hp','hp_lo','hp_hi','paid','cost')])
def onroots():
    from contest import first,gate
    from matrixss import confirm
    specs=locked()['layouts']
    allstats=[];rank=[];contrast=[];detail=[];known=set()
    for filename in sorted((OUT/'fixed/hf').glob('*.gz')):
        x=read(filename);r=x['r'];v=ledger(x)
        k=filename.stem
        info0=dict(key=k,cell=r['cell'],idx=r['idx'],donor=r['donor'])
        table=get('matrix/hm/'+filename.name)['table']
        ref=get('price/hp/'+filename.name)
        assert ref['domain']==2 and ref['count']==768 and menu(ref)==menu(x)
        q=price(ref)
        assert q is not None
        risk=confirm(table,x)
        before,after,tix=risk[2]
        for label,m in [('rank0',2),('rank1',12)]:
            other=after
            if tix:other=first(table['stages'],after,v[2][3],v[m][3],4,.15)[0]
            idx,c=gate(table['stages'],after,other,48)
            rank.append(dict(**info0,method=label,anchor=after,other=other,prop=int(other!=after),pick=idx,
                      hits=int(idx!=after),cost=len(tix|c),change=q[idx]-q[after],potential=max(q[other]-q[after],0.)))
        a,b=v[2][1:3];c,d=v[12][1:3]
        detail.append(dict(**info0,old=a,new=c,old12=b,new12=d,old_move=' '.join(map(str,menu(x)[b])),
            new_move=' '.join(map(str,menu(x)[d])),preDU=fmt(q[c]-q[a]),postDU=fmt(q[d]-q[b]),
            base_delta=fmt(v[2][3][d]-v[2][3][b]),adj_delta=fmt(v[12][3][d]-v[12][3][b]),
            n=len(q),probed=v[12][4][2],applied=v[12][4][6],targets=v[12][4][5],unresolved=fmt(v[12][6][2],8)))
        for label,fuel,layout in specs:
            item=x if label=='hf'else get('fixed/'+label+'/'+filename.name)
            assert menu(item)==menu(x)and item['fuel']==fuel and item['r']==r
            active=ledger(item);assert len(active)==18
            if label!='hf':confirm(table,item)
            ss=item['s']
            for m,rec in active.items():
                if label!='hf'and m not in (2,3,12,13,17):continue
                for base,view in [('internal',active[2]),('hf2',v[2])]:
                    if label=='hf'and base=='hf2':continue
                    left,right=view[1:3];pre,post=rec[1:3];z=rec[6]
                    assert abs(sum(z[:3])-1.)<1e-7
                    df=[t-w for t,w in zip(rec[3],view[3],strict=True)]
                    pair=sum(abs(kk-j)for i,j in enumerate(df)for kk in df[:i])/max(1,len(df)*(len(df)-1)//2)
                    allstats.append(dict(**info0,layout=label,compare=base,mode=m,pre=int(pre!=left),post=int(post!=right),
                       anew=int(pre==left and post!=right),removed=int(pre!=left and post==right),
                       sameFirst=int(post!=right and menu(x)[post][0]==menu(x)[right][0]),
                       preDU=q[pre]-q[left],postDU=q[post]-q[right],override=q[post]-q[pre],miss=max(q)-q[post],
                       rankdiff=pair,ns=rec[7],nodes=ss['nodes'],fuel=ss['fuel'],steps=ss['steps'],depth=ss['depth'],
                       laws=rec[4][1],paid=rec[4][3],targets=rec[4][5],affected=rec[4][6],
                       physicalSum=rec[5][0],proxySum=rec[5][1],**{'m'+str(j):t for j,t in enumerate(z)}))
        known.add(k)
    assert len(known)==519
    for (lab,base,mode),q in groups(allstats,'layout compare mode'):
        keys='pre post anew removed sameFirst'
        counts={k:sum(x[k]for x in q)for k in keys.split()}
        row=dict(layout=lab,against=base,mode=mode,n=len(q),**counts,**interval(q,'preDU'),**interval(q,'postDU'),
           plus=sum(x['postDU']>1e-9 for x in q),minus=sum(x['postDU']< -1e-9 for x in q),
           **brief(q,'override miss rankdiff ns nodes fuel steps depth laws paid targets affected physicalSum proxySum '+
               ' '.join('m'+str(i)for i in range(13))))
        contrast.append(row)
    output('FIXED',contrast)
    output('DECISIONS',detail)
    stats=[]
    for (name,),q in groups(rank,'method'):
        stats.append(dict(arm=name,n=len(q),proposed=sum(t['prop']for t in q),changed=sum(t['hits']for t in q),
           **interval(q,'change'),**brief(q,'potential cost')))
    aa=[v for v in rank if v['method']=='rank0'];bb=[v for v in rank if v['method']=='rank1']
    v=[dict(donor=a['donor'],change=b['change']-a['change'],prop=a['other']!=b['other'],hits=a['pick']!=b['pick'])
       for a,b in zip(aa,bb,strict=True)]
    stats.append(dict(arm='rank1 minus rank0',n=len(v),proposed=sum(x['prop']for x in v),changed=sum(x['hits']for x in v),**interval(v,'change')))
    output('GATE',stats)
    print(stats)
    print('fixed',next(q for q in contrast if q['layout']=='hf'and q['mode']==12))
if __name__=='__main__':
    for cmd in sys.argv[1:]:dict(native=simulations,fixed=onroots,clock=serial)[cmd]()
