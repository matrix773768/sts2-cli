from runset3s import *
def pools():
    s=clean(text(CC/'pool_order_generated.rs'))
    assert 'true) => g::IRONCLAD_V0111'in text(CC/'pool_order.rs')
    out={}
    for family in 'IRONCLAD SILENT DEFECT NECROBINDER REGENT COLORLESS EVENT TOKEN'.split():
        body=s.split('const '+family+'_V0111:')[1].split('];')[0]
        pile=re.findall(r'CardId::(\w+)',body)
        assert len(set(pile))==len(pile)
        for k in pile:out.setdefault(k,[]).append(family)
    for k in 'MyShinies DingyDagger GodByrd MightyShield MightyWeapon Amnesia'.split():
        out.setdefault(k,[]).append('COLORLESS'if k=='MyShinies'else'TOKEN'if k=='Amnesia'else'EVENT')
    return out
def auto_kind(k,known,pool):
    if k in known:return 'auto'if k not in LEARN[:5]else 'calibration'
    if k in CHECK:return 'existing+checks'
    if k in wide1.old.ORDINARY|wide1.EFFECT:return 'existing'
    if k in math5.KINDS[:118]:return 'limited'
    if k in REJECT:return 'custom'
    if not registry().get(k):return 'source-unknown'
    if k in pool and 'IRONCLAD'in pool[k]:return 'unassessed'
    return 'unassessed'
def index():
    rows=locked();scan=read(Z3s/'scan.gz');ledger=read(Z3s/'ledger.gz')
    dev=read(Z3s/'ir/dev.json');prod=read(Z3s/'ir/prod.json')
    pool=pools();known={**dev,**prod}
    ir=dict(version=pinned()['version'],source_manifest=hashfile(Z3s/'sources.gz'),prod=prod,calibration={k:v for k,v in dev.items()if k not in prod})
    put3s(D3s/'PROGRAMS.json',ir)
    unique=set(k for k,v in pool.items()if 'IRONCLAD'in v);cards=set();vrows=[]
    instances=Counter();occ=Counter();base=Counter();admit=Counter()
    for h,v in sorted(scan['variants'].items(),key=lambda a:(a[1]['card']['kind'],a[1]['card']['level'],a[0])):
        t=v['card'];k=t['kind'];cards.add(k)
        vrows.append(dict(key=h,Weak=v['Weak'],Normal=v['Normal'],**{n:raw(w).decode()if type(w)==list else w for n,w in t.items()}))
        instances[k]+=1
    for r,e,d in zip(root(),scan['evidence'],ledger,strict=True):
        for k in set(scan['variants'][h]['card']['kind']for h in e['variants']):
            occ[k,r['room']]+=1;base[k]+=int(not r['remaining']);admit[k]+=int(not d['gaps'])
    table(D3s/'VARIANTS.csv',vrows)
    res=[]
    for k in sorted(cards|unique|set(known)|set(REJECT)):
        ref=registry().get(k)
        family=known.get(k,{}).get('family','')
        status=auto_kind(k,known,pool)
        try:
            parsed=extract(k);parse='match';family=parsed['family']
            if status=='unassessed':status='extract-only'
        except Unsupported as e:
            parse=str(e)
            if status=='unassessed'and parse in ('unrecognized attack tail','power form','preview','unknown residue','target'):status='needs-template-or-custom'
        res.append(dict(kind=k,pool='+'.join(pool.get(k,['OTHER'])),panel=int(k in cards),variants=instances[k],
             Weak=occ[k,'Weak'],Normal=occ[k,'Normal'],prior=base[k],now=admit[k],scope=status,pattern=parse,family=family,
             function=ref[1]if ref else '',code=math5.KINDS.index(k) if k in math5.KINDS else prod.get(k,{}).get('code','')))
    table(D3s/'CARDS.csv',res)
    print('pool',len(unique),'panel',len(cards),'both',len(unique&cards),len(vrows),'scope',Counter(x['scope']for x in res))
    print('parse only',[(x['kind'],x['family'])for x in res if x['pattern']=='match'and x['kind']not in known])
    print('per pool',Counter(x['pool']for x in res if x['panel']))
    calls=Counter();execs=Counter();alt=Counter();uses=Counter();search=Counter();present=Counter()
    for r in rows:
        tag=r['rank'];run=read(Z3s/f'run/{tag}.gz')['D'];cold=read(Z3s/f'cold/{tag}.gz')
        execs.update(cold['chosen']);alt.update(cold['alternates']);present.update(r['unlock'])
        for q in run['quotes']:
            uses.update(q['uses'])
            calls.update({k.rstrip('+')for k in q['uses']})
        search.update({k.rstrip('+')for q in run['quotes']for k in q['uses']})
    tests=read(Z3s/'tests/learn1.gz')|read(Z3s/'tests/prod1.gz')
    idx=[]
    for k in LEARN+TRANSFER+CHECK+['ThrummingHatchet','Havoc']:
        g=int(k in known);p=known.get(k,{});ok=int(k in tests and k+'+'in tests)
        ctrls=sum(len(tests[n]['samples'])for n in (k,k+'+'))if ok else 0
        idx.append(dict(kind=k,governing='existing'if k in CHECK else 'auto'if g else 'unsupported',
            assignment='calibration'if k in LEARN[:5]else 'dev'if k in LEARN else 'transfer'if k in TRANSFER else 'existing'if k in CHECK else 'reject',
            family=p.get('family',''),identified=g,emitted=g,compiled=g,native_pair=ok,
            controlled_search=int(ok and g and all(tests[n]['uses'][n]for n in (k,k+'+'))),
            panel_search=int(search[k]>0),played=int(execs[k]>0),diff_edges=ctrls,eligible_samples=present[k],
            search_cases=search[k],quotes=calls[k],base_uses=uses[k],up_uses=uses[k+'+'],chosen=execs[k],other=alt[k],
            old_code=int(k in math5.KINDS[:118]),new_op_lines=0))
    table(D3s/'PIPELINE.csv',idx)
    print('use',sum(uses.values()),sum(execs[k]for k in prod),sum(alt[k]for k in prod))
if __name__=='__main__':index()
