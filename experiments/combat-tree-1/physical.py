"""FULL native restore, matched policy cost and cold checks with frozen r2."""
from main_tree import *
from contextlib import contextmanager
from fractions import Fraction

DRINK={82,84,85,86,87,92,94,95,96,97,118,119}
CONFIG={k:'G1' for k in 'GMWAC'}
NAMES=NATIVE
DECODE=NATIVE
def use(label):
    t=base()
    t.c.OUT=t.b.OUT=OUT
    t.c.DOC=t.b.DOC=DOC
    warm=history('dev.gz')['groups']['S'][0]['rank']
    if label=='heat':
        ids=[warm,'228']
        arms='PrGMWAC'
    else:
        assert label=='native'
        cfg=checkplan()
        assert cfg['files']['physical.py']==pin(HOME/'physical.py')
        ids=[warm,*cfg['physical']]
        arms=''.join(NATIVE)
    return t,ids,arms
class Many(dict):
    def poll(self):
        return next((h.poll() for h in self.values() if h.poll() is not None),None)
@contextmanager
def services(arms,exe):
    with ExitStack() as stack:
        yield Many({k:stack.enter_context(service(k)) for k in [OLD,FULL,NARROW]})
def pick(h,g,s,u,a,index):
    if a=='r':
        from roll8 import quote
        return quote(g,s,u,a,index)
    start=now()
    assert g.x[121]==s[124]==0
    row=dict(code=g.code,state=g.init)
    if a=='G':
        d=unpack(send(h[OLD],'act' if not index else 'again',dict(code=g.code,state=s),'G',12,24)['D'][0])
    else:
        arm=NATIVE[a]
        narrow=a in 'MW'
        z=(partial(h[NARROW],row,arm,cmd='branch',current=s) if narrow else branch(h[FULL],row,arm,current=s))
        v=dict(zip(NF if narrow else EXTRA,z['D'][0],strict=True))
        d=dict(v,paid=v['fee'],ix=v['j'])
    return dict(d,path=path(d),ns=now()-start),[]
def run(label):
    guard()
    t,ids,arms=use(label)
    def log(name,group,letters):
        weeks=get('pool.gz')
        assert name==label and letters==arms
        rows=t.get(ids)
        assert len(set(t.donor(r) for r in rows))==len(rows)
        assert not t.owners().intersection(t.donor(r) for r in rows)
        if label!='heat':
            assert not {t.donor(r) for r in rows[1:]}.intersection(weeks['excluded'])
            assert [r['key'] for r in roster()[:10]]==[t.key(r) for r in rows[1:]]
        data=dict(sample=t.info(rows),arms=arms,config=DECODE,group=group,exe=pin(executable(FULL)),
            models={CONFIG[a]:verify_weight(CONFIG[a]) for a in arms if a in CONFIG},code=pin(HOME/'physical.py'),
            rule=t.read(t.D/'DOMAIN.json')['binary'],prior=pin(OUT/'main.json'))
        save(label+'/lock.json',data)
        return rows
    t.b.pin=log
    t.b.engine=lambda:services(arms,BUILD)
    t.b.method=lambda h:lambda *args:pick(h,*args)
    t.b.paired(label,'pilot' if label=='heat' else 'transfer',arms)
def review(label):
    guard()
    t,ids,arms=use(label)
    from cold8 import effect,material
    from scope8 import restored,compare8,edge8
    manifest=get(label+'/lock.json')
    assert manifest['exe']==pin(executable(FULL)) and manifest['code']==pin(HOME/'physical.py')
    rows=t.get(ids)
    assert t.info(rows)==manifest['sample']
    t.bind8()
    data=t.b.actual(rows)
    counts=Counter()
    reader=t.b.Host()
    try:
        with t.worker8('end8') as u,services(arms,PREV/'r2') as h,service(FULL) as tr:
            t.b.admits(rows,data,u)
            for index,r in enumerate(rows):
                if index==0:continue
                f=f'{label}/{index}.gz'
                saved=get(f)
                assert saved['key']==t.key(r)
                x=data[r['entry']]
                result=dict(sha=pin(OUT/f),key=saved['key'])
                for wave in ('results','repeat'):
                    if wave not in saved:continue
                    result[wave]={}
                    assert set(saved[wave])==set(arms)
                    for arm,v in saved[wave].items():
                        assert 'error' not in v,(r['rank'],arm,v.get('error'))
                        seq=t.b.replay(reader,r,x,v)
                        acts=[effect(frame,a) for frame,a in zip(seq[:-1],v['tape'],strict=True)]
                        fee=sum(a-b for nf in seq[1:] for a,b in nf['paid'] if a>b)
                        assert v['loss']==sum(v['bills'])==fee
                        assert sum(a.startswith('drink.') for a in acts)==v['drink']
                        if wave=='repeat':
                            assert all(v[k]==saved['results'][arm][k] for k in ('tape','loss','bills','drink','death','hashes'))
                        result[wave][arm]=dict(fee=fee,acts=acts,settled=seq[-1]['settled'],dead=int(v['death']))
                        counts['runs']+=1
                        counts['moves']+=len(acts)
                        if arm=='P':
                            assert v['proof']
                            continue
                        g=t.b.Game8(restored(r,seq[0]))
                        assert v['off']==0 and v['paid']==v['bills'] and v['full']['loss']==fee
                        step=0
                        state=g.init
                        for j,q in enumerate(v['quotes']):
                            if arm=='r':
                                check,_=t.b.quote(g,state,u,arm,j)
                                assert t.raw(material(check))==t.raw(material(q))
                            elif arm=='G':
                                v2=send(h[OLD],'menu',dict(state=g.init,code=g.code),*state,oldarm(NAMES[arm]),12,24)
                                c=unpack(v2['D'][0])
                                assert path(c)==q['path'] and c['paid']==q['paid'] and c['ix']==q['ix']
                            else:
                                row=dict(state=g.init,code=g.code)
                                if arm=='M':
                                    d=branch(tr,row,'X1',current=state)['D'][0]
                                elif arm=='W':
                                    d=partial(h[NARROW],row,'W15',cmd='branch',current=state)['D'][0]
                                else:
                                    d=branch(tr,row,NATIVE[arm],current=state)['D'][0]
                                c=dict(zip(NF if arm=='W' else EXTRA,d,strict=True))
                                assert path(c)==q['path'] and all(c[v]==q[v] for v in ('state','m','j','quote','failed'))
                            counts['cold_decisions']+=1
                            for pos,a in enumerate(q['path']):
                                if state is None and v['death']:break
                                f0,f1=seq[step:step+2]
                                menu=compare8(g,state,u,f0)
                                assert a==v['codes'][step] and menu[a]==v['tape'][step]
                                state,c,w,d=edge8(g,state,a,u,f0['board']['hp'],f1)
                                assert c==v['bills'][step] and Fraction(w,d)==Fraction(*v['law'][step]) and 0<w<=d
                                if pos<len(q['path'])-1 and not v['death']:assert state is not None and w==d
                                counts['edges']+=1
                                step+=1
                        assert state is None and step==len(acts)
                        assert v['drink']==sum(a in DRINK for a in v['codes'])
                save(f'cold/{label}/{index}.gz',result)
                if index%5==0:print('FULL replay',index,dict(counts),flush=True)
    finally:reader.close()
    save(f'cold/{label}/summary.json',counts)
    print('FULL',counts)
if __name__=='__main__':
    (review if sys.argv[1]=='review' else run)(sys.argv[-1])
