"""Equal-room estimates. One cluster per original start. Pair eligibility is contrast specific."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
from co import *
from inference1 import boot
import csv,io
from statistics import fmean
def csvout(name,rows):
    assert rows
    text=io.StringIO(newline='')
    w=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    raw=text.getvalue().encode()
    assert b'Users\\' not in raw
    f=L/name
    if f.exists():assert f.read_bytes()==raw
    else:
        f.parent.mkdir(parents=True,exist_ok=True)
        temp=f.with_suffix('.tmp-'+str(time.time_ns()))
        temp.write_bytes(raw);temp.rename(f)
from rp_arena_co import variants
from collections import defaultdict
def compact(r):
    base={k:r[k] for k in ('name hp win drinks C entry cpu full wall encode forward search first tape b B_used dead W F eligible switch resource_diff incomparable actor reordered topchange changed_logits logits transitions complete barriers early terminal trash focus enc').split()}
    for tag,ev in r['strict'].items():
        for k,v in zip(('','_post','_C'),ev,strict=True):base[tag+k]=v
    for k in ('exhaust','strength','self_loss','block','draw_energy','vulnerable','id'):
        for field in ('offered','tried'):base[field+'_'+k]=int(k in r[field])
        base['lost_'+k]=sum(k in x[3] for x in r['changed'])
        base['new_'+k]=sum(k in x[4] for x in r['changed'])
    base['lost_any']=sum(bool(x[3]) for x in r['changed'])
    base['new_any']=sum(bool(x[4]) for x in r['changed'])
    base['changed_kinds']=sum(bool(x[3] or x[4]) for x in r['changed'])
    base['reversals']=sum(isinstance(x[3],list) and x[3][0]<0 for x in r['changes'])
    base['corrections']=sum(isinstance(x[3],list) and x[3][0]>0 for x in r['changes'])
    return base
def name(tag,s):
    return tag if tag.startswith('W') or tag=='R96' else tag+'-'+str(s)
def diff(a,b):
    h=a['hp']-b['hp'];w=a['win']-b['win']
    assert all((q['hp']>0)==q['win'] for q in (a,b))
    return [h,w,int(w>0),int(w<0),h if a['hp']*b['hp'] else 0,h if w>0 else 0,h if w<0 else 0,
            int(a['win']*b['win']),int(a['dead']*b['dead']),int(a['tape']!=b['tape']),int(a['first']!=b['first']),
            *[a[k]-b[k] for k in ('drinks','cpu','full','transitions','block','exhaust','block_post','exhaust_post')]]
def contrast(db,pair,seeds,common=None):
    a,b=pair.split('-')
    obs=[];room=Counter();by=Counter();group=defaultdict(Counter);missing=[]
    keys='hp win rescue loss same_hp gain cost both_win both_dead tape first drinks cpu full transitions block exhaust block_post exhaust_post'.split()
    keys+=[f'{q}{i+1}' for i in range(len(seeds)) for q in ('hp','win')]
    for (s,r),row in sorted(db.items()):
        if common and len(row)!=common:continue
        tags=[(name(a,v),name(b,v)) for v in seeds]
        if any(v not in row for p in tags for v in p):missing.append([s,r]);continue
        values=[]
        for v,u in tags:
            q,t=row[v],row[u];y=diff(q,t);values.append(y)
            label='rescue' if y[1]>0 else 'loss' if y[1]<0 else 'both_win' if q['win'] else 'both_dead'
            by[label]+=1
            g=group[label];g.update(n=1,diff=y[0],switch=q['switch'],changed=int(y[9]),revised=int(q['switch']>0),
                   direct=q['corrections'],against=q['reversals'],different=q['incomparable'],lost=q['lost_any'],resource=q['resource_diff'])
        room[r]+=1
        obs.append((s,r,np.mean(values,0).tolist()+[z for x in values for z in x[:2]]))
    assert all(room[k] for k in TIERS)
    ids=set(s for s,r,x in obs)
    est=boot(obs,list(TIERS),ids,26121981)
    stats={r:{k:{j:float(v) for j,v in x.items()} for k,x in zip(keys,o,strict=True)} for r,o in est.items()}
    issue=dict(Counter(r for s,r in missing))
    return dict(n=len(obs),ancestors=len(ids),n_room=room,missing=issue,counts=by,subsets=dict(group),est=stats)
def aggregate(db,arms,seeds):
    base=[a for a in dict.fromkeys(n.split('-')[0] for n in arms)]
    rows=[]
    for tag in base:
        group=[name(tag,s) for s in seeds]
        for room in ['balanced',*TIERS]:
            table={r:[dict((k,fmean(arm[q][k] for q in group)) for k in arm[group[0]] if k not in ('name','enc','tape','first'))
                 for (_,j),arm in db.items() if r==j and all(q in arm for q in group)] for r in TIERS if room in (r,'balanced')}
            g=next(v[0] for v in table.values() if v)
            rows.append(dict(arm=tag,room=room,n=sum(len(x) for x in table.values()),
                **{k:fmean(fmean(a[k] for a in bucket) for bucket in table.values()) for k in g}))
    return rows
def solo():
    cfg=plan();p=Z/'confirm';raw=obj(p/'audit.json.gz');arms=variants('confirm')
    assert raw['source']==pin(p/'arena.json')
    ids=sorted({r['seed'] for r in raw['rows']});db={};rows=[];issues=[]
    for r in raw['rows']:
        s,g=ids.index(r['seed']),r['room'];assert (s,g) not in db
        d=db[s,g]={q['name']:compact(q) for q in r['answers']}
        assert len(d)==len(r['answers']) and set(d).isdisjoint(r['issues']) and set(d)|set(r['issues'])==set(arms)
        assert len({q['root'] for q in r['answers']})==1
        rows.extend(dict(id=s,room=g,**v) for v in d.values())
        issues.extend([s,g,k] for k in r['issues'])
    assert len(rows)==raw['n']
    rows.sort(key=lambda x:(x['id'],x['room'],x['name']))
    if (L/'anon.json.gz').is_file():assert obj(L/'anon.json.gz')==rows
    else:emit('anon.json.gz',rows)
    seeds=cfg['training_seed']
    contrasts=['ALL96-W96','ALL32-W96','R96-W96','L96-W96','RL96-W96','A96-W96','ALL96-A96','ALL96-RL96','RL96-L96']
    if 64 in cfg['extra']:contrasts+=['ALL32-W64']
    for k in cfg['extra']:
        contrasts+=[v+str(k)+'-'+w for v in ('ALL','A') for w in ('W96','W'+str(k))]
        contrasts+=['ALL%d-A%d'%(k,k),'W%d-W96'%k]
    if cfg['greedy']:contrasts+=['A0-W0','W0-W96','A0-W96']
    out={}
    for k in dict.fromkeys(contrasts):
        safe();out[k]=contrast(db,k,seeds)
    for k in contrasts[:2]:out['common_'+k]=contrast(db,k,seeds,len(arms))
    table=aggregate(db,arms,seeds)
    schedule=load(read(p/'arena.json')['panel'])['seq']
    assert [r['seed'] for r in raw['rows']]==[v['seed'] for v in schedule[:len(db)]]
    assert [r['room'] for r in raw['rows']]==[v['room'] for v in schedule[:len(db)]]
    # Missing-slot sensitivity, without opening any additional outcomes.
    bounds={}
    for tag in ('ALL96-W96','ALL32-W96'):
        estimate=out[tag]
        observed=sum(estimate['est'][g]['win']['mean']*estimate['n_room'][g] for g in TIERS)
        planned=2*cfg['h'];unknown=planned-estimate['n']
        bounds[tag]=dict(unknown=unknown,min_win=(observed-unknown)/planned,max_win=(observed+unknown)/planned)
    issued={s:i for i,s in enumerate(sorted(set(v['seed'] for v in schedule)))}
    csvout('dispatch.csv',[dict(index=i,ancestor=issued[v['seed']],room=v['room'],enc=v['enc'],
       completed=int(i<len(db)),anonymous_id=ids.index(v['seed']) if i<len(db) else '') for i,v in enumerate(schedule)])
    scope=dict(planned=cfg['h']*2,rostered=len(schedule),ran=len(db),complete=sum(len(v)==len(arms) for v in db.values()),
         missing_versions=len(issues),omitted_entries=len(schedule)-len(db),slots=cfg['h']*2*len(arms),bounds=bounds)
    if (L/'scope.json').is_file():assert read(L/'scope.json')==scope
    else:emit('scope.json',scope)
    csvout('cost_curve.csv',table)
    csvout('paired.csv',[dict(pair=k,room=r,n=t['n'] if r=='balanced' else t['n_room'][r],
       **{col+'_'+j:z for col,item in w.items() for j,z in item.items()}) for k,t in out.items() for r,w in t['est'].items()])
    return dict(seeds=seeds,versions=list(arms),rooms=Counter(g for s,g in db),ancestors=len(ids),pairs=out,unresolved=issues,
        entries=len(db),battles=len(rows),common=sum(len(v)==len(arms) for v in db.values()),bootstrap=26121981)
def transfer():
    p=Z/'whole'
    a=obj(p/'games-full.json.gz')
    assert a['source']==pin(p/'games.json')
    rows=[];groups=defaultdict(list);sets=defaultdict(list)
    for i,z in enumerate(sorted(a['rows'],key=lambda u:u['seed'])):
        assert len(z['rows'])==3 and len({r['reached'] for r in z['rows']})==1
        w=next(r for r in z['rows'] if r['name']=='W96')
        for r in z['rows']:
            assert r['seed']==z['seed']
            t=r['name'].split('-')[0]
            rows.append(dict(id=i,**{k:v for k,v in r.items() if k!='seed'}))
            groups[t].append(r);sets[t].append((r['clear'],w['clear']))
    for r in rows:
        if 'c_submitted' not in r:assert r['c_passed']==0 and not r.get('c_quotes')
    csvout('natural.csv',rows)
    return {t:dict(n=len(g),rescued=sum(a>b for a,b in sets[t]),lost=sum(a<b for a,b in sets[t]),
        **{k:sum(r.get(k,0) for r in g) for k in ('act1','reached','boss','clear','hp','drinks','potions','queries','policy','battles','b_submitted','c_submitted')})
        for t,g in groups.items()}
if __name__=='__main__':
    safe();x=solo();y=transfer() if plan()['j'] else {}
    emit('scores.json',dict(solo=x,whole=y))
    for tag in ['ALL96-W96','ALL32-W96']:print(tag,x['pairs'][tag]['est']['balanced']['hp'])
    print(y)
