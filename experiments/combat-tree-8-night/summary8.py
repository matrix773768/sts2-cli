"""Offline second reader for natural runs, branch commitments, recorded conditional futures and controls."""
from coldread8 import branches,settlement
from blind8 import *
from natural8 import tickets,ticket
from post8 import receipt,report,check_light
from itertools import zip_longest
from copy import deepcopy
def blob(p):return orjson.loads(gzip.decompress((OUT/p).read_bytes()))
def audit_world(i,ref,arm,z,f,c,causes):
    r=z['result'];w=r['world'];states=w['act2_milestones'];nums=Counter()
    assert arm==z['arm'] and i==z['i']and w['world']==ref['seed']
    assert z['donor']==sha(ref['master'].encode())[:16]and r['valid']and r['proof']['outside']and r['proof']['actual']
    assert w['steps']==len(w['tape'])and all(type(x)==int and x>=0 for x in w['tape'])
    assert w['status']==r['status']and w['status']in ('Death','Boss2Clear')
    q=r['proof']['boundary'];assert q['steps']==w['steps'] and q['end']==w['ov_end'] and q['milestones']==states
    assert q['death']==(w['status']=='Death')and bool(states['boss2'])==(not q['death'])
    for act in (1,2):
        marks=[s for s in w['settled']if s['win']and s['boss']==act]
        token=states['boss'+str(act)]
        assert len(marks)==int(token is not None)
        if marks:assert marks[0]['actions'][-1][0]+1==token['step']
    assert arm=='P'or(r['cfg']==f['natural_config'][arm]and r['version']==f['tag']and not r['attempt'])
    if arm=='P':
        assert r['verification']=='FULL'
        g=r['proof']['counts']
        for src in ('b','c'):assert g[src+'_passed']==g.get(src+'_submitted',0)
        assert 'fights'not in r
    else:assert len(r['fights'])==len(w['settled'])
    steps={}
    for j,(s,e)in enumerate(zip(w['settled'],w['ov_fights'],strict=True)):
        assert (s['entry_step'],s['floor'],s['room'],s['enc'])==(e['step'],e['floor'],e['room'],e['enc'])
        cell=str(e['entry']['act'])+e['room'];kind=e['enc']
        key=(arm,cell,kind);u=causes[key]
        u.update(n=1,won=int(s['win']),drink=s['potions'])
        if not s['win']:assert q['death']and j==len(w['settled'])-1
        if s['entry']!=e['entry']['hp']:
            c['hook_diff']+=1;u['hook']+=1
        for t,(step,idx,name)in enumerate(s['actions']):
            assert t+e['step']==step and step not in steps and w['tape'][step]==idx
            steps[step]=(j,t,name)
        assert s['potions']==sum(a[2].startswith('DrinkPotion')for a in s['actions'])
        if arm!='P':
            a=r['fights'][j]
            h=a['result'];b=h['entry']
            assert a['offset']==e['step']and b['floor']==s['floor']and b['enc'][:2]==[s['enc'],s['room']]
            assert h['won']==s['win']and h['hp']==s['hp']and h['drinks']==s['potions']
            assert b['first']['board']['hp']==s['entry']==h['rows'][0]['hp']
            assert b['key']==h['rows'][0]['k']
            names=[move['op']for move in h['rows']];tape=[move['a']for move in h['rows']]
            assert [[e['step']+n,k,m]for n,(k,m)in enumerate(zip(tape,names,strict=True))]==s['actions']
            fees=[sum(max(0,old-new)for old,new in move['paid'])for move in h['rows']]
            assert sum(fees)==h['paid']
            if 'math'in h:
                assert cell in ('1Normal','1Weak')and names==h['math']['moves']
                assert all(v['s']is None for v in h['rows'])
                u['math']+=1
            else:u['native']+=1
            branches(dict(h,tape=tape,fees=fees,arm=arm),c)
    for e in r['event_choices']:
        assert e['step']not in steps and w['tape'][e['step']]==e['native']and e['mode']=='native_fixed_blind_sweep'
    if r['status']=='Death':c['combat_death'if w['settled']and not w['settled'][-1]['win']else'outside_death']+=1
    else:c['clear']+=1
    c.update(worlds=1,steps=w['steps'],fights=len(w['settled']),actions=len(steps),events=len(r['event_choices']))
    return steps
def worlds():
    f=locked();seq=registry('natural');bound=digest(OUT/'freeze.json')
    counts=defaultdict(Counter);causes=defaultdict(Counter);coincident=Counter();pairs=[]
    rows={(int(v['i']),v['arm']):v for v in table(DOC/'NATURAL.csv')}
    for i in range(128):
        check_light()
        previous=f['at'];group={};links={}
        for a in tickets(f,i):
            path=ticket(a,i);x=blob(path)
            marks=get(f'issued/natural/{a}/{i:04}.json')
            assert previous<=marks['at']<=x['at']and marks['pin']==bound and marks['i']==i and marks['arm']==a
            previous=x['at']
            links[a]=audit_world(i,seq[i],a,x,f,counts[a],causes)
            row=rows[i,a];assert row['receipt']==digest(OUT/path)
            group[a]=x['result']
            assert row['tape_sha256']==sha(raw(group[a]['world']['tape']))
        for a,b in [('T','P'),('K','T'),('K','P')]:
            s=group[a]['world'];v=group[b]['world']
            j=next((n for n,(x,y)in enumerate(zip_longest(s['tape'],v['tape']))if x!=y),None)
            if j is None:
                assert s==v;coincident['same_all']+=1
                continue
            assert j<min(s['steps'],v['steps'])
            same=set(links[a])&set(links[b])
            assert all(links[a][step]==links[b][step]for step in same if step<j)
            assert all((k in links[a])==(k in links[b])for k in range(j+1))
            if j in same:
                h,t,_=links[a][j]
                assert s['ov_fights'][:h+1]==v['ov_fights'][:h+1]and s['settled'][:h]==v['settled'][:h]
                e=v['ov_fights'][h];cell=str(e['entry']['act'])+e['room']
                if b=='T':
                    l=group[a]['fights'][h]['result'];r=group[b]['fights'][h]['result']
                    assert l['entry']==r['entry']and all(l['rows'][k]['k']==r['rows'][k]['k']for k in range(t+1))
                    assert 'math'not in l and 'math'not in r
                coincident['combat']+=1
            else:cell='outer';h=-1;t=-1;coincident['outside']+=1
            pairs.append(dict(i=i,test=a,baseline=b,step=j,cell=cell,battle=h,offset=t))
        if i%32==31:info('world readback',i+1)
    envelopes=[dict(arm=a,cell=k,enc=e,n=u['n'],wins=u['won'],death=u['n']-u['won'],drink=u['drink'],
        start_hp_changed=u['hook'],math=u['math'],native=u['native'])for (a,k,e),u in sorted(causes.items())]
    report('LIVE_ENCOUNTERS.csv',envelopes)
    report('LIVE_SPLITS.csv',pairs)
    info('common prefix',coincident)
    for a,u in counts.items():info(a,{k:u[k]for k in ('worlds','actions','fights','steps','combat_death','outside_death','events','hook_diff','clear')})
    receipt('review/worlds.json',dict(at=now(),pin=bound,data=dict(counts),matched=coincident))
def conditions(label):
    p=get('reprices/'+label+'/plan.json');q=p['details']
    assert q['freeze']==digest(OUT/'freeze.json') and p['group']=='frozen'
    plan=entries();keys=set();donors=set();c=Counter();seen=set()
    for i,r in enumerate(p['rows']):
        d=plan[r['k']];assert r['donor']==d['donor'] and d['id']==r['slotid']
        if r['pick']=='hash':
            assert r['donor']not in donors
            donors.add(r['donor'])
        for side,sel in zip(q['names'],('i','j'),strict=True):
            arm='T'if side=='U'and 'U'not in d['play']else side
            v=blob(arm_file(d,arm))['result']
            assert v['tape'][:r['step']]==r['front']
            s=v['rows'][r['step']];assert s['k']==r['key']
            assert s['s']['winner']==r[sel]and r['menus']==s['s']['menus']
        total=0
        for k in range(0,p['depth'],8):
            path=f'reprices/{label}/f{i:03}/b{k:03}.gz'
            if not (OUT/path).exists():continue
            b=blob(path);assert len(b)==8
            for j,w in enumerate(b,k):
                assert w['salt']==int(sha(raw(['TREE-8 confirmation',label,i,j]))[:16],16)and w['salt']not in seen
                seen.add(w['salt'])
                assert set(w['out'])=={'U','first','E'}
                for a,y in w['out'].items():
                    route=r['menus'][r['i'if a=='U'else'j']]
                    assert y['actions'][:len(route)]==route and y['win']==(y['hp']>0)
                    assert y['paid']>=0 and len(y['keys'])==len(y['trace'])==64
                    c['moves']+=len(y['actions']);c['runs']+=1
                    if j%8==0:c['live_replays']+=1
                c['conditions']+=1;total+=1
            c['blocks']+=1
        c['complete'if total==p['depth']else'partial'if total else'missing']+=1
    c['hash_donors']=len(donors);c['assigned']=len(p['rows'])*p['depth']
    c['unobserved']=c['assigned']-c['conditions']
    return c,seen
def negative():
    bad=blob('fixed/T/E128-005.gz')['result'];n=0
    def decline(fn,*a):
        try:fn(*a)
        except AssertionError:return 1
        raise RuntimeError('a corrupted in-memory example passed')
    u=deepcopy(bad);u['paid']+=1;n+=decline(settlement,u)
    u=deepcopy(bad);u['tape'][0]+=1;n+=decline(settlement,u)
    u=deepcopy(bad);u['proof']['boundary']['death']=not u['proof']['boundary']['death'];n+=decline(settlement,u)
    u=deepcopy(bad);r=next(r for r in u['rows']if 'winner'in r['s']);r['s']['count'][6]-=1;n+=decline(branches,u,Counter())
    u=deepcopy(bad);r=next(r for r in u['rows']if 'winner'in r['s']);r['s']['evidence'][0][1]['depth'][0]+=1;n+=decline(branches,u,Counter())
    v=next(blob('fixed/T/'+r['slot']+'.gz')['result']for r in table(DOC/'FIXED.csv')if r['T_state']=='E58')
    u=deepcopy(v);u['math']['law'][0][0]=0;n+=decline(branches,u,Counter())
    u=deepcopy(v);u['math']['quotes'][0]['report']['M'][0][10]+=10**10;n+=decline(branches,u,Counter())
    u=deepcopy(v);u['math']['paid'][0]+=1;n+=decline(branches,u,Counter())
    return n
def controls():
    f=locked();z=get('redteam/'+f['red']+'/design.json');t=Counter()
    for i,item in enumerate(z['records']):
        d=blob('redteam/'+f['red']+f'/s{i:04}.gz')
        assert len(d['changed'])==4 and len(set(d['changed']))==1
        t['roots']+=1;t['inside']+=item['offset']!=0
        q=d['audit']['s']
        if q.get('forced'):t['forced']+=1;continue
        for j,h in q['evidence']:
            trails=h['traces'];assert len(trails)==q['n']
            assert abs(mean(x[0]for x in trails)-q['q'][j][3])<=1e-7
            assert [sum(t)for t in zip(*(x[2]for x in trails))]==h['sum']
            t['paths']+=len(trails)
    checks=negative()
    first,a=conditions('primary');second,b=conditions('targeted')
    assert not a&b
    info(first,second,'controls',t,checks)
    receipt('review/checks.json',dict(at=now(),development=t,invalid_rejected=checks,primary=first,targeted=second))
if __name__=='__main__':{'worlds':worlds,'controls':controls}[sys.argv[1]]()
