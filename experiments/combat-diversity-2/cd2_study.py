"""All rates are conditional on the frozen design. Technical failures never receive Y=0."""
from trajectory import *
from statistics import mean,median
from itertools import product
def ratio(a,b):return a/b if b else None
def avg(q,k):
    v=[r[k] for r in q if r.get(k)!=None]
    return mean(v) if v else None
def reader():
    data={};visible=defaultdict(set)
    probes=obj(Z/'features.json.gz')
    for r in probes['data']:
        if r['visible']:
            for k in (r['tag'],'union'):
                visible[r['unit'],k,'any'].add(r['C'])
                if r['state']=='strict':visible[r['unit'],k,'strict'].add(r['C'])
    for r in gather():
        u=r['unit'];assert u not in data
        if r['status']=='FULL':
            for k in TAGS:
                m=r['metrics'][k];v=visible[u,k,'strict']
                assert v.issubset(m['post'])
                m.update(visible=int(bool(v)),visible_C=len(v),visible_any=int(bool(visible[u,k,'any'])))
        data[u]=r
    return data
def summarize(k,rs,n):
    ok=[r for r in rs if r['status']=='FULL'];wins=[r for r in ok if r['win']];dead=[r for r in ok if not r['win']]
    issue=Counter(r.get('issue') for r in rs if r['status']!='FULL')
    def total(key):return sum(r[key] for r in ok)
    assert all(r['hp']==0 for r in dead) and all(r['hp']>0 for r in wins)
    return dict(panel=k,plan=n,issued=len(rs),unissued=n-len(rs),started=sum(x['started'] for x in rs),
        full=len(ok),technical=len(rs)-len(ok),loader=issue['loader'],inner=issue['inner'],W=issue['W'],observer=issue['observer'],
        stops=dict(Counter(r['stop'] for r in rs)),win=len(wins),loss=len(dead),zero_C=sum(x['C']==0 for x in ok),
        win_rate=ratio(len(wins),len(ok)),per_assigned=ratio(len(wins),len(rs)),max_rate=ratio(len(rs)-len(dead),len(rs)),
        hp=avg(ok,'hp'),hp_sum=total('hp'),hp_won=avg(wins,'hp'),hp_pre=avg(ok,'hp_pre'),max_pre=avg(ok,'max_pre'),
        entry=avg(ok,'entry'),energy=avg(ok,'energy'),relics=avg(ok,'relics'),size=avg(ok,'size'),
        mean_C=avg(ok,'C'),C=total('C'),win_C=sum(r['C'] for r in wins),death_C=sum(r['C'] for r in dead),
        win_has_C=sum(r['C']>0 for r in wins),first_C=avg(ok,'first'),last_C=avg(ok,'last'),turns=avg(ok,'turns'),
        turn_win=dict(Counter(r['turns'] for r in wins)),turn_death=dict(Counter(r['turns'] for r in dead)),
        potions=total('potions'),fairy=total('fairy'),lizard=total('lizard'),roots=total('roots'),nested=total('nested'),
        builds=len({r['h'] for r in ok}),native=sum(r['native_cpu'] for r in rs),cpu=sum(r['paid'] for r in rs))
def panelize(data):
    panels={};goal=read(Z/'lock.json')
    for stage in STAGES:
        seq=plan(stage)
        assert all(x['unit'] in data for x in seq)
        rows=[data[x['unit']] for x in seq]
        assert len({x['unit'] for x in seq})==len(rows)
        if stage=='two':continue
        for arm in (list('ABCDEF') if stage=='one' else list('ACE')):
            q=[x for x in rows if x['arm']==arm]
            panels[stage+'_'+arm]=q
            for enc in sorted({x['enc'] for x in q}):panels[stage+'_'+arm+'_'+enc]=[x for x in q if x['enc']==enc]
    choices=load(read(Z/'two.json')['assignments'])
    pairs=[]
    for scheme in ('R','T'):panels['two_'+scheme]=[]
    for v in choices:
        row=dict(i=v['i'],group=v['group'],same=v['R']['env']==v['T']['env'])
        for k in ('R','T'):
            u=v[k]['env'];duo=[]
            for trial in (0,1):
                t=task('two',v['i'],u,'E',268+v['i'],trial=trial)
                duo.append(data[t['unit']])
            assert duo[0]['h']==duo[1]['h'] and duo[0]['search']==duo[1]['search'] and duo[0]['battle']!=duo[1]['battle']
            panels['two_'+k].extend(duo)
            row[k]=entry(duo)
        assert row['R']['h']==row['T']['h']
        if row['same']:assert row['R']==row['T']
        pairs.append(row)
    for k in ('R','T'):
        p=panels['two_'+k]
        for boss in BOSSES:panels['two_'+k+'_'+boss]=[r for r in p if r['enc']==boss]
    assert len(pairs)==goal['pairs']==len({p['R']['h'] for p in pairs})
    return panels,pairs
def entry(rs):
    a,b=rs;ok=[r for r in rs if r['status']=='FULL']
    y=sum(r['win'] for r in ok);m=len(ok);ready=m==2
    kind=['LL','mixed','WW'][y] if ready else 'unknown'
    available=all(r['C']>0 for r in ok);hit=int(kind=='mixed' and available)
    return dict(units=[r['unit'] for r in rs],env=a['env'],boss=a['enc'],side=a['side'],h=a['h'],kind=kind,
        hit=hit,possible=int(hit or (not ready and available)),possible_LL=int(y==0),winner=int(y>0),
        hand_same=int(a['hand']==b['hand']) if ready else None,tape_same=int(a['tape']==b['tape']) if ready else None,
        hp_diff=abs(a['hp']-b['hp']) if kind=='WW' else None,hp=[r.get('hp') for r in rs],
        potions=[r.get('potions') for r in rs],revive=[[r.get('fairy'),r.get('lizard')] for r in rs],
        wins=y,wonC=sum(r['win'] and r['C']>0 for r in ok),C=[r.get('C') for r in rs],full=m,
        cpu=sum(r['paid'] for r in rs),native=sum(r['native_cpu'] for r in rs))
def interval(d,seed):
    if not d:return None,None
    g=np.random.default_rng(seed);z=np.array(d,dtype=float)
    means=np.concatenate([z[g.integers(len(z),size=(250,len(z)))].mean(1) for _ in range(40)])
    return np.quantile(means,[.025,.975]).tolist()
def contrast(rows,label,seed):
    d=[];lo=[];hi=[];x=y=0
    for v in rows:
        t,r=v['T'],v['R']
        z=t['hit']-r['hit'];d.append(z)
        x+=z>0;y+=z<0
        lo.append(0 if v['same'] else t['hit']-r['possible'])
        hi.append(0 if v['same'] else t['possible']-r['hit'])
    n=len(rows);left,right=interval([1000*z for z in d],seed)
    return dict(sample=label,n=n,T_only=x,R_only=y,T=sum(v['T']['hit'] for v in rows),R=sum(v['R']['hit'] for v in rows),
          changed=sum(not v['same'] for v in rows),delta=ratio(sum(d)*1000,n),ci_low=left,ci_high=right,
          worst=ratio(sum(lo)*1000,n),best=ratio(sum(hi)*1000,n),seed=seed)
def totals(pairs,k):
    seq=[p[k] for p in pairs];n=len(seq);s=Counter(x['kind'] for x in seq)
    hit=sum(x['hit'] for x in seq);cost=sum(x['cpu'] for x in seq);raw=sum(x['native'] for x in seq)
    ww=[x for x in seq if x['kind']=='WW']
    return dict(arm=k,n=n,full_pairs=n-s['unknown'],LL=s['LL'],mixed=s['mixed'],WW=s['WW'],unknown=s['unknown'],
        LL_rate=ratio(s['LL'],n),LL_max=ratio(sum(x['possible_LL'] for x in seq),n),WW_rate=ratio(s['WW'],n),
        hit=hit,per1000=ratio(1000*hit,n),winner=sum(x['winner'] for x in seq),wins=sum(x['wins'] for x in seq),
        winC1000=ratio(1000*sum(x['wonC'] for x in seq),2*n),same_hand=avg(seq,'hand_same'),same_tape=avg(seq,'tape_same'),
        WW_gap=avg(ww,'hp_diff'),WW_potions=sum(sum(x['potions']) for x in ww),
        WW_revives=sum(sum(sum(r) for r in x['revive']) for x in ww),
        native=raw,cpu=cost,hit_hr=ratio(hit*3600,cost),native_hr=ratio(hit*3600,raw))
