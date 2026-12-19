"""Independent read-only check of completed native receipts. No actor, trainer or engine imports."""
from od_build import *
from od_run import load,ARMS
from deploy_check import choose
from collections import Counter
from itertools import combinations
import orjson,gzip,re,math
W_HASH='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
PAIRS=('ML','VL','NL','DL','SL','MV','MS','MN')
BPAIRS=('VL','ML','NL','DL','SL','MV')
DRAW={'PommelStrike','BattleTrance','Offering','ShrugItOff'}
def sig(x):return hashlib.sha256(orjson.dumps(x,option=orjson.OPT_SORT_KEYS)).hexdigest()
def boss_forms():
    src=A/'engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/encounters'
    out={}
    for region in ['act1_overgrowth','act1_underdocks','act2_hive']:
        f=src/(region+'.rs')
        s=f.read_text(encoding='utf8')
        for name,m in re.findall(r'id: "([A-Z_]+_BOSS)",(.*?)tier: EncounterTier::Boss,\s+randomize: None,',s,re.S):
            kinds=re.findall(r'MonsterKind::(\w+)',m)
            assert kinds and name not in out
            out[name]=dict(region=region,kinds=kinds,definition=digest(f))
    assert len(out)==9
    return out
def summarize_entry(w,m,by_act,forms):
    act=m['act']
    boss=m['boss']
    assert m['ascension']==10 and 0<m['hp']<=m['max'] and forms[boss]['region'].startswith('act'+str(act))
    assert m['edge']==w['tape'][m['step']]
    assert len(m['deck']) and m['relics']==[z[0] for z in m['counts']]
    assert len(m['potions'])==len(m['slots'])
    assert len(set(m['slots']))==len(m['slots'])
    assert len(m['cursor'])==9
    # The pre-builder stamp is authoritative. Do not infer reach from a clear flag.
    if act in by_act:
        f=by_act[act]
        assert m['target']==[boss,'Boss',act] and f['enc']==boss and f['floor']==m['floor']
        assert m['step']+1==f['entry_step']
        hp,spent,win,opening=f['hp'],f['potions'],int(f['win']),f['entry']
        end=f['actions'][-1][0]+1
    else:
        assert m['outcome']!='None' or w['act2_milestones']['boss'+str(act)]
        win=int(m['outcome']!='Some(Death)')
        end=m['step']+1
        hp=0 if not win else w['act2_milestones']['boss'+str(act)]['state']['hp']
        spent=opening=None
    assert bool(win)==bool(w['act2_milestones']['boss'+str(act)])
    assert win or hp==0
    if win:
        cleared=w['act2_milestones']['boss'+str(act)]
        assert cleared['step']==end and cleared['state']['hp']==hp
    tail=sum(k=='LizardTail' and n==0 and on for k,n,on in m['counts'])
    fairy=m['potions'].count('FairyInABottle')
    return dict(step=m['step'],enemy=boss,form=','.join(forms[boss]['kinds']),level=m['ascension'],
        hp=m['hp'],cap=m['max'],ratio=m['hp']/m['max'],pot=len(m['potions']),fairy=fairy,tail=tail,revive=fairy+tail,
        win=win,finish=hp,spent=spent,damage=m['hp']-hp,opening=opening,
        fingerprint=sig(m),prefix=sig([w['world'],w['tape'][:m['step']+1]]))
def build(p):
    d=p['deck']
    return dict(deck=len(d),attack=sum(i['card_type']=='Attack' for i in d),block=sum(i['block']>0 for i in d),
                draw=sum(i['kind'] in DRAW for i in d),relic=len(p['relics']),pot=len(p['potions']))
def review(a,s,arm,forms):
    w=a['world']
    proof=a['proof']
    r=a['result']
    assert a['od_arm']==arm and a['seed']==w['world']==s and a['network']==W_HASH
    assert a['verified'] and a['verification']=='FULL' and proof['actual'] and proof['outside'] and not r['invalid']
    assert w['status']==a['status'] and w['status'] in ('Death','Boss2Clear')
    assert w['steps']==len(w['tape'])==proof['boundary']['steps'] and r['tape']==w['tape']
    assert proof['boundary']['milestones']==w['act2_milestones'] and proof['boundary']['end']==w['ov_end']
    assert r['arm']=='B2-NBC' and a['variant']==['Official','off','W']
    assert bool(proof['boundary']['death'])==(a['status']=='Death')
    for k in 'bc':
        c=proof['counts']
        assert c.get(k+'_submitted',0)==c.get(k+'_passed',0)
        assert c.get(k+'_quotes',0)==len(r[k+'_receipts'])
    for name in a['lanes']:
        l,act,room,mode=name.split('/')
        if act=='2' and room in ('Elite','Boss'):assert l not in ('B40','JB')
        else:assert l in ('B40','JB')
    for z in w['search_log']:
        if 'co' in z:assert z['co']['limit']==96 and z['co']['actor']==26121911 and z['stats']['steps']<=96
    meta=w['act2_milestones']
    clear1=int(bool(meta['boss1']))
    clear2=int(bool(meta['boss2']))
    assert clear2==int(w['status']=='Boss2Clear')<=clear1
    by_act={f['boss']:f for f in w['settled'] if f['room']=='Boss'}
    entries={str(m['act']):summarize_entry(w,m,by_act,forms) for m in w['od_entries']}
    assert len(entries)==len(w['od_entries']) and all(str(k) in entries for k in by_act)
    assert all(entries.get(str(i),{}).get('win',0)==val for i,val in enumerate([clear1,clear2],1))
    assert '2' not in entries or clear1
    taken=set()
    acts={1:Counter(),2:Counter()}
    for f,g in zip(w['settled'],w['ov_fights'],strict=True):
        assert f['entry_step']==g['step'] and f['enc']==g['enc'] and f['room']==g['room'] and f['floor']==g['floor']
        act=g['entry']['act']
        group={'Weak':'normal','Normal':'normal','Ordinary':'normal','Elite':'elite','Boss':'boss'}.get(f['room'],'other')
        t=acts[act]
        t[group]+=1
        t[group+'_damage']+=entries[str(act)]['damage'] if group=='boss' else f['entry']-f['hp']
        t['drinks']+=f['potions']
        for j,n,_ in f['actions']:
            assert w['tape'][j]==n and j not in taken
            taken.add(j)
    queries={q['step']:(q,m) for q,m in zip(a['inputs'],a['model_requests'],strict=True)}
    assert len(queries)==len(a['inputs'])
    reasons=Counter()
    cards={}
    latest={}
    for row in w['rows']:
        j=row['step']
        n=row['action']
        assert j not in taken and row['mask']!=n and w['tape'][j]==n
        taken.add(j)
        d=row['ov']
        p=row['ov_pre']
        act=p['act']
        actual=row['menu'][n]
        stats=acts[act]
        latest[act]=row['ov_post'] if row['ov_post']['act']==act else p
        if actual.startswith('RestOption'):
            option=row['offers']['rest'][int(re.search(r'idx: (\d+)',actual)[1])]
            stats['rest']+=int(option=='Rest')
            stats['smith_menu']+=int(option.startswith('Smith'))
        if actual.startswith('SmithCard'):stats['smith']+=1
        if p['phase']!='CardReward' or not any(v.startswith('PickCardReward') for v in row['menu']):
            assert n==d['base'] and j not in queries
            continue
        after=bool(meta['boss'+str(act)] and j>=meta['boss'+str(act)]['step'])
        reason='legacy' if arm=='L' else d.get('reason','unprojected')
        if j in queries:
            q,m=queries.pop(j)
            assert q['public']==p and q['legal']==row['menu'] and q['decision']==d and q['mask']==row['mask']
            assert m['choice']==n and m['step']==j and m['base']==d['base'] and m['after']==after==q['after']
            assert arm!='L'
            reason=m['reason']
            if arm in 'VMND' and reason=='candidate':
                assert not after and q['boss']==m['enemies'][3] and len(set(m['enemies']))==4
                assert all(v.endswith('_ELITE') for v in m['enemies'][:3])
                if str(act) in entries:assert entries[str(act)]['enemy']==q['boss']
                action,loss=choose(m['raw'],m['base'])
                assert action==n and loss.tolist()==m['score']
            if reason=='candidate':
                picked,=[z for z in d['candidates'] if z['id']==n]
                assert picked['action']==actual
                assert all(row['ov_post'][k]==v for k,v in picked['projection'].items())
        else:assert arm=='L' or d['kind']!='card'
        active=reason=='candidate'
        changed=n!=d['base']
        assert not changed or active
        for flag,val in dict(menus=1,take=active,switch=changed,post=after,post_take=after and active,
                             post_switch=after and changed,skip=actual=='PickCardReward { idx: None }',
                             picked=actual.startswith('PickCardReward') and 'Some(' in actual).items():
            stats[flag]+=int(val)
        reasons[f'{act}/{reason}']+=1
        cards[j]=[sig([p,row['menu'],row['mask'],row['offers'],d['base']]),act,p['floor'],n,actual]
    assert not queries and len(taken)==w['steps']
    for k in latest:acts[k].update(build(latest[k]))
    return dict(clear1=clear1,clear2=clear2,boss=entries,by_act={str(k):dict(v) for k,v in acts.items() if k in latest},
        reasons=dict(reasons),cost=a['cpu']/1e9,od=a['od_ns']/1e9,sec=a['service_s'],proof=proof['counts'],
        battles=len(w['settled']),steps=w['steps'],terminal=build(w['ov_end']),cards=cards,tape=w['tape'])
def compare(x,y):
    tx,ty=x['tape'],y['tape']
    first=next((j for j,(a,b) in enumerate(zip(tx,ty)) if a!=b),None)
    if first is None:
        assert tx==ty and x['clear2']==y['clear2'] and x['boss']==y['boss']
        return None
    h=x['cards'][first]
    k=y['cards'][first]
    assert h[:3]==k[:3] and h[3]!=k[3] and h[-1]!=k[-1]
    return [first,h[1],h[2]]
def extract(batch,folder='confirm'):
    forms=boss_forms()
    result=[]
    for s in dict.fromkeys(z[0] for z in batch):
        d={}
        for n,arm,h,size,*_ in batch:
            if n!=s:continue
            p=Y/folder/f'{s}-{arm}.gz'
            assert p.stat().st_size==size and digest(p)==h
            try:d[arm]=review(load(p),s,arm,forms)
            except Exception:
                print('check',p,flush=True)
                raise
        assert set(d)==set(ARMS)
        splits={a+b:compare(d[a],d[b]) for a,b in PAIRS}
        for v in d.values():
            v.pop('tape')
            v.pop('cards')
        result.append(dict(seed=s,arms=d,split=splits))
    return result
def run():
    if 'pilot' in sys.argv:
        print('checked',len(extract(load(Y/'pilot.json')['rows'],'pilot')))
        return
    root=Y/'checks'
    paths=sorted((Y/'runs').glob('confirm-*'))
    seen=set()
    for folder in paths:
        for part in sorted(folder.glob('[0-9]*.json')):
            report=load(part)
            name=root/(digest(part)+'.json')
            if name.exists():
                assert load(name)['source']==digest(part)
            else:
                check()
                before=time.perf_counter()
                data=extract(report['rows'])
                put(name,dict(source=digest(part),script=digest(Path(__file__)),worlds=data,wall=time.perf_counter()-before))
            seen.update(z[0] for z in report['rows'])
    print('checked',len(seen),flush=True)
if __name__=='__main__':run()
