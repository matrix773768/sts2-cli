"""Inspect the first public disagreement. No new search or policy invocation."""
from choices12 import *
import re
def label(f,i):
    s=f['detail'][i];b=f['board']
    if s.startswith('PlayCard'):
        k=int(re.search(r'hand_idx: (\d+)',s)[1])
        return b['hand'][k]['kind']+'+'*b['hand'][k]['level']
    if s.startswith('DrinkPotion'):
        k=int(re.search(r'potion_slot: (\d+)',s)[1])
        # The native legal menu enumerates the occupied potions vector.
        # potion_slots retains the separate display positions, including holes.
        return b['potions'][k]
    return s.split()[0]
def compute(lab,probe,bun):
    verify()
    old={(r['group'],r['slot']):r for r in table(ten.DOC/'FIGHTS.csv')}
    plan={(g,a['slot']):a for g,items in ten.get('assignment.json').items() for a in items}
    docs={(r['group'],r['slot']):r for r in table(DOC/'B7_SLOTS.csv')}
    rows=[]
    for r in table(DOC/'FIRST_DUAL.csv'):
        if r['kind'] not in ('root_rank','changed_reference'):continue
        if len(rows)%32==0:guard()
        g,k=r['group'],r['slot']
        i=int(r['action'])-1
        f=ten.OUT/f'result/{g}/T/{k}.gz'
        h=OUT/f'hive/physical/{g}/{k}.gz'
        assert digest(f)==old[g,k]['T_receipt'] and digest(h)==docs[g,k]['hash']
        t=read(f)['result'];u=read(h)['result']
        assert position(t,u)==i
        tid=t['tape'][i];uid=u['tape'][i]
        assert tid!=uid
        if 'math' in u or i==0:
            z=source(plan[g,k],probe,bun)
            req=runtime.api.hdr(z['prefix'])
            assert sha(raw([req['seed'],req['prefix']]))==plan[g,k]['entry_sha256']
        if i==0:
            frame=z['frame']
            assert frame['detail'][tid]==r['dual_move']and frame['detail'][uid]==r['unified_move']
            dual_label=label(frame,tid);unified_label=label(frame,uid)
        else:dual_label=unified_label=''
        if 'math'in u:
            ids,risk=first_indices(lab,req,u,{i})[i]
            start=0
            for q in u['math']['quotes']:
                if start==i:break
                start+=len(q['path'])
            assert start==i
            front=q['report']['F']
            prices=[x[8]for x in front];recur=[x[-1]for x in front]
            final=q['j']
        else:
            z=u['rows'][i]['s']
            front=z['menu'];risk=z['risk']
            ids=[a[0][0]for a in front]
            prices=[int(x[1]*1e6+.5)for x in front];recur=[int(x[2]*1e6+.5)for x in front]
            final=z['j']
        assert ids[final]==uid and tid in ids
        pre=risk[0][0] if risk else final
        assert abs(recur[pre]-min(recur))<=20
        assert (ids[pre]==tid)==(r['kind']=='changed_reference')
        def delta(values,index):
            return min(v for a,v in zip(ids,values)if a==index)-min(values)
        d0=delta(prices,tid);d1=delta(recur,tid)
        rows.append(dict(group=g,slot=k,cell=r['cell'],enc=r['enc'],form=r['form'],kind=r['kind'],
           action=i+1,dual=r['dual'],unified=r['unified'],p=r['p'],dual_label=dual_label,
           unified_label=unified_label,dual_index=tid,unified_index=uid,menu=len(ids),matching=ids.count(tid),
           dual_static_excess=d0/1e9,dual_backed_excess=d1/1e9,
           unified_static_excess=delta(prices,uid)/1e9,unified_backed_excess=delta(recur,uid)/1e9,
           first_at_static=int(d0==0),first_at_backed=int(d1==0),corrected=int(ids[pre]!=ids[final])))
    assert len(rows)==sum(r['kind']in ('root_rank','changed_reference')for r in table(DOC/'FIRST_DUAL.csv'))
    export('RANKING.csv',rows)
    for sign in (1,-1):
        q=[v for v in rows if v['kind']=='root_rank' and v['cell'].endswith('Boss')and int(v['unified'])-int(v['dual'])==sign]
        info('net',sign,len(q),Counter((v['first_at_static'],v['first_at_backed']) for v in q))
def run():
    verify()
    with closing(runtime.Unified('b7'))as lab,closing(runtime.api.pv.g.Probe('g3'))as probe:
        compute(lab,probe,runtime.api.p.bundle())
        assert lab.proc is None and lab.large is None
if __name__=='__main__':run()
