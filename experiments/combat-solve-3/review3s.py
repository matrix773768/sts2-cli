"""Derive counts from the locked raw witnesses, without calling the reporting modules."""
from ctx3s import *
from scan3s import baseline
def csv_rows(name):
    with (D3s/(name+'.csv')).open(encoding='utf8',newline='')as fp:return list(csv.DictReader(fp))
def verify():
    baseline()
    frozen=read(Z3s/'lock.json')
    assert frozen==read(D3s/'LOCK.json')
    assert all(hashfile(H3s/k)==h for k,h in frozen['code'].items())
    assert all(hashfile(Z3s/k)==h for k,h in frozen['inputs'].items())
    inputs=read(Z3s/'start.json');plan=read(Z3s/'plan.json');first=read(Z3s/'first.json')
    assert inputs['at']<plan['at']<=first['at']<frozen['at']
    assert inputs['transfer']==plan['first']and not set(inputs['learn'])&set(plan['first'])
    assert set(first['result'])==set(plan['first'])
    ir=read(D3s/'PROGRAMS.json')['prod'];assert ir==read(Z3s/'ir/prod.json')
    for k,d in first['result'].items():assert dict(d,code=ir[k]['code'])==ir[k]
    assert all(hashfile(H3s/k)==h for k,h in plan['extractor'].items())
    root=read(Zss/'map-ABC.gz');old={r['donor']for r in read(Zss/'set-ABC.gz')}
    selected=read(Z3s/'set.gz');assert len(set(r['donor']for r in selected))==len(selected)==48
    assert all(r['part']==('build'if j<34 else'probe')and ((r['donor']in old)==(j==6))for j,r in enumerate(selected))
    assert selected[6]['rank']=='31529'
    assert set(plan['pilot'])=={r['rank']for r in selected[:6]}
    bill={v['room']:v for v in csv_rows('SCOPE')}
    stage={};sources={};stats=Counter();details={};long=Counter();allvars=Counter()
    scan=read(Z3s/'scan.gz')
    assert len(scan['variants'])==len(csv_rows('VARIANTS'))==425
    for r,d,e,c in zip(root,read(Z3s/'ledger.gz'),scan['evidence'],read(Z3s/'cuts.gz'),strict=True):
        n=r['rank'];assert n==d['rank']==e['rank']==c['rank']and n not in details
        details[n]=(r,d)
        allvars.update(e['variants'])
        assert int(not r['checked'])==sum(t.startswith('failure.')for t in e['causes'])
        g=bool(d['gaps']);base=not r['remaining'];aut=not c['auto']
        assert base==(not c['mapping'])and base<=aut<=(not g)
        needs=any(h.startswith('card.')for h in r['remaining'])
        extra=set(d['used'])&set(inputs['existing']);auto=set(d['used'])&ir.keys()
        reason='denied'if g else 'base'if base else ('joint-new'if needs else'joint-old')if extra and auto else 'existing'if extra else 'new-auto'if needs else'old-auto'
        for side in [r['room'],'ALL']:
            stats[side,'localized']+=int(not r['checked']);stats[side,'bound']+=d['bind']
            stats[side,'admitted']+=not g
            sources.setdefault((side,reason),[]).append(r['donor'])
            for key,z in [('parent',r['remaining']),('mapping',c['mapping']),('automatic',c['auto']),('final',d['gaps'])]:
                if not z:stage.setdefault((side,key),[]).append(r['donor'])
                if side!='ALL':long[side,key,'longer'if '+'.join(z).count('+')>=3 else '+'.join(z)or'pass']+=1
    assert len(details)==8192
    assert long=={(v['room'],v['stage'],v['reason']):int(v['count'])for v in csv_rows('GAPS')}
    for v in csv_rows('VARIANTS'):assert allvars[v['key']]==int(v['Weak'])+int(v['Normal'])
    for v in csv_rows('STAGES'):
        ds=stage[v['room'],v['stage']]
        assert len(ds)==int(v['static'])and len(set(ds))==int(v['donors'])
    totals=Counter();played=Counter();uses=Counter();receipts={}
    for j,(r,b,off)in enumerate(zip(selected,csv_rows('BATTLES'),read(Z3s/'disabled.gz'),strict=True)):
        tag=r['rank'];a,d=details[tag];assert not d['gaps']and a['donor']==r['donor']
        assert off['rank']==tag and off['blocked']==a['remaining']
        pair=read(Z3s/f'run/{tag}.gz');cold=read(Z3s/f'cold/{tag}.gz')
        assert b['cold']==hashfile(Z3s/f'cold/{tag}.gz')and b['case']==f'T{j+1:02d}'
        assert cold['refs']['D']==cold['refs']['U']
        assert pair['U']['states']==pair['D']['states']and pair['U']['full']==pair['D']['full']
        z=pair['D'];loss=sum(max(0,p-q)for t in z['full']['paid']for p,q in t)
        assert loss==int(b['loss'])==z['loss']==sum(e[4]for e in cold['events'])
        assert len(z['tape'])==len(cold['events'])==int(b['steps'])
        assert [e[3]for e in cold['events']]==z['tape']
        assert [e[2]for e in cold['events']]==[a for q in z['quotes']for a in q['path']]
        assert b['result']==('dead'if z['full']['dead']else'win')
        assert all(0<e[5]<=e[6]for e in cold['events'])
        assert len(cold['sides'])==int(b['alt'])
        for t in z['states']:
            name=t['label'].split(':')[0].rstrip('+')
            if name in ir:played[name]+=1
        for q,p in zip(z['quotes'],pair['U']['quotes'],strict=True):
            assert all(q[k]==p[k]for k in q if k not in ('fast','guards','ns'))
            uses.update(q['uses'])
        receipts[b['case']]=dict(run=hashfile(Z3s/f'run/{tag}.gz'),cold=b['cold'])
        totals.update({k:int(b[k])for k in ('loss','alt','steps','quotes','truncated','edges','fast','outside','uses','old_quotes')})
        for side in (r['room'],'ALL'):
            assert r['donor']in sources[side,b['cause']]
            stats[side,'complete']+=1;stats[side,'loss']+=loss;stats[side,'deaths']+=z['dead']
            stats[side,b['cause']]+=1
    for v in csv_rows('ORIGIN'):
        ds=sources.get((v['room'],v['source']),[])
        assert (len(ds),len(set(ds)),stats[v['room'],v['source']])==tuple(map(int,(v['static'],v['donors'],v['complete'])))
    for v in csv_rows('PIPELINE'):
        k=v['kind']
        if k in ir:
            assert (played[k],uses[k],uses[k+'+'])==(int(v['chosen']),int(v['base_uses']),int(v['up_uses']))
    for side,v in bill.items():
        for key in 'localized admitted bound complete loss deaths'.split():assert stats[side,key]==int(v[key])
    print(totals,played)
    return dict(files=src3s(),lock=hashfile(Z3s/'lock.json'),csv={p.name:hashfile(p)for p in D3s.glob('*.csv')},
        totals=totals,played=played,uses=uses,receipts=receipts,programs=hashfile(D3s/'PROGRAMS.json'),review='cold-native + independent reductions')
if __name__=='__main__':
    data=verify()
    if (D3s/'REVIEW.json').is_file():assert read(D3s/'REVIEW.json')==data
    else:put3s(D3s/'REVIEW.json',data)
