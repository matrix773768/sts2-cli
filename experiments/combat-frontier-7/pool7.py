"""Sample membership uses only the unrestricted historical registry and room at entry."""
from hub7 import *
def assemble():
    ensureprep()
    info=pulse('intake',True)
    r=be.r1.rolebook_r()
    assert r==be.r1.get('roles.json')and r['aliases']==768
    reg=P2.parents[1]/'registry.json'
    assert digest(reg)==get(reg.with_name('plan.json'))['registry']=='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
    book=get(reg);assert book['use'].startswith('dev unrestricted research')
    dev=book['worlds']['dev']
    assert len(dev)==192
    # Use the full historical TREE8 development contract, not the subset once
    # reserved for a particular Context / Resource experiment.
    excluded={a['i']for a in old.dev()+old.historical()+six.five()+get(D6/'FROZEN.json')['plan']['ids']}
    for label in ['compat','dev','pilot','locked']:
        assert {x['i']for x,b in get(H6/(label+'.gz'))}<=excluded
    assert len(excluded)==70
    displayed=set(r['examples'])
    roster=defaultdict(list)
    sources={}
    for i,q in enumerate(dev):
        p=P2/f'{i:04}.gz';z=get(p);w=z['world']
        assert z['i']==i and z['master']==q['master']and w['world']==q['seed']and z['verified']=='FULL'
        key=pv.sha(pv.raw(q))[:16]
        assert key not in sources
        sources[key]=i
        role='archive'if i in excluded else 'dev'if i in displayed else 'reserve7'
        h=digest(p);seen=Counter()
        for j,ent in enumerate(w['ov_fights']):
            cell=str(ent['entry']['act'])+ent['room']
            if cell not in CELLS:continue
            name=f'w{i:03}'+cell+('' if not seen[cell]else f"r{seen[cell]+1}")
            seen[cell]+=1
            roster[role].append(dict(id=name,i=i,j=j,cell=cell,donor=key,prefix=h,occ=seen[cell],group=role))
    # Frozen F5/F6 cases retain their original exact j. Never identify a donor
    # through the within-room ordinal alone.
    back={}
    for x in old.dev()+old.historical()+six.five()+get(D6/'FROZEN.json')['plan']['ids']:
        assert sources[x['donor']]==x['i']
        if x['id']in back:assert back[x['id']]==x
        back[x['id']]=x
    assert len({v['i']for v in back.values()})==70
    sub={k:{a['donor']for a in rows}for k,rows in roster.items()}
    assert sum(map(len,sub.values()))==len(sources)==192
    assert not (sub['dev']&sub['reserve7']or sub['archive']&sub['reserve7']or sub['archive']&sub['dev'])
    assert all(x['i']not in displayed for x in roster['reserve7'])
    stats=[dict(scope=name,donors=len(sub[name]),room=c,first=sum(x['cell']==c and x['occ']==1 for x in rows),all=sum(x['cell']==c for x in rows))
            for name,rows in roster.items()for c in CELLS]
    roster['reg']=list(back.values())
    log(H/'domains.json',dict(roster))
    log(W/'survey.json',dict(clock=info,use=book['use'],registry=digest(reg),dev=len(dev),excluded=sorted(excluded),
        earlier=Counter(str(a['i'] in r['excluded'])for a in roster['reserve7'] if a['occ']==1 and a['cell']=='1Weak'),
        rationale='F5 and F6 donors diagnostic regression only. Other historical named donors develop. Remaining 52 unseen this night. No training or new worlds.',r1=digest(L/'combat-resource-1/run01/roles.json')))
    table('POOL',stats)
    for name in ('dev','reserve7'):
        group=[r for r in roster[name]if r['occ']==1]
        print(name,len(sub[name]),len(group),Counter(x['cell']for x in group))
    for label in ('pilot','dev','compat','locked'):
        source=get(H6/(label+'.gz'));pack('f6'+label,[r for r,b in source])
        assert panel('f6'+label)==source
    group=sorted([r for r in roster['dev']if r['occ']==1],key=lambda r:sig(['launch7',r['id']]))
    by={c:[r for r in group if r['cell']==c]for c in CELLS}
    for label,n in [('scout',1),('quick',4),('tune',16)]:
        pack(label,[v for i in range(n)for c in CELLS for v in by[c][i:i+1]if i<4 or c[1:]in ('Elite','Boss')])
    pack('dev',[v for i in range(70)for c in CELLS for v in by[c][i:i+1]])
    pack('problems',[back[k]for k in ('w0702Boss','w1152Boss','w1592Boss','w0952Elite','w0571Elite','w0642Elite','w1792Boss','w1902Weak')])
    stamp('SOURCES',dict(scope='F7 NIGHT v1.1',admission='TREE8 historical dev only, donor partition before strategy testing. First observed encounter of each act-room. Reserve7 withheld from tuning.',stats=stats),
          [reg,H/'domains.json',W/'start.json',W/'survey.json',D6/'CLOSED.json',H6/'clean/cold1/pin.json',H5/'deps.json'])
if __name__=='__main__':assemble()
