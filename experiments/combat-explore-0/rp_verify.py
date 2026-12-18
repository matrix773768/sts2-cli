"""Independent in-place readback. No use of the production samplers, tables, summary or scoring code."""
from explore import *
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
import gc
def rows(name):
    with (OUT/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def load(ref):
    return orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))
def setup():gc.disable()
def history(ref):
    ev=load(ref);old=load(ev['decisions']);raw=load(old['raw'])
    total=Counter();cards=Counter();members=[]
    for s,x in raw['families'].items():
        for f in x['battles']:
            j=str(f['j']);t=old['rows'][j];evs=ev['events'][j]
            assert [y['raw'] for y in t]==x['tape'][f['start']:f['end']+1]
            total.update({'steps':len(t),'C':len(f['cs']),f['g']:1});members.append((int(s),int(j)))
            first={};legal=set();manual=set();hand=set()
            for y in t:
                power={i:c[0] for i,c in enumerate(y['hand']) if c[2]=='Power'}
                hand.update(power.values())
                for a,i in y['cards']:
                    if i not in power:continue
                    k=power[i];legal.add(k)
                    if a==y['raw']:manual.add(k);first.setdefault(k,y['i'])
            channels={'carry':{k for k,lv,ty in f['deck'] if ty=='Power'},'hand':hand,'legal':legal,'manual':manual,
                      'post_C':{k for k,v in first.items() if v<=f['cs'][-1][0]}}
            starts={z.split(':')[1] for i,es in evs for z in es if z.startswith('play:') and z.endswith(':0')}
            assert manual<=starts
            for col,names in channels.items():
                for k in names:cards[k,col]+=1
                total[col]+=bool(names)
    return total,cards,members
def panel(ref):
    d0=load(ref);space=load(d0['world']);e=load(space['entry'])
    info=Counter();cards=Counter();j=e['j'];data={}
    for n,a in space['a'].items():
        role='P0' if n=='P0' else 'W'
        w=a['world'];v=w['settled'][0];proof=a['proof'];rs=d0['rows'][n]
        assert a['certified'] and proof['status']=='verified' and a['info']['invalid']==0
        assert proof['actions']==[z[2] for z in v['actions']]
        assert all(proof[k]==v[k] for k in ('cs','entry','potions','hp','after','win'))
        assert all(lhs[1]==rhs['raw'] and lhs[2]==rhs['name'] for lhs,rhs in zip(v['actions'],rs,strict=True))
        assert w['audit_root_public']['board']==e['opening']
        if role=='P0':
            info['matching_original']+=int([q[1:] for q in v['actions']]==e['actual']['actions'] and v['hp']==e['actual']['hp'])
        else:assert a['tensor']==WEIGHT['hash']
        info['full']+=1;info['nested']+=a['conditional']['submitted']
        info[role+'_steps']+=len(rs);info[role+'_C']+=len(v['cs']);info[role+'_b']+=len(a['info']['b_receipts'])
        info[role+'_applied']+=a['info']['b_overrides']
        info[role+'_search']+=len(w['search_log'])
        starts={};played=set();any_legal=set()
        for i,x in enumerate(rs):
            for raw,slot in x['cards']:
                k,lv,ty,_=x['hand'][slot]
                if ty=='Power':
                    any_legal.add(k)
                    if x['raw']==raw:played.add(k);starts.setdefault(k,i)
        for k in any_legal:
            cards[role,k,'legal']+=1
            cards[role,k,'manual']+=int(k in played)
            cards[role,k,'post_C']+=int(k in played and bool(v['cs']) and v['cs'][-1][0]>=starts[k])
        bs={b['step']:b for b in a['info']['b_receipts']}
        for q in w['search_log']:
            t=q['step'];x=rs[t];options=q['options'];scores=q.get('scores')
            info['bound_paths']+=len(x['paths']);assert None not in x['paths']
            final=q.get('chosen',q.get('chance_override'))
            if t in bs:
                b=bs[t];estimate=b['quote']
                assert b['applied']==(estimate!=None and scores[b['chosen']]-estimate>1)
            if final!=None:
                p=options[final]['actions'];assert p==w['tape'][t:t+len(p)]
            live={i for i,o in enumerate(options) if not o['end'].get('terminal') or o['end']['hp']>0}
            if not live:live=set(range(len(options)))
            if scores:
                top=max(sorted(live),key=lambda i:scores[i])
                assert top==(bs[t]['chosen'] if t in bs else q.get('chosen',q.get('score_only')))
            labels={tuple(x['hand'][h][:3]) for _,h in x['cards']}
            for k,l,ty in labels:
                if ty!='Power' and k not in ('BattleTrance','PommelStrike','Offering','ShrugItOff','BurningPact','Finesse','MasterOfStrategy'):continue
                used={i for i,path in enumerate(x['paths']) if any(z[1:]==[k,l,ty] for z in path)}
                dual=bool(scores and live&used and live-used)
                for kind in ('power' if ty=='Power' else 'draw',k):
                    info[role+'_'+kind+'_roots']+=1
                    info[role+'_'+kind+'_bar_no_menu']+=int(bool(used) and min(used)>=len(options))
                    info[role+'_'+kind+'_dual']+=int(dual)
                    info[role+'_'+kind+'_decided']+=int(dual and final!=None)
                    info[role+'_'+kind+'_choose']+=int(dual and final in used)
    return info,cards,j
def paired():
    totals={};allkeys=set();case={(x['panel'],x['id'],int(x['i'])):x for x in rows('keys')}
    roots={(v['panel'],v['id']):v for v in rows('roots')};contr=rows('contrasts')
    seeds=set();results={};intervals={}
    for name in ('pilot','main','extra','confirm'):
        idx=read(Z/name/'forks.json');keys=read(open_pin(idx['keys']));lock=read(open_pin(keys['plan']))
        count=Counter();groups=defaultdict(list)
        for ref,r in zip(idx['refs'],lock['roots'],strict=True):
            o=load(ref);k=r['id'];assert o['certified'] and r==o['r']
            if name!='confirm':assert r['seed'] not in seeds;seeds.add(r['seed'])
            else:assert r['seed'] in seeds
            assert keys['keys'][k]==o['keys'] and len(o['results'])==len(o['keys'])
            vals=[]
            for i,batch in enumerate(o['results']):
                key=batch['key'];assert key not in allkeys and key==keys['keys'][k][i];allkeys.add(key)
                y=[]
                for arm in ('current','alternative'):
                    a=batch['runs'][arm];f=a['settlement'];seq=r[arm]
                    assert a['version']==W and a['verified'] and len(a['proof'])==64 and a['key']==key
                    assert [z[1] for z in f['actions']]==a['tape'] and a['tape'][:len(seq)]==seq
                    assert f['win']==(a['status']=='BattleVictory') and a['status'] in ('BattleVictory','Death')
                    y.append(f['hp'] if f['win'] else 0)
                    assert y[-1]==a['Y'];count['full']+=1
                    if not a['search']:
                        count['no_next_search']+=1
                        count['settled_at_window']+=len(seq)==len(a['tape'])
                        if len(seq)<len(a['tape']):count['automatic_tail']+=1
                    if r['window']=='first':
                        assert len(seq)==1 and (len(a['tape'])==1 or a['search'][0]['step']==1)
                        count['one_action']+=1
                    for v in a['B']:
                        for z in v['samples']:
                            assert key!=z['key']
                            if 'failure' in z:count['inner_failure']+=1
                            else:assert z['verified'];count['nested']+=1
                vals.append(y[1]-y[0])
                if name!='pilot':
                    row=case[name,k,i];assert int(row['diff'])==vals[-1] and int(row['a_Y'])==y[1] and int(row['c_Y'])==y[0]
            if name=='pilot':continue
            q=roots[name,k];assert float(q['delta'])==mean(vals)
            results[name,k]=(r,mean(vals))
            groups[q['stratum'],q['direction']].append(vals)
        for (label,direction),v in groups.items():
            line,=[q for q in contr if q['panel']==name and q['slice']=='all' and q['stratum']==label and q['direction']==direction]
            assert int(line['roots'])==len(v) and abs(float(line['delta'])-mean(map(mean,v)))<1e-10
            # Vary paired keys only, conditional on this fixed set of already selected roots.
            m=np.asarray(v);rng=np.random.default_rng(61509)
            ids=rng.integers(m.shape[1],size=(5000,*m.shape))
            draws=m[np.arange(len(m))[None,:,None],ids].mean((1,2))
            intervals['/'.join((name,label,direction))]=np.quantile(draws,[.025,.975]).tolist()
        totals[name]=dict(count)
        for k in ('full','nested'):assert count[k]==read(OUT/'proof_counts.json')[name][k]
    eligible=[(v,r['rank'],k) for (name,k),(r,v) in results.items() if name=='main' and r['direction']=='forward' and r['group']!='control']
    best=sorted([r for r in eligible if r[0]>0],key=lambda x:(-x[0],x[1]))[:8]
    worst=sorted(r for r in eligible if r[0]<0)[:8]
    assert [k for v,h,k in best+worst]==[k for name,k in results if name=='confirm']
    return dict(keys=len(allkeys),ancestors_including_pilot=len(seeds),proofs=totals,fixed_roots_key_intervals=intervals)
def main():
    physical();safe(True)
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        hist=Counter();tot=Counter();seen={}
        for t,c,ids in pool.map(history,read(Z/'train/events.json')['refs']):
            hist.update(t);tot.update(c)
            for s,j in ids:assert j not in seen;seen[j]=s
        assert len(seen)==63096 and len(set(seen.values()))==38113 and hist['C']==246377
        print('history',hist,flush=True)
        live=Counter();panel_card=Counter();main_ids=[]
        for t,c,j in pool.map(panel,read(Z/'main/routes.json')['refs'],chunksize=4):
            live.update(t);panel_card.update(c);main_ids.append(j)
    assert main_ids==read(Z/'sampling.json')['phases']['main']
    assert len(set(seen[j] for j in main_ids+read(Z/'sampling.json')['phases']['pilot']))==1056
    for q in rows('coverage'):
        if q['type']!='Power' or q['room']!='*':continue
        n=q['policy'];k=q['id']
        for col in ('carry','hand','legal','manual','post_C') if n=='train' else ('legal','manual','post_C'):
            value=tot[k,col] if n=='train' else panel_card[n,k,col]
            assert int(q[col])==value,(k,n,col,q[col],value)
    for r in rows('opportunities'):
        if r['room']!='*' or not r['roots']:continue
        name=r['policy']+'_'+r['id']+'_'
        if name+'roots' not in live:continue
        for k in ('roots','bar_no_menu','dual','decided','choose'):assert live[name+k]==int(r[k])
    summary={k:v for k,v in live.items() if not any(lbl in k for lbl in ('_roots','_choose','_bar_no_menu','_dual','_decided'))}
    print('panel',summary,flush=True)
    emit('recomputed.json',dict(history=hist,main=summary,paired=paired(),source=sha(Path(__file__))))
    print('verified',flush=True)
if __name__=='__main__':main()
