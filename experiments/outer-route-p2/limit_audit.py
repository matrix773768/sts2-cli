"""Explicitly separate the fully verified censored prefix from physical terminal outcomes."""
from common_p2 import *
from continue_p2 import OPEN
from audit_or import Observe,check_decisions,summarize_entry,boss_forms
from collections import Counter
sys.path.insert(0,str(R/'engine'))
from OuterRoute.policy import P2
from OuterRoute.session import check_open
LONG=O/'extended'
def evidence():
    prod=load(O/'confirm.json')
    assert prod['prefix']==OPEN and prod['prefix_sha']==digest(O/'prefix.gz')
    a=load(O/'prefix.gz');w=a['world'];z=a['proof']
    assert a['status']=='ActionLimit' and a['verification']=='FULL' and a['verified']
    assert a['seed']==w['world']==OPEN and z['actual'] and z['outside'] and not a['result']['invalid']
    assert z['boundary']['end']==w['ov_end'] and not z['boundary']['death']
    assert z['boundary']['steps']==len(w['tape'])==2500 and a['result']['tape']==w['tape']
    assert z['boundary']['milestones']==w['act2_milestones']
    for k in 'bc':
        assert z['counts'].get(k+'_submitted',0)==z['counts'].get(k+'_passed',0)
    first=load(next((O/'debug').glob(f'{OPEN}-*.gz')))
    for field in ['tape','rows','ov_fights','act2_milestones','ov_end','od_entries','settled']:
        assert w[field]==first['world'][field]
    check_open(w,load(next((O/'debug').glob(f'trace-{OPEN}-*.gz'))))
    with Observe() as reader:
        reader.proc.stdin.write(orjson.dumps(dict(seed=OPEN,tape=w['tape']))+b'\n')
        reader.proc.stdin.flush()
        x=orjson.loads(reader.proc.stdout.readline())
    assert x['fp']==w['hash'] and x['end']==w['ov_end'] and not x['death']
    assert len(x['fights'])==len(w['settled'])+1 and 'post' not in x['fights'][-1]
    for f,b in zip(w['settled'],x['fights'][:-1],strict=True):
        assert (f['enc'],f['entry_step'],f['win'],f['hp'])==(b['enc'],b['i'],b['win'],b['post'][0])
    camps,moves,flips,modes=check_decisions(a)
    ctl=P2()
    q={v['step']:v for v in a['query']}
    actions=[]
    for r in w['rows']:
        t=r['step']
        if t not in q:continue
        m=q.pop(t)
        n,receipt=ctl.decide(dict(step=t,decision=r['ov'],public=r['ov_pre'],nodes=w['maps'][r['pre']['map']],
            legal=r['menu'],mask=r['mask'],after=m['after'],boss=m['boss'],
            seen=[[f['floor'],f['room'],f['enc']] for f in x['fights'] if f['i']<t]))
        assert n==r['action']
        actions.append(receipt)
    assert not q and actions==a['model_requests']
    m,=w['od_entries']
    b=summarize_entry(w,m,{f['boss']:f for f in w['settled'] if f['room']=='Boss'},boss_forms())
    assert m['act']==1 and b['win']==1 and w['act2_milestones']['boss2'] is None
    entry=dict(seed=OPEN,act=1,receipt=prod['prefix_sha'],tape_end=m['step']+1,**b,
                up=sum(t['level']>0 for _,t in m['deck']),relics=len(m['relics']))
    row=dict(seed=OPEN,status='ActionLimit',sha256=prod['prefix_sha'],signature=a['signature'],region=x['fights'][0]['reg'],
             steps=w['steps'],fights=len(w['settled']),hard=sum('co' in t for t in w['search_log']),
             b=z['counts'].get('b_passed',0),c=z['counts'].get('c_passed',0),cpu=a['cpu'],ns=a['od_ns'],
             planned=sum(m['reason']=='planned' for m in actions),calls=len(actions),
             fallback=sum(m['reason'] not in ('planned','single') for m in actions))
    for i in [1,2]:
        ff=[f for f in x['fights'] if f['act']==i and 'post' in f]
        ca=[r for r in camps if r['act']==i]
        fields=dict(reach=int(i==1),clear=1 if i==1 else '?',elite=sum(f['room']=='Elite' for f in ff),
              won_elite=sum(f['room']=='Elite' and f['win'] for f in ff),camp=sum(r['act']==i and r['room']=='RestSite' for r in x['rooms']),
              rest=sum(c['choice']=='Rest' for c in ca),smith=sum(c['choice']=='Smith' for c in ca),
              route_switch=sum(j==i and k=='route' for j,t,k,*_ in flips),rest_switch=sum(j==i and k=='rest' for j,t,k,*_ in flips))
        row.update({k+str(i):v for k,v in fields.items()})
    count=Counter(b=row['b'],c=row['c'],camp=len(camps),projected=sum(r['ov']['kind']=='rest' for r in w['rows']),
                  battles=len(w['settled']),hard=row['hard'])
    return row,entry,count
def diagnostic():
    first=load(O/'prefix.gz')
    long=load(LONG/'result.gz')
    info={}
    for r in [first,long]:
        w=r['world']
        assert w['tape'][:2500]==first['world']['tape'] and r['verified'] and r['verification']=='FULL'
        step=w['steps'];last=w['search_log'][-1]
        c=last['chosen'];scores=last['scores']
        terminal=[(i,x['end']['hp']) for i,x in enumerate(last['options']) if x['end'].get('terminal')]
        info[str(step)]=dict(status=r['status'],turn=last['turn'],known_finish=terminal,selected=c,score=scores[c],
                  steps=step,settled=len(w['settled']),verified_steps=r['proof']['boundary']['steps'])
    assert long['world']['steps']>2500
    if long['status']=='ActionLimit':assert long['world']['steps']==10000
    with Observe() as reader:
        w=long['world']
        reader.proc.stdin.write(orjson.dumps(dict(seed=OPEN,tape=w['tape']))+b'\n')
        reader.proc.stdin.flush()
        x=orjson.loads(reader.proc.stdout.readline())
    assert x['fp']==w['hash'] and x['end']==w['ov_end']
    if long['status']=='ActionLimit':
        assert not x['death'] and 'post' not in x['fights'][-1] and w['ov_end']['phase']=='Combat'
    import od_build
    old=load(U/'legal/build.json');new=load(LONG/'legal/build.json')
    assert {p for p,h in old['code'].items() if new['code'][p]!=h}=={'src/bin/collect.rs'}
    before=(U/'legal/build'/old['source']/'src/bin/collect.rs').read_bytes()
    after=(LONG/'legal/build'/new['source']/'src/bin/collect.rs').read_bytes()
    assert before.replace(b'if steps >= 2500 {',b'if steps >= 10000 {')==after
    return dict(seed=OPEN,position=load(O/'lock.json')['seeds'].index(OPEN),same_prefix=2500,measurements=info,
                encounter=first['world']['ov_fights'][-1]['enc'],original=digest(O/'prefix.gz'),
                extended=digest(LONG/'result.gz'),build=digest(LONG/'legal/build.json'))
if __name__=='__main__':
    row,ent,stats=evidence()
    print('open prefix',row['seed'],row['calls'],stats,flush=True)
    if (LONG/'result.gz').exists():
        report=diagnostic()
        print(report)
        if '--publish' in sys.argv:put(OUT/'limit.json',report)
