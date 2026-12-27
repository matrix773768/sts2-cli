"""Reconcile the two pre-registered cohorts, raw trajectory order and
primary timers. Independent re-assembly of the repricing samples and laws."""
from main_tree import *
def cost():
    checkplan()
    rows=[];full=PANEL[1:9];comp=Counter()
    cfg=get('main.json')
    for name,h in cfg['previous_records'].items():assert pin(OUT/'single'/name)==h
    assert {r['donor'] for r in selected()+pilot()}.isdisjoint(r['donor'] for r in roster())
    assert set(get('review/admit.json'))==set(cfg['ids'])
    seen=set()
    for i,r in enumerate(roster()):
        key=r['key'];rank=r['rank']
        verify=number('complete-verify',key)
        assert verify not in seen;seen.add(verify)
        for j in range(8):
            v=group(r,j);offset=(i+j)%len(PANEL)
            assert list(v)==PANEL[offset:]+PANEL[:offset]
            outer=number('complete-outer',key,j)
            assert outer not in seen;seen.add(outer)
            for a,z in v.items():
                assert z['salt']==outer and z['won'] and z['paid']==sum(x[5] for x in z['steps'])
                q=describe(z,a)
                assert not q['cuts']
                asteps=[x for x in z['steps'] if (x[8] if a not in ['G1','E2'] else unpack(x)['auto'])]
                limits=Counter()
                if a in full:
                    assert not q['sampled']
                    for x in asteps:
                        assert x[30]<=LIMIT
                        if x[28]==1:
                            assert rank=='21138' and j==1 and x[0]==7855321153511980073 and x[32]==0
                            limits['direct']+=1
                        if x[28]==3:
                            assert a=='U640' and x[32]==1 and x[34]==1
                            limits['restore']+=1
                        assert x[28] in [0,1,3]
                        limits['d2complete']+=x[32]==2
                        limits['local3']+=x[26]>0
                if j==0:
                    total=sum(x[10] for x in z['steps'])/1e6 if a not in ['G1','E2'] else None
                    stages=sum(q.get(f,0) for f in ['generate','chance','net','back','order'])
                    rows.append(dict(rank=rank,room=r['room'],arm=a,wall=q['ms'],cpu=q['cpu'],pipe=q['ms']-q['rust'],
                           rust=q['rust'],outside_decision=q['rust']-total if total is not None else None,
                           decision=total,other=total-stages if total is not None else None,
                           **{f:q.get(f) for f in ['generate','chance','net','back','order','steps','calls','hits','auto','work','aug','slow','raw','trunc']}))
                comp[r['room'],a,'auto']+=len(asteps)
                for k,n in limits.items():comp[r['room'],a,k]+=n
    table('SOLO.csv',rows)
    table('DEPTH.csv',[dict(room=k,arm=a,**{f:comp[k,a,f] for f in ['auto','direct','restore','d2complete','local3']}) for k in ['Normal','Weak'] for a in full])
    print('streams',len(seen))
def check():
    checkplan()
    counts=Counter()
    for k in roster():
        ix=k['rank']
        sums={}
        for a in PANEL:
            z=get(f'eval/{ix}-{a}.gz');sums[a]=z
            d=z['D'][0]
            assert len(z['Y'])==64 and not d[22] if a not in SAMPLED else len(z['Y'])==64
            assert all(min(y[1:3])>=0 for y in z['Y'])
            if 'L' in z:
                l=z['L'][0];assert abs(sum(l[5:15])-10**6)<=4 and abs(l[-1]-d[9])<100
                counts['law']+=1
            if a in PANEL[1:9]:
                assert all(f[9]==(3 if f[7] else 1) for f in z['F'])
                assert sum(y[4] for y in z['Y'])==0
                counts['full_64']+=64
            if a=='U640' and d[28]==3:
                assert z['F']==sums['D1']['F'] and z['Y']==sums['D1']['Y']
                counts['rollback_all_prices']+=1
            if a in ['G1','E2']:
                assert d[:8]==group(k,0)[a]['steps'][0][:8]
            counts['roots']+=1
        for a,b in zip(sums['B15']['F'],sums['D1']['F'],strict=True):assert a[:9]==b[:9] and a[-1]>=b[-1]-1
    for k in pilot():
        i=k['rank']
        for a in ['A2','A1','X1','X2','G1','C110','E2']:
            z=get(f'probe/{i}-{a}.gz')
            assert z['D'][0][28]==0 and len(z['Y'])==64
            if a in ['A2','A1','G1','E2']:
                y=get(f'legacy/{i}-{a}.gz')
                assert y['D'][0][:10]==z['D'][0][:10] and y['F']==z['F']
                counts['fixed_across_shifts']+=1
        d=get(f'survey/{i}-D1.gz')
        w=get(f'ncheck/{i}-W100.gz')
        assert d['F']==w['F'] and d['O']==w['O']
        w,x=(get(f'ncheck/{i}-{j}.gz') for j in ('W0','X1'))
        assert w['F']==x['F'] and w['O']==x['O']
        counts['anchor_pairs']+=2
    save('review/cross.json',counts)
    print(counts)
if __name__=='__main__':
    for cmd in sys.argv[1:]:globals()[cmd]()
