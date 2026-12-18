"""Recover full start denominators from the native pair files. No entry subsampling."""
from prefix import *
from concurrent.futures import ProcessPoolExecutor
import gc
def inspect_side(d,n):
    a=d['arms'][n];w=a['world'];p=a['proof'];r=a['result'];m=w['act2_milestones']
    assert a['seed']==d['seed']==w['world'] and a['verified'] and a['verification']=='FULL'
    assert not r['invalid'] and p['actual'] and p['outside'] and r['tape']==w['tape']
    assert p['boundary']['milestones']==m and p['boundary']['end']==w['ov_end']
    assert p['boundary']['steps']==len(w['tape'])
    act={v['step']:v for v in w['ov_fights'] if v['entry']['act']==2}
    hard=[v for v in act.values() if v['room'] in TIERS]
    boss=[v for v in hard if v['room']=='Boss']
    assert len(boss)<=1
    won=bool(m['boss2'])
    assert won==(a['status']=='Boss2Clear')==(w['status']=='Boss2Clear')
    assert (a['status']=='Death')==p['boundary']['death']
    assert not won or (boss and m['boss2']['step']==w['steps'])
    assert a['status'] in ('Death','Boss2Clear') or not won
    det=inner=0
    for k,count in a['lanes'].items():
        v,j,g,o=k.split('/')
        if j=='2' and g in TIERS:
            assert v==(NAME if n==NAME else 'B40')
            if o=='det':det+=count
            else:assert o=='inner';inner+=count
        else:assert v in ('JB','B40')
    if n==NAME:assert a['network']==obj(PLAN)['weight']['hash']
    assert not a['scoring']['adapted'] or (n==NAME and all(k in ('2/Boss','2/Elite') for k in a['scoring']['adapted']))
    c=p['counts']
    for t in ('b','c'):
        assert c.get(t+'_submitted',0)==c.get(t+'_passed',0)
        assert c.get(t+'_quotes',0)==len(r[t+'_receipts'])
    settled=[v for v in w['settled'] if v['entry_step'] in act]
    dead=[v for v in settled if not v['win']]
    cause='Clear' if won else 'Unknown' if a['status']!='Death' else 'Act1' if not m['boss1'] else (dead[-1]['room'] if dead else 'Outside')
    return dict(status=a['status'],clear=int(won),unknown=int(a['status'] not in ('Death','Boss2Clear')),
                act1=int(m['boss1'] is not None),ready=int(m['act2_ready'] is not None),hard=int(bool(hard)),routed=int(det>0),
                elite=int(any(t['room']=='Elite' for t in hard)),boss=int(bool(boss)),boss_hp=next((x['entry'] for x in settled if x['room']=='Boss'),None),
                cause=cause,drinks=sum(t['potions'] for t in settled),det=det,inner=inner,
                B=c.get('b_passed',0),C=c.get('c_passed',0),enc=boss[0]['enc'] if boss else '')
def parse(args):
    gc.disable()
    i,s,ref=args;data=obj(open_pin(ref));assert data['seed']==s and data['paired']
    assert data['order']==sorted(['P0',NAME],key=lambda n:sig(['CT1N-order-v1',s,n]))
    a,b=[data['arms'][n]['world'] for n in ('P0',NAME)]
    for name in ('boss1','act2_open','act2_ready'):
        assert a['act2_milestones'][name]==b['act2_milestones'][name]
    stop=data['through'];assert a['tape'][:stop]==b['tape'][:stop]
    out=dict(index=i,seed=s,old_first=int(data['order'][0]=='P0'),different=int(a['tape']!=b['tape']))
    for k,n in [('P', 'P0'),('T',NAME)]:
        out.update({k+'_'+field:v for field,v in inspect_side(data,n).items()})
    assert out['P_hard']==out['T_hard'] and (not out['different'] or out['P_hard'])
    return out
def main():
    check_small();q=obj(PLAN);ref=read(SMALL/'confirmation.json')
    assert ref['plan']==pin(PLAN) and read(open_pin(ref['revision']))['code']==version()
    seq=read(open_pin(ref['prefix']))['fixed']
    assert seq==q['roles']['confirmation'][:LIMIT] and len(ref['raw'])==len(set(seq))==LIMIT
    items=list(zip(range(LIMIT),seq,ref['raw'],strict=True))
    with ProcessPoolExecutor(6) as pool:
        out=[]
        for j,row in enumerate(pool.map(parse,items),1):
            out.append(row)
            if j%256==0:print('proof',j,flush=True)
    table('pairs.csv',out)
    print('complete',len(out),flush=True)
if __name__=='__main__':main()
