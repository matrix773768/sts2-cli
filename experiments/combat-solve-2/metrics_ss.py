from freeze_ss import *
import statistics,math
def grouped(rows,fn):
    gs=defaultdict(list)
    for r in rows:gs[fn(r)].append(r)
    return sorted(gs.items())
def stats():
    rows=locked();cases={};sides=Counter();power=[];difficult=[];pairs=[];roots=[];cold={};cases_by_rank={}
    def flag(r):return ''.join(r['added'])or'base'
    for i,r in enumerate(rows):
        k=r['rank'];name=f'T{i+1:02d}';cases_by_rank[k]=name
        runs=[read(Zss/f'{tag}/{k}.gz')for tag in ('run','reverse')]
        y=read(Zss/f'cold/{k}.gz');cold[k]=hashfile(Zss/f'cold/{k}.gz')
        assert y['rank']==k
        refs=y['refs'];t=runs[0]['D'];qs=t['quotes'];sw=t['switch']
        def mean(key,arm):return sum(x[arm][key]for x in runs)/2e6
        counts=Counter(y['counts']);sides+=counts
        sides['alternatives']+=len(y['sides'])
        change=sum(a!=b for a,b in zip(sw,sw[1:]))
        row=dict(case=name,part=r['part'],room=r['room'],encounter=r['enc'],added=flag(r),
            adapter='complete'if r['wide']else'refused',result='death'if t['dead']else'win',
            loss=t['loss'],drink=refs['D']['drink'],discard=refs['D']['discard'],self_loss=counts['self'],card_loss=refs['D']['card_loss'],
            steps=len(sw),calls=len(qs),physical_hot=sw.count('F'),changes=change,reentry=len(re.findall('U+F',sw.lstrip('U'))),
            missed=sum(q['real_outside']for q in qs),max_turn=max(q['turns'] for q in qs),max_depth=max(q['depth']for q in qs),
            max_fan=max(q['peaks']for q in qs),**{key:sum(q[key]for q in qs)for key in COUNTS if key not in ('turns','depth','peaks')},
            u_ms=mean('cpu','U'),d_ms=mean('cpu','D'),u_wall_ms=mean('wall','U'),d_wall_ms=mean('wall','D'),
            u_native_ms=mean('physical','U'),d_native_ms=mean('physical','D'),route=sw,alternatives=len(y['sides']),cold=cold[k])
        cases[r['entry']]=row
        if k in PILOTSS:
            ctl=read(Zss/f'controls/{k}.gz')
            for a in 'PWD':
                u=refs[a];v=ctl.get(a,t)
                power.append(dict(case=name,arm=a,loss=u['loss'],dead=u['dead'],drink=u['drink'],discard=u['discard'],
                    card_loss=u['card_loss'],self_loss=counts['self'] if a=='D'else u['card_loss'],
                    delta_to_D=u['loss']-t['loss'],cpu_ms=v['cpu']/1e6 if a!='D'else row['d_ms'],receipt=u['receipt']))
        if 'wide'in refs:
            cost=read(Zss/f'cost/{k}.gz')
            for tag in ('D','wide','strata','both'):
                v=cost.get(tag,t);assert v['loss']==refs[tag]['loss']
                difficult.append(dict(case=name,arm=tag,width=v['width'],picks=v['picks'],loss=v['loss'],dead=v['dead'],calls=len(v['quotes']),
                   edges=sum(q['edges']for q in v['quotes']),cpu_ms=v['cpu']/1e6,wall_ms=v['wall']/1e6))
        for j,run in enumerate(runs):
            for a in 'UD':
                v=run[a]
                pairs.append(dict(case=name,trial=j+1,arm=a,first=int((i+j)%2==int(a=='D')),cpu_ms=v['cpu']/1e6,
                    wall_ms=v['wall']/1e6,native_ms=v['physical']/1e6,receipt=v['full']['fingerprint']))
        cursor=0
        for j,q in enumerate(qs):
            path=t['states'][cursor:cursor+len(q['path'])]
            roots.append(dict(case=name,index=j+1,segment=' '.join(v['label']for v in path),route=sw[cursor:cursor+len(path)],
                value=q['value'],missing=q['unseen'],den=q['den'],outside=q['real_outside'],paid=sum(v['price'] for v in path),
                **{k:q[k]for k in COUNTS}))
            cursor+=len(path)
    assert len(cases)==56
    for n,v in [('BATTLES',list(cases.values())),('BILLING',pairs),('ROOTS',roots),('COST',difficult),('POWER',power),('PROFILE',read(Zss/'profile.gz'))]:
        table(Dss/(n+'.csv'),v)
    print('sides',sides)
    comp=[]
    for v in read(Zss/'compat.gz'):
        for a,z in v['runs'].items():
            q=z['q'];comp.append(dict(name=v['name'],enc=v['i'],mask=v['mask'],arm=a,path=q['path'],estimate=q['estimate'],
                states=q['states'],edges=q['edges'],inner_ns=q['ns'],cpu_ns=z['cpu']))
    table(Dss/'J.csv',comp)
    survey=read(Zss/'map-ABC.gz')
    assert len(survey)==8192 and len({v['donor']for v in survey})==2401
    split={r['entry']:r for r in rows}
    ledger=[]
    for v in survey:
        k=v['entry'];one=cases.get(k)
        if one:assert v==split.pop(k)
        states=dict(J='unconnected')
        for stage in ('','A','AB','ABC'):
            ok=release(v,stage);done=bool(one)and (ok and (stage in ('','ABC')or
                v['part']=='build'and ((stage=='A'and one['case']<='T24')or stage=='AB'and one['case']<='T32')))
            status='refused'if not ok else'untried'if not done else'developed'if stage in ('A','AB')else one['result']
            states[stage or 'adapter']=status
        ledger.append([v['entry'],v['donor'],states,one])
    assert not split
    putss('ledger.gz',ledger)
    enc=[]
    for (room,name),sub in grouped(survey,lambda v:(v['room'],v['enc']))+[((room,'ALL'),[r for r in survey if room in (r['room'],'ALL')])for room in ('Weak','Normal','ALL')]:
        tested=[cases[r['entry']]for r in sub if r['entry']in cases]
        ok=[r for r in sub if not r['remaining']]
        gap=Counter(k for r in sub for k in r['remaining'])
        enc.append(dict(room=room,encounter=name,n=len(sub),old1=sum(r['old1']for r in sub),wide=sum(r['wide']for r in sub),rrb=sum(r['rrb']for r in sub),
            A=sum(release(r,'A') for r in sub),AB=sum(release(r,'AB')for r in sub),ABC=len(ok),
            donors=len({r['donor']for r in ok}),incomplete=sum(not r['checked']for r in sub),
            tested=len(tested),kept=sum(v['added']=='base'for v in tested),new=sum(v['added']!='base'for v in tested),
            wins=sum(v['result']=='win'for v in tested),death=sum(v['result']=='death'for v in tested),
            untested=len(ok)-len(tested),denied=len(sub)-len(ok),unproven=len(sub)-len(tested),
            common=' | '.join(k+' '+str(n) for k,n in gap.most_common(4))))
    table(Dss/'ENCOUNTERS.csv',enc)
    for r in enc[-3:]:print(r)
    q=[]
    for stage in ('base','A','AB','ABC'):
        for side in ('build','probe','ALL'):
            sub=[r for r in survey if side in ('ALL',r['part'])]
            sets=defaultdict(list)
            for r in sub:
                if not r['checked']:continue
                z=frozenset(r['remaining']+['module.'+j for j in r['added']if j not in stage])
                if z:sets[z].append(r)
            groups=[]
            for z,vals in sets.items():
                if len(z)>3:continue
                pool=[r for a,v in sets.items()if a<=z for r in v]
                groups.append(dict(stage=stage,part=side,blocks='+'.join(sorted(z)),potential=len(pool),needs_all=len(vals),
                    donors=len({r['donor']for r in pool}),Weak=sum(r['room']=='Weak'for r in pool),Normal=sum(r['room']=='Normal'for r in pool)))
            q.extend(sorted(groups,key=lambda v:(-v['potential'],v['blocks'])))
    table(Dss/'JOINT.csv',q)
    parts=[]
    for room in ('Weak','Normal'):
        sub=[v for v in survey if v['room']==room]
        for key in ('cards','pots','rels','powers','remaining'):
            for v,count in Counter(x if type(x)==str else str(x) for r in sub for x in set(map(str,r[key]))).most_common():
                hit=[r for r in sub if v in map(str,r[key])]
                parts.append(dict(room=room,field=key,value=v,n=count,denied=sum(bool(r['remaining'])for r in hit),
                    full=sum(r['entry']in cases for r in hit),donors=len({r['donor']for r in hit})))
    table(Dss/'FEATURES.csv',parts)
    putss('reviewed.json',dict(cold=cold,sides=sides,ledger=hashfile(Zss/'ledger.gz'),frozen=hashfile(Zss/'lock.json')))
if __name__=='__main__':stats()
