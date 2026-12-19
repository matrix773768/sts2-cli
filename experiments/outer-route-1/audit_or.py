"""Second native tape pass and actor-independent checks. No action search or dispatch."""
from fit_or import Observe,measure,load_v,evaluate
from base_or import *
from od_extract import W_HASH,boss_forms,summarize_entry
from route_ref import frontier
from collections import defaultdict,Counter
from itertools import combinations
from functools import lru_cache
import re
def inspect(a,s,k):
    w=a['world'];pr=a['proof'];b=pr['boundary']
    assert a['seed']==w['world']==s and k==a['arm']
    assert w['status']==a['status'] in ('Death','Boss2Clear')
    assert a['verified'] and a['verification']=='FULL' and pr['actual'] and pr['outside']
    assert b['death']==(w['status']=='Death') and b['end']==w['ov_end']
    assert b['steps']==w['steps']==len(w['tape'])==a['result']['steps']
    assert b['milestones']==w['act2_milestones']
    assert a['result']['arm']=='B2-NBC' and not a['result']['invalid']
    assert a['variant']==['Official','off','W'] and a['network']==W_HASH
    for t in 'bc':
        assert pr['counts'].get(t+'_submitted',0)==pr['counts'].get(t+'_passed',0)
    for name in a['lanes']:
        label,act,room,_=name.split('/')
        assert (label not in ('B40','JB'))==(act=='2' and room in ('Elite','Boss'))
    for t,who,limit,count in w['hard']:assert who==26121911 and limit==96 and count<=96
    for f,entry in zip(w['settled'],w['ov_fights'],strict=True):
        assert f['entry_step']==entry['step'] and f['enc']==entry['enc']
        for i,n,_ in f['actions']:assert w['tape'][i]==n
    for x in w['rows']:
        assert w['tape'][x['step']]==x['action']!=x['mask']
        assert x['ov_pre']['ascension']==10
    assert sorted([j for f in w['settled'] for j,n,_ in f['actions']]+[r['step'] for r in w['rows']])==list(range(w['steps']))
def rest_data(r,meta):
    p=r['ov_pre'];menu=r['menu'];o=r['offers']['rest']
    eligible={i:o[int(re.search('idx: ([0-9]+)',v).group(1))] for i,v in enumerate(menu)
              if v.startswith('RestOption') and i!=r['mask']}
    choice=eligible[r['action']]
    extra=[v.split()[0] for i,v in enumerate(menu) if i not in eligible and i!=r['mask']]
    heal='Rest' in eligible.values()
    smith='Smith { enabled: true }' in eligible.values()
    standard=heal and smith and len(eligible)==2
    hooks=bool({'DreamCatcher','TinyMailbox'}.intersection(x[0] for x in p['relics']))
    category=('other_option' if not standard and heal and smith else 'no_smith' if not smith else 'no_heal' if not heal else
              'hook' if hooks else 'basic' if not extra else 'discard' if set(extra)=={'DiscardPotion'} else 'other_extra')
    hp=p['hp'];cap=p['max'];short=cap-hp
    post=r['ov_post']['hp']
    actual=post-hp if choice=='Rest' else 0
    raw=cap*30//100+15*sum(tag=='RegalPillow' and active for tag,n,active in p['native_counters'])
    ok=choice!='Rest' or min(raw,short)==actual
    return dict(act=p['act'],fl=p['floor'],step=r['step'],eligible=list(eligible.values()),extra=extra,
                category=category,both=int(heal and smith),choice=choice.split()[0],missing=short,hp=hp,cap=cap,
                actual=actual,overflow=(raw-actual if ok else None) if choice=='Rest' else 0,base=eligible.get(r['ov']['base']),
                mode=meta['reason'] if meta else r['ov'].get('reason','legacy'),hooks=hooks)
def check_decisions(a):
    w=a['world'];k=a['arm']
    requests={r['step']:(r,v) for r,v in zip(a['model_requests'],a['query'],strict=True)}
    assert len(requests)==len(a['query'])
    camps=[];moves=[];changes=[];gaps=[];switches=Counter()
    for x in w['rows']:
        p=x['ov_pre'];t=x['step'];kind=x['ov']['kind']
        n=x['action'];base=x['ov']['base'];menu=x['menu'];a_act=p['act']
        selected=menu[n]
        meta=None
        if k!='L' and kind in ('route','rest'):
            meta,q=requests.pop(t)
            assert q['step']==t and q['public']==sig(p) and q['nodes']==sig(w['maps'][x['pre']['map']])
            assert meta['base']==base and meta['choice']==n and meta['kind']==kind
            opts=x['ov']['candidates'];ids=[v['id'] for v in opts]
            assert n in ids and base in ids and all(v['action']==menu[v['id']] for v in opts)
            if meta['reason']=='planned':
                scores=meta['scores']
                winners=[i for i,v in zip(ids,scores,strict=True) if v==max(scores)]
                assert n==(base if base in winners else winners[0])
                assert (k.startswith('V'))==('relative' in meta)
                if k.startswith('V'):
                    assert len(meta['relative'])==7
                    assert all(.7<=z[0]<=1.4 and z[2]>0 for z in meta['relative'].values())
            elif meta['reason']=='matched':
                assert k in ('C','G') and kind=='rest' and len(opts)==2
                assert ids==[i for i in range(len(menu)) if i!=x['mask']]
                target=p['hp']/p['max']<(.76 if a_act==1 else .75)
                pref=[v['id'] for v in opts if (v['projection']['hp']>p['hp'])==target]
                assert n==(pref[0] if len(pref)==1 else base)
            else:assert n==base
            if n!=base:changes.append([a_act,t,kind,p['floor'],base,n,sig(p)])
            switches[f"{a_act}/{kind}/{meta['reason']}"]+=1
        else:assert n==base
        if selected.startswith('RestOption'):
            camps.append(rest_data(x,meta))
        if not selected.startswith('Move '):continue
        mp=w['maps'][x['pre']['map']]
        nodes={i:(room,ch) for i,(_,room,ch) in enumerate(mp)}
        targets=p['moves']
        chosen,=[i for i in targets if mp[i][0]==x['ov_post']['pos']]
        assert chosen in targets
        fs=frontier(nodes,targets)
        def ceiling(c,opts):
            return max((e for j in opts for e,b in fs[j] if b>=c),default=None)
        emax=ceiling(0,targets);own=ceiling(0,[chosen])
        moves.append(dict(act=a_act,step=t,y=mp[chosen][0][1],picked=chosen,room=nodes[chosen][0],
            options=len(targets),loss=emax-own,immediate=int(any(nodes[i][0]=='Elite' for i in targets)),
            forks=int(len(targets)>1),changed=int(n!=base),peak=emax,at2=ceiling(2,targets),at3=ceiling(3,targets),
            frontier=sorted({pair for v in fs.values() for pair in v},reverse=True)))
    assert not requests
    return camps,moves,changes,dict(switches)
def firstdiff(left,right):
    l=left['world'];r=right['world']
    if l['tape']==r['tape']:
        assert l['status']==r['status']
        return None
    t=next(i for i,(a,b) in enumerate(zip(l['tape'],r['tape'])) if a!=b)
    x,y=[next(v for v in z['rows'] if v['step']==t) for z in (l,r)]
    assert x['ov_pre']==y['ov_pre'] and x['menu']==y['menu'] and x['ov']['base']==y['ov']['base']
    p=x['ov_pre']
    return dict(step=t,act=p['act'],floor=p['floor'],public=sig(p),kind='route' if x['menu'][x['action']].startswith('Move') else 'rest',
                a=x['action'],b=y['action'],base=x['ov']['base'])
def summarize(a,raw,forms,model):
    w=a['world'];s=a['seed'];k=a['arm']
    camps,moves,changes,modes=check_decisions(a)
    assert [(m['act'],m['step'],m['room'],m['picked']) for m in moves]==[(u['act'],u['i'],u['room'],u['node']) for u in raw['rooms']]
    records,unmatched=measure(raw)
    by_act={f['boss']:f for f in w['settled'] if f['room']=='Boss'}
    entries={}
    req=[]
    for m in w['od_entries']:
        act=m['act']
        z=summarize_entry(w,m,by_act,forms)
        z.update(relic=len(m['relics']),up=sum(c['level']>0 for uid,c in m['deck']),deck=len(m['deck']),
                 smith=sum(r['act']==act and r['choice']=='Smith' for r in camps),
                 cumulative=sum(r['act']<=act and r['choice']=='Smith' for r in camps),
                 boundary=sig(m),tape=sig(w['tape'][:m['step']+1]),index=len(entries))
        assert str(act) not in entries
        entries[str(act)]=z
        p=dict(m,deck=[x[1] for x in m['deck']],native_counters=m['counts'],potion_slots=m['slots'],region=w['ov_end']['region'])
        public=model.public8(p,'N')
        assert public['hp']==public['cap'] and all(n=='FairyInABottle' for i,n in public['fairy'])
        req.append((z,public,m['boss']))
    assert all(str(t) in entries for t in by_act)
    assert all(bool(w['act2_milestones']['boss'+str(i)])==bool(entries.get(str(i),{}).get('win')) for i in (1,2))
    assert bool(w['act2_milestones']['boss2'])==(a['status']=='Boss2Clear')
    stats=[]
    for u in raw['rooms']:
        stats.append([u['act'],u['fl'],u['room'],u['pre'][0],u['end'][0],u.get('dead',False)])
    for f,z in zip(raw['fights'],w['settled'],strict=True):
        f.pop('state')
        assert f['post'][0]==z['hp'] and f['before'][0]==z['entry']
        f['spent']=z['potions']
    shops=[];smith=[];events=Counter();used=Counter()
    for r in w['rows']:
        pre=r['ov_pre'];post=r['ov_post'];act=pre['act']
        verb=r['menu'][r['action']].split()[0]
        if verb.startswith('Shop'):shops.append([act,pre['floor'],verb,pre['gold']-post['gold']])
        if verb=='SmithCard':smith.append([act,pre['floor'],sum(i['level']>0 for i in post['deck'])-sum(i['level']>0 for i in pre['deck'])])
        if verb=='EventChoice':events[(act,pre['floor'])]+=1
        if verb=='UsePotionOutOfCombat':used[str(act)]+=1
    return dict(seed=s,arm=k,status=a['status'],signature=a['signature'],region=raw['end_region'],boss=entries,
                camps=camps,moves=moves,changes=changes,modes=modes,shops=shops,smith=smith,
                rooms=stats,fights=raw['fights'],records=records,extra=unmatched,events=list(events),uses=dict(used),
                controls=a['model_requests'],checks=a['proof']['counts'],steps=w['steps'],hard=len(w['hard']),
                cpu=a['cpu'],decision=a['od_ns']),req
def block(src,reader,model,role):
    forms=boss_forms()
    results=[];diffs=[];batch=[]
    byseed=defaultdict(dict)
    for s,k,h,n,*rest in load(src)['rows']:
        f=U/role/f'{s}-{k}.gz'
        assert digest(f)==h and f.stat().st_size==n
        a=load(f)
        inspect(a,s,k)
        y,asks=summarize(a,reader.get(a),forms,model[0])
        batch+=asks
        results.append(y)
        assert k not in byseed[s]
        byseed[s][k]=dict(world={t:a['world'][t] for t in ['rows','status','tape']})
    for s,allarms in byseed.items():
        assert len(allarms)==9
        for k,l in combinations(ARMS,2):
            d=firstdiff(allarms[k],allarms[l])
            if d:diffs.append(dict(seed=s,left=k,right=l,**d))
    if batch:
        estimates=evaluate(*model,[(state,e) for _,state,e in batch])
        for v,(z,_,_) in zip(estimates,batch,strict=True):
            z.update(risk=float(v.mean()),risk3=v.tolist())
    return dict(block=digest(src),results=results,first=diffs)
def main():
    role=sys.argv[1]
    assert role in ('confirm','measure')
    with lock('readback'),Observe() as observer:
        models=load_v()
        for src in sorted((U/'blocks'/role).glob('*.json')):
            dest=U/('audit-'+role)/(src.stem+'.gz')
            if dest.exists():
                assert load(dest)['block']==digest(src)
                continue
            if remaining()<360:break
            tick=time.time()
            data=block(src,observer,models,role)
            save(dest,data)
            print('verified',src.name,len(data['results']),round(time.time()-tick,1),round(elapsed(),1),flush=True)
if __name__=='__main__':main()
