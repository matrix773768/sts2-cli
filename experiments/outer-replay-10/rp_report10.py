"""Each discovery file binds one evidence fold. A separate reader performs the cross-test."""
from rp_pack10 import *
from diagnostics10 import *
from rp_tests10 import independent
from shape10 import shape_tables

def rounds(g):
    cfg=frozen('config.json')['rules']
    return [n for n in cfg['discovery'] if n<=cfg['phases'][g]]
def decided(g):return frozen('choose-'+g+'.json.gz')
def select_one(g):
    assert g in PHASES['held']
    z=observe(g)
    put('choose-'+g+'.json.gz',dict(fold=g,evidence=sha(R/('observations-'+g+'.json.gz')),
                                  picks=discovery(z,rounds(g))))
def details(data,a,b):
    left=table(a);right=table(b)
    pred=data['lock']['prediction']
    rows=[]
    for t in pred['allocation']:
        q=(*question(t),3)
        core=[v for v in pred['trees'][t['id']] if len(v['path'])==3]
        assert len(core)==64
        u=data['roots']['db'][t['id']]
        facts={p:0 for p in ('state','deck','N')}
        for p in facts:facts[p]=len({z[p] for z in core})
        rows.append(dict(**t,history=terms(u),n=64,**facts,in_A=int(q in left),in_B=int(q in right),
            A_dead=int(all(v[1] for k in LEAVES for v in left[q][k])) if q in left else None,
            B_dead=int(all(v[1] for k in LEAVES for v in right[q][k])) if q in right else None,
            A_win=int(all(not v[1] for k in LEAVES for v in left[q][k])) if q in left else None,
            B_win=int(all(not v[1] for k in LEAVES for v in right[q][k])) if q in right else None))
    return rows
def phase_tables(unit):
    names=['A','B'] if unit=='N' else ['HA','HB']
    data=setup('held');a,b=map(observe,names)
    ctx=list(context(data,a,b))
    assert ctx
    ds=rounds(names[0]);directions=[]
    for doc in (a,b):
        g=doc['g']
        x=decided(g)
        assert x['fold']==g and x['evidence']==sha(R/('observations-'+g+'.json.gz'))
        assert x['picks']==discovery(doc,ds)
        directions.extend(x['picks'])
    d=measured_tables(ctx,directions,names,ds)
    d.update(diag_tables(ctx,names,directions,max(ds),unit))
    d.update(shape_tables(ctx))
    if unit=='N':
        d.update(noise_tables(ctx,data,frozen('scales.json'),frozen('config.json')['rules']['noise_seed']))
        d['questions']=details(data,a,b)
        d.update(extended(data,a,b,4))
        checks=independent(ctx,d['comparisons'])
        assert checks==len(ctx)*9
        print('N independent reference',checks,flush=True)
    else:
        d={'high_'+k:v for k,v in d.items()}
    return d

def comparable_rows():
    # Identical frozen model sequences on N and H, without mixing their scores.
    data=setup('held')
    pairs={unit:list(context(data,*map(observe,names))) for unit,names in
            [('N',['A','B']),('H',['HA','HB'])]}
    normal={question(meta):(a,b) for meta,_,_,a,b in pairs['N']}
    for meta,_,models,c,d in pairs['H']:
        if question(meta) not in normal:continue
        a,b=normal[question(meta)]
        for m in models:
            p,q=(tuple(m['picks']['3'][k]['path']) for k in ['D1','D3'])
            def gain(v):
                y=values(v)
                return y[p]-y[q]
            n,h=(gain(a)+gain(b))/2,(gain(c)+gain(d))/2
            yield dict(**meta,arm=m['arm'],run=m['run'],D1=list(p),D3=list(q),
                N=n,H=h,changed=int(p!=q),opposite=int(n*h<0),all_dead=int(all(z[1] for x in (a,b) for j in LEAVES for z in x[j])))

def access(data,meta,a,b,m):
    db=data['roots']['db'];u=db[meta['id']]
    scores,methods=registered(m)
    rows=[]
    for name,x in methods.items():
        p=tuple(x['path'])
        def report(f):
            return dict(net=[l for l,d in f[p]],death=sum(d for l,d in f[p]),hp=fmean(l for l,d in f[p]))
        rows.append(dict(method=name,path=list(p),picked=[q['offers'][i] if i!=3 else None for q,i in zip(u['menus'],p)],
            prefixes=[scores[p[:j]] for j in (1,2,3)],trace=x['trace'],A=report(a),B=report(b)))
    return rows
def cases():
    data=setup('held')
    ctx=list(context(data,observe('A'),observe('B')))
    rows=[]
    for meta,hist,models,a,b in ctx:
        out=[]
        for m in models:
            if m['arm']!='M999-N':continue
            methods=access(data,meta,a,b,m)
            p,q=(tuple(t['path']) for t in [methods[0],methods[-1]])
            av=[(methods[0][g]['hp']-methods[-1][g]['hp']) for g in ('A','B')]
            out.append(dict(run=m['run'],gain=fmean(av),A=av[0],B=av[1],
                first_change=next((i+1 for i,(j,k) in enumerate(zip(p,q)) if j!=k),None),methods=methods))
        rows.append(dict(**meta,history=list(hist),runs=out,mean=mean_key(out,'gain')))
    # Fixed case selection: largest positive and negative question average. Additionally keep
    # every question from the two most extreme worlds. Never feeds back into inference.
    by=groups(rows,['seed'])
    result=[]
    for sign,kind in [(1,'gain'),(-1,'loss')]:
        top=max(rows,key=lambda r:sign*r['mean'])
        world=max(by,key=lambda k:sign*mean_key(by[k],'mean'))
        for item in rows:
            if (item is top and sign*top['mean']>0) or (item['seed'],)==world:
                key=item['id']
                u=data['roots']['db'][key]
                result.append(dict(**item,case=kind,extreme_question=(item is top and sign*top['mean']>0),
                    extreme_world=(item['seed'],)==world,world_delta=mean_key(by[item['seed'],],'mean'),
                    start=u['start'],menus=u['menus']))
    return result

def end_tables(long):
    q=list(comparable_rows())
    out=dict(protocol_match=q)
    if long:
        extra=extended(setup('five'),observe('FA'),observe('FB'),5)
        out.update({'five_'+k:v for k,v in extra.items()})
    out.update(audits([g for g in OWNER if long or OWNER[g]!='five']))
    return out
def final(long):
    publish(end_tables(long))
    put('coverage.json',dict(five=long,readout='history only; no training or automatic deployment'))
def main():
    gc.disable()
    for item in sys.argv[1:]:
        gate(600000000,False)
        if item in OWNER:
            publish_phase(item)
            if OWNER[item]=='held':select_one(item)
        elif item in ('N','H'):
            out=phase_tables(item)
            publish(out)
            if item=='N':put('cases.json.gz',cases())
            else:print('H queries',out['high_paired'][0]['questions'],flush=True)
        elif item in ('finish','omit-five'):
            final(item=='finish')
        else:raise ValueError(item)
if __name__=='__main__':main()
