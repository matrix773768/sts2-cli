"""Release review-sized tables only. Never export a coaching view to the public policy."""
from domain6 import *
from collections import Counter,defaultdict
from statistics import fmean
from itertools import combinations,product,zip_longest
from random import Random
import csv,gzip,io,json,math
from pathlib import Path
from functools import lru_cache

OUT=HERE/'results'
DES=JOB/'design'
BOSSES=('AEONGLASS_BOSS','QUEEN_BOSS','TEST_SUBJECT_BOSS')
STD=JOB/'samples'

def dump(name,data):
    p=OUT/name
    if name.endswith('.csv'):
        handle=io.StringIO(newline='')
        data=list(data)
        w=csv.DictWriter(handle,fieldnames=list(dict.fromkeys(k for x in data for k in x)),lineterminator='\n')
        w.writeheader()
        for t in data:
            w.writerow({k:(json.dumps(x,separators=(',',':'),ensure_ascii=False) if isinstance(x,(list,dict,tuple))
                else round(x,9) if isinstance(x,float) else x) for k,x in t.items()})
        raw=handle.getvalue().encode()
    else:
        raw=orjson.dumps(data,option=orjson.OPT_SORT_KEYS)
        if name.endswith('.gz'):
            raw=gzip.compress(raw,compresslevel=6,mtime=0)
    if p.exists():
        assert p.read_bytes()==raw,name
        return
    p.parent.mkdir(parents=True,exist_ok=True)
    temp=p.with_suffix('.stage'+str(time.time_ns()))
    with temp.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    temp.rename(p)

def codes(seq):
    return ''.join(str(i) for i in seq)

def deck(u,q):
    return u['start']['deck']+[u['menus'][j]['options'][i]['stored'] for j,i in enumerate(q) if i!=3]

def name(c):
    if c is None:
        return 'skip'
    return c['kind']+'+'*c['level']+''.join(f'/{k}({v})' for k,v in c['enchantments'])

def names(u,q):
    return [name(u['menus'][j]['options'][i]['stored']) for j,i in enumerate(q)]

@lru_cache(None)
def problem(s):
    return read(DES/f'checked/{s}.json.gz')['problem']

@lru_cache(None)
def record(s,seq,tag):
    return read(STD/tag/str(s)/(seq+'.json.receipt'))

def sample(s,q,tag):
    return record(s,codes(q),tag)['labels']

def signals(rows):
    wins=sum(x['win'] for x in rows)
    cpu=sum(x['play_cpu']+x['proof_cpu'] for x in rows)
    return dict(wins=wins,n=len(rows),p=wins/len(rows),hp=fmean(x['paid'] for x in rows),cpu=cpu)

def fold(measures):
    return {e:[v for v in measures if v['enemy']==e] for e in BOSSES}

def inv(u,q):
    return sig(deck(u,q))

def register():
    roles=read(DES/'ready.json')['eligible']
    entries=[]
    problems=[]
    meta=[]
    for role,seeds in read(DES/'worlds.json')['roles'].items():
        for s in seeds:
            rec=read(DES/f'pool/{s}.json.gz')
            reasons=Counter(t[1] for t in rec['skipped'])
            m=dict(seed=s,role=role,eligible=int(s in roles[role]),reasons=reasons)
            meta.append(m)
            if s not in roles[role]:
                continue
            u=problem(s)
            full=[list(q) for q in product(range(4),repeat=4)]
            m.update(attempt=u['attempt'],fingerprint=sig(u),source=u['ref']['sha256'],base=sig(u['start']),
                menu_steps=[r['step'] for r in u['menus']],n_cards=len(u['start']['deck']),regression=u['regression'],
                legal=len(full),ordered=len({inv(u,q) for q in full}),multisets=len({sig(sorted(sig(c) for c in deck(u,q))) for q in full}))
            problems.append({k:v for k,v in u.items() if k!='tape'})
            for j,r in enumerate(u['menus']):
                for i,c in enumerate(r['options']):
                    entries.append(dict(seed=s,role=role,menu=j,floor=r['floor'],room=r['room'],action=i,
                        display=name(c['display']),stored=name(c['stored']),native=[name(t) for t in c['historical_add']],
                        instance=f'{s}/{j}/{i}' if i!=3 else None,was_picked=int(i==r['history']),verified=c['adjacent']))
    dump('problems.json.gz',problems)
    dump('allocation.csv',meta)
    dump('menus.csv',entries)
    cfg={p.stem:read(p) for p in [DES/'worlds.json',DES/'after-speed.json',DES/'sparse-rule.json',DES/'ready.json']}
    cfg.update(pilot=read(JOB/'pilot/passed.json'),build=read(JOB/'stage6a/backend.json'))
    dump('design.json.gz',cfg)

def learning():
    model=read(JOB/'models/frozen.json.gz')
    dense=read(JOB/'models/dense.json.gz')
    weights=dict(warm=read(JOB/'models/warm.json.gz'),frozen=model,dense=dense)
    dump('models.json.gz',weights)
    pairs=read(JOB/'models/pairs.json.gz')
    dump('pairs.json.gz',pairs)
    stats=[]
    for t in pairs['pairs']:
        for l in t['labels']:
            stats.append(dict(seed=t['seed'],role=t['role'],step=t['step'],prefix=codes(t['prefix']),
                picks=[t['options'][l['a']],t['options'][l['b']]],**l))
    dump('pairs.csv',stats)
    dump('development.csv',model['stats']['dev']+dense['dev'])
    dump('learning_curve.csv',model['stats']['curve'])
    dump('public.json.gz',dict(main=read(DES/'public.json.gz'),supplement=read(DES/'extra.json.gz')))
    orig=read(DES/'interaction.json.gz')
    new=read(JOB/'phase/interactions.json.gz')['pairs']
    dump('interactions.csv',orig['table'])
    dump('interaction_check.csv',[dict(**x,check=y['interaction'],paired_new=y['paired'],new_error=y['error'])
        for x,y in zip(orig['pairs'],new,strict=True)])

def contrast(a,b,d):
    by={s:v[a]-v[b] for s,v in d.items()}
    x=list(by.values())
    best=max(by,key=lambda s:abs(by[s]))
    avg=fmean(x)
    r=Random(6117)
    draws=sorted(fmean(r.choices(x,k=len(x))) for _ in range(10000))
    return dict(a=a,b=b,worlds=len(x),delta=avg,lo=draws[249],hi=draws[9749],
        plus=sum(v>0 for v in x),minus=sum(v<0 for v in x),ties=x.count(0),
        max_world=best,max_value=by[best],without=fmean(v for s,v in by.items() if s!=best) if len(x)>1 else None,
        net_without_best=avg-max(x)/len(x))

def transfer():
    root=JOB/'transfer'
    records=[]
    for t in read(root/'complete.json')['records']:
        v=read(open_pin(t))
        v['summary']['end']['floor']=v['full']['world']['ov_end']['floor']
        records.append(v['summary'])
    dump('transfer.json.gz',dict(plan=read(DES/'transfer.json.gz'),runs=records))
    controls={r['seed']:r for r in records if r['arm']=='history'}
    natural=[]
    for r in records:
        s=r['seed']
        d=controls[s]
        marked=[t['mark'] for t in r['bouts']]
        def divergence(keys):
            for a,b in zip_longest(d['later'],r['later']):
                if a is None or b is None or any(a[k]!=b[k] for k in keys):
                    return (b or a)['step']
        natural.append(dict(seed=s,arm=r['arm'],step=r['step'],action=r['action'],change=int(r['action']!=d['action']),
            status=r['status'],first=marked[0]['won'] if marked else None,full=int(r['status']=='Victory'),
            enemy=marked[0]['enemy'] if marked else None,hp=marked[0]['hp'] if marked else None,
            progress=marked[0]['z'] if marked else None,entry_belt=r['bouts'][0]['entry']['potions'] if marked else None,
            last_hp=marked[1]['hp'] if len(marked)>1 else None,death_floor=r['end'].get('floor'),
            next_menu=divergence(['phase','menu']),next_map=divergence(['map','floor']),
            next_action=divergence(['action']),deviations=r['deviations'],cpu=r['cpu'],trace=r['tape']))
    dump('transfer.csv',natural)
    panel=read(root/'keys.json.gz')['panel']
    group=defaultdict(list)
    for ref in read(root/'sensitivity.json.gz')['records']:
        r=read(open_pin(ref))
        group[r['origin']['sha256']].append(r)
    out=[]
    for t in panel:
        z=group[t['source']['sha256']]
        assert len(z)==16
        out.append(dict(seed=t['seed'],arm=t['arm'],n=len(z),entry=t['entry'],first=sum(r['bouts'][0]['mark']['won'] for r in z),
            wins=sum(r['win'] for r in z),z1=fmean(r['bouts'][0]['mark']['z'] for r in z),
            z12=fmean(r['bouts'][1]['mark']['z'] if len(r['bouts'])>1 else 0 for r in z)))
    dump('transfer_post.csv',out)

def evaluation():
    reg=read(DES/'submitted.json.gz')
    final=read(JOB/'phase/confirm.json.gz')
    assert final['dispatch']>=datetime.fromisoformat(reg['at']).timestamp()
    dump('submissions.json.gz',reg)
    tests=[]
    enemies=[]
    traj=[]
    searches=[]
    paired=defaultdict(dict)
    for x in reg['entries']:
        s=x['seed']
        u=problem(s)
        for name,q in x['picks'].items():
            obs=sample(s,q,'confirm')
            assert len(obs)==48
            y=signals(obs)
            d=fold(obs)
            e=[signals(v)['p'] for v in d.values()]
            paired[s][name]=y['p']
            tests.append(dict(seed=s,arm=name,indices=q,sequence=names(u,q),deck=inv(u,q),
                A=e[0],Q=e[1],T=e[2],weak=min(e),**y))
            for enemy,g in d.items():
                enemies.append(dict(seed=s,arm=name,enemy=enemy,**signals(g),z=fmean(t['z'] for t in g),
                    stages=Counter(str(t['stage']) for t in g),conditional_hp=fmean(t['paid'] for t in g if t['win']) if any(t['win'] for t in g) else None))
        for arm,t in x['arms'].items():
            records=t['records']
            eligible=[r for r in records if r['inside']]
            origin=records[0]['p']
            obs=sample(s,t['chosen'],'confirm')
            cum=0
            for i,r in enumerate(records):
                if r['inside']:
                    cum=max(cum,r['p'])
                traj.append(dict(seed=s,arm=arm,g=r['g'],index=i,seq=r['seq'],parent=r.get('parent'),
                    mode=r['mode'],calls=6*(i+1),eligible=r['inside'],p=r['p'],running=cum,elapsed=r['elapsed'],
                    probability=r.get('prob'),condition=r.get('conditioning'),space=r.get('space')))
            initial,top=t['init'],t['top']
            ca=signals(sample(s,initial,'challenge'))['cpu']
            cb=signals(sample(s,top,'challenge'))['cpu']
            independent=signals(obs)
            searches.append(dict(seed=s,arm=arm,initial=initial,top=top,submit=t['chosen'],
                reached=len(eligible),attempts=len(records),used=t['meter'],peak=cum,first=origin,
                best_cpu=next(r['elapsed'] for r in eligible if r['p']==cum),
                first_improvement=next((r['elapsed'] for r in eligible if r['p']>origin),None),
                challenge_ref=t['defender']['p'],challenge_new=t['challenger']['p'],
                change=int(t['chosen']!=initial),selected=t['discovery']['p'],confirm=independent['p'],
                gap=t['discovery']['p']-independent['p'],challenge_cpu=ca+(cb if top!=initial else 0),
                confirm_cpu=independent['cpu'],all_cpu=t['meter']+ca+(cb if top!=initial else 0)+independent['cpu']))
    dump('scores.csv',tests)
    dump('enemies.csv',enemies)
    dump('search.csv',searches)
    dump('trajectory.csv',traj)
    totals=[]
    for arm in sorted(next(iter(paired.values()))):
        z=[r for r in tests if r['arm']==arm]
        costs=[r for r in searches if r['arm']==arm]
        totals.append(dict(arm=arm,worlds=len(z),wins=sum(r['wins'] for r in z),n=sum(r['n'] for r in z),
            **{k:fmean(r[k] for r in z) for k in ['p','A','Q','T','weak','hp']},
            search_cpu=sum(r['used'] for r in costs),confirm_cpu=sum(r['cpu'] for r in z),
            positive=sum(r['p']>0 for r in z),changed=sum(r['change'] for r in costs)))
    dump('summary.csv',totals)
    tasks=[('Q','V'),('Q','rule'),('Q','history'),('V','rule'),('Q','Qcold'),('Qr','Q'),
           ('Qr','V'),('V','V0'),('V','resource'),('M','E'),('M','R'),('E','R')]
    tasks.extend((a,b) for a in ['R','E','M'] for b in ['history','rule','Q'])
    dump('contrasts.csv',[contrast(a,b,paired) for a,b in tasks])

def evidence(extra=False):
    prefix='shadow_' if extra else ''
    outcomes=[]
    table=[]
    artifacts=[]
    refs=[]
    keys={'engine':{},'actor':{}}
    for split in (('shadow',) if extra else ('training','selection','held')):
        root=JOB/f'audit/{split}.json.gz'
        src=read(root)
        artifacts.append(dict(group=split,ref=pin(root),**src['total']))
        for t in src['records']:
            s,q,tag=t['seed'],t['seq'],t['tag']
            u=problem(s)
            item=record(s,codes(q),tag)
            assert item['payload']==t['payload']
            z=item['labels']
            outcomes.append(dict(seed=s,seq=q,tag=tag,endpoint=inv(u,q),spec=item['spec'],
                rows=[{k:v[k] for k in ('actor','key','enemy','k','hp','paid','won','stage','z','end','trace','live')} for v in z]))
            for a in z:
                for kind,k in [('engine',a['key']),('actor',a['actor'])]:
                    ident=(s,tag,a['enemy'],a['k'])
                    assert keys[kind].setdefault(k,ident)==ident
            refs.append(t)
            table.append(dict(seed=s,role=u['role'],tag=tag,seq=q,deck=inv(u,q),**signals(z),
                proof_cpu=sum(v['proof_cpu'] for v in z),bytes=t['payload']['bytes'],wall=sum(v['wall'] for v in z),
                first=sig(u['start']),payload=t['payload']['sha256'],receipt=t['receipt']['sha256']))
    assert len(table)==len(set((r['seed'],r['tag'],codes(r['seq'])) for r in table))
    dump(prefix+'outcomes.json.gz',outcomes)
    dump(prefix+'audit.json.gz',dict(groups=artifacts,records=refs))
    dump(prefix+'endpoints.csv',table)
    dump(prefix+'volume.csv',[dict(tag=t,worlds=len({r['seed'] for r in group}),endpoints=len(group),
        decks=len({(r['seed'],r['deck']) for r in group}),fights=sum(r['n'] for r in group),wins=sum(r['wins'] for r in group),
        cpu=sum(r['cpu'] for r in group),proof_cpu=sum(r['proof_cpu'] for r in group),bytes=sum(r['bytes'] for r in group))
        for t in sorted({r['tag'] for r in table}) for group in [[r for r in table if r['tag']==t]]])

def retention():
    root=JOB/'retention'
    plan=read(DES/'retention.json.gz')
    prior=read(DES/'old-tables.json.gz')
    # The early census includes assignment zeros at missing entrances.
    # Only measured cold/selected pairs have a strength contrast.
    prior['contrasts']=[r for r in prior['contrasts'] if r['case']!='unreached']
    assert len(prior['contrasts'])==79
    dump('old_pairs.csv',prior['contrasts'])
    dump('retention.json.gz',dict(prior=prior,plan=plan))
    case=[]
    for k in [16,48]:
        stage=read(root/f'case{k}.json.gz')
        for v in plan['case']:
            key=v['source']['key']
            score=stage['scores'][key]
            z=score['chain']
            assert all(score[mode]['n']==k for mode in score)
            case.append(dict(key=key,n=k,source=v['source']['ref']['sha256'],entry=v['before'],known=v['known'],
                A=score['single0']['wins'],Q=score['single1']['wins'],T=score['single2']['wins'],
                first=z['first'],wins=z['wins'],z1=z['z1'],z12=z['z12'],cpu=sum(r['cpu'] for r in score.values())))
    dump('case.csv',case)
    hist=read(root/'comparison.json.gz')['rounds']
    out=[]
    scores=defaultdict(dict)
    for k,p in hist[-1].items():
        name,arm=k.rsplit('-',1)
        cand=p[0]
        prev=next(t for t in hist[1][k] if t['key']==cand['key'])
        s=plan['groups'][name]['seed']
        out.append(dict(seed=s,name=name,arm=arm,selected=cand['key'],screen=prev['wins'],
            first=cand['first'],n=cand['n'],wins=cand['wins'],z12=cand['z12'],
            stable=int(prev['wins']>=1 and cand['wins']>=5),cost=sum(t['cpu'] for v in hist for t in v[k])))
        scores[s][arm]=cand
    dump('retention_rounds.json.gz',hist)
    dump('protect.csv',out)
    dump('protect_contrasts.csv',[dict(metric=metric,**contrast('protect','blind',
        {s:{a:v[metric]/den for a,v in r.items()} for s,r in scores.items()})) for metric,den in [('wins',48),('first',48),('z12',1)]])

if __name__=='__main__':
    for key in sys.argv[1:]:
        gate(100000000,False)
        dict(initial=register,learn=learning,transfer=transfer,held=evaluation,proof=evidence,shadow=lambda:evidence(True),retention=retention)[key]()
        print('export',key,flush=True)
