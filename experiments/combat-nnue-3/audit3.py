"""Independent pass. Decode the recorded paths with the audit menu, regenerate
all proposal tensors and re-simulate prehashed tickets plus all censored roots."""
from data3 import *
def panels():
    t=base()
    cfg=design()
    allrows={r['rank']:r for r in get('pool.gz')['rows'] if r['rank'] in cfg['L']+cfg['R']}
    assert len(allrows)==176 and len({r['donor'] for r in allrows.values()})==176
    assert not {r['donor'] for r in allrows.values()}.intersection(get('pool.gz')['excluded'])
    view=t.access.load_dev()
    count=0
    for r,g,_ in t.verify_all(set(allrows)):
        t.access.require_dev(view,r['entry'],r['donor'])
        v=allrows[r['rank']]
        assert v['key']==t.key(r) and t.donor(r)==v['donor']
        assert list(g.code)==v['code'] and list(g.init)==v['state'] and g.x[121]==0 and not blocked(r)
        count+=1
    print('verified',count)
    save('cold/admission.json',dict(verified=count,access=pin(Path(t.access.__file__)),design=pin(OUT/'design.json')))
def recount(op):
    guard()
    cfg=design()
    src=rows('full')
    path=OUT/'full'
    stats=Counter()
    cases=[]
    exes=pin(executable('reader'))
    isbank=op=='bank'
    w=op[:2].replace('G3','G2')+op[2:] if op.startswith('G3') else 'G1'
    role=int(op!='F2')
    spec=get(path/op/'spec.json')
    assert spec['fingerprint']==verify_weight(w)
    if not isbank:
        assert spec['teacher']==(w if role else 'cheap10')
    receipt=get(path/op/'receipt.json')
    for file,z in receipt['files'].items():assert digest(path/op/file)==z
    for k in range(cfg['workers']):
        with service('reader',w,path/op/f'{k}.f32' if isbank else None) as h:
            for i,b in enumerate(readlog(path/op,k)):
                index=i*cfg['workers']+k
                r=src[index]
                assert index==b['index'] and b['salt']==number('visit3','full',r['entry'])
                assert b['role']==[0,1,0,1,2][number('access3',r['entry'])%5]
                stats['roots']+=1
                cut=any(-1 in f[7:] for f in b['F'])
                if not isbank and not cut and number('cold3',r['entry'])%32:continue
                stats['censored_roots']+=cut
                stats['replayed']+=1
                vals=[]
                for step,m in enumerate(b['M']):
                    ticket=0 if isbank else number('iter3','full',op[1],r['entry'],step)
                    if not isbank:assert m[-1]==ticket
                    vals.extend([m[3],ticket])
                z=send(h,'bank',r,b['salt'],b['role'] if isbank else role,cfg['tickets'],len(b['M']),*vals)
                assert z['E'][0]==b['E'][0][:2]
                for v,m in zip(z['K'],b['M'],strict=True):
                    assert v[:3]==m[:3] and v[4]==m[9]
                    if isbank:assert v[3]==m[10]
                    stats['menus']+=1
                    stats['choices']+=v[4]
                for a,v in zip(b['F'],z['V'],strict=True):
                    assert a[:7]==v[:7] and a[7:]==v[8:],(op,index,a,v)
                    stats['proposals']+=1
                    stats['features']+=int(isbank and b['M'][a[0]][9] and not a[6])
                    stats['votes']+=len(v[8:])
                    stats['cuts']+=v[8:].count(-1)
                cases.append([index,sha(raw(z))])
    assert stats['roots']==len(src)
    if isbank:
        assert stats['features']==receipt['counts']['label_rows']
        assert stats['proposals']==receipt['counts']['candidates']
    else:assert stats['cuts']==receipt['counts'].get('cuts',0)
    print(op,stats,flush=True)
    h=save(f'cold/{op}.gz',cases)
    save(f'cold/{op}.json',dict(summary=stats,details=h,reader=exes,weight=verify_weight(w),source=pin(path/op/'receipt.json')))
def compare():
    cfg=design()
    for gen in '23':
        for s,seed in cfg['seeds'].items():
            spec=get(f'full/paired{gen}{s}.json')
            arms=[get(f'{arm}{gen}{s}/model.json') for arm in 'FG']
            for u in ['init','batches','norm','paired','chain','steps','seed']:assert arms[0][u]==arms[1][u]
            assert arms[0]['steps']==3000 and arms[0]['seed']==seed
            assert arms[0]['paired']==pin(OUT/f'full/paired{gen}{s}.json')
            assert arms[0]['teacher']['teacher']==('cheap10' if gen=='2' else 'G1')
            assert arms[1]['teacher']['teacher']==('G1' if gen=='2' else 'G2'+s)
            for arm,info in zip('FG',arms):
                name=arm+gen+s
                assert verify_weight(name)==info['sha']
                assert info['teacher']==get('full/'+name[:2]+(s if name[:2]=='G3' else '')+'/spec.json')
            assert spec['stats']['masked']==len(spec['masks'])
    for name,path in [('G1',model('G2a')),('G2b',model('G2c')),('G3a',model('G2a')),('F2a',model('G2a'))]:
        try:verify_weight(name,path)
        except AssertionError:continue
        raise AssertionError('swapped weights passed')
    print('lineage and negative substitutions OK')
    save('cold/lineage.json',dict(negative=4,pairs=6))
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='admit':panels()
        elif op=='weights':compare()
        else:recount(op)
