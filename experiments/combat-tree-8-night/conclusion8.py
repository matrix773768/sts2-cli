"""Verify identities, allocation, physical receipts, secondary readback, and published accounting together."""
from blind8 import *
import identity1 as ids
from natural8 import tickets,ticket
from post8 import report as publish,receipt as save,score_manifest,check_light
def roles():
    import register8
    old=get('registry.json');q=register8.compute()
    assert raw(q)==raw(old)and digest(OUT/'registry.json')==REG
    names=set()
    for key,roster in old['worlds'].items():
        for a in roster:
            assert a==ids.remap(a['seed'])and not ids.four(a)&names
            names.update(ids.four(a))
    assert len(names)==4*960
    assert all(not ids.four(a)&names for a in read(PANEL/'registry.json')['plan'])
    assert read(OUT.parent/'reserved.json')['worlds']==old['worlds']
    return {k:len(v)for k,v in old['worlds'].items()}
def fixed():
    plan=original();f=locked();audit=get('allocation.json')
    m=score_manifest();first={v['slot']:v for v in m['rows']}
    official=table(PANEL/'P.csv')
    info('disjoint registry verified, rechecking sources')
    idx=cohort('fixed',512)
    groups=Counter();stats=Counter();counts=Counter();used=set();candidates=Counter()
    for p in get('p2/fixed/block-0-512.json')['files']:assert len(p)==64
    for i,p in enumerate(get('p2/fixed/block-0-512.json')['files']):assert p==digest(OUT/f'p2/fixed/{i:04}.gz')
    cv={r['group']:r for r in table(DOC/'COVERAGE.csv')}
    rows=table(DOC/'FIXED.csv')
    independently=get('review/disk.gz')
    assert independently['pin']==digest(OUT/'freeze.json')and len(independently['rows'])==len(rows)
    ctrls={r['slot']:r for r in official}
    eb={a:{r['slot']:r for r in table(OUT/f'eb/{a}.csv')}for a in 'PTKR'}
    pack=Counter();clear=Counter();cold=Counter();assigned=Counter();fail=[]
    byarm=Counter();natives=Counter()
    for d,w in zip(entries(),rows,strict=True):
        c=d['cell'];a=d['slot'];key=d['id']
        assert w['slot']==key and w['cell']==c and w['donor']==d['donor']and key not in used
        used.add(key)
        if d['source']=='eb':
            r=first[key]
            assert r['public']==d['public']and r['donor']==d['donor'] and 0<r['rank']<=64
        else:
            assert [d['i'],d['j']]==idx[c][groups[c]]
            assert d['rank']==groups[c]+1
        groups[c]+=1
        rec=get(f'ledger/w{a:04}.gz');p=OUT/f'checkpoints/cold/{a:04}.gz'
        u=read(p)if p.is_file()else None
        if u:
            assert u['slot']==a and u['policy']==audit['pin'];stats.update(u['totals'])
        assert set(rec['arms'])==set(d['play'])==set(f['cells'][c]['arms'])
        for h in d['play']:
            assigned[h]+=1
            t=rec['arms'][h];file=OUT/arm_file(d,h)
            assert t['receipt']==(digest(file)if file.exists()else'')
            assert independently['rows'][a][h]==[t['status'],t['receipt']]
            if u:
                assert t['receipt']==u['records'][h]['sha']and u['records'][h]['status']==t['status']
                cold[h]+=int(u['records'][h].get('cold',False))
            if t['full']:
                for k in ('won','settled','paid','drink','discard','steps'):assert int(w[h+'_'+k])==int(t[k])
                assert w[h+'_state']==t['route'] and float(w[h+'_whole_ms'])==round(t['whole']/1e6,3)
                pack[h]+=1;clear[h]+=t['won']
                if h=='T':byarm[c]+=1;natives[t['route']]+=1
            else:fail.append([key,h,t['status']])
            if d['source']=='eb':
                r=eb[h][key];assert r['receipt']==t['receipt']and r['public']==d['public']
                if h=='P':
                    for v in ('won','settled','paid','drink','discard'):assert r[v]==ctrls[key][v]
        if a%512==511:info('bind',a+1)
    assert groups==audit['denom']
    for h,p in independently['arms'].items():
        assert p['full']==pack[h]and p['won']==clear[h]
    for c in CELLS:
        assert byarm[c]==int(cv[c]['full'])and int(cv[c]['assigned'])==groups[c]
        if c in plan['quota']:assert groups[c]==min(plan['quota'][c],len(idx[c]))
    assert len(rows)==int(cv['All']['assigned'])and sum(byarm.values())==int(cv['All']['full'])
    assert int(cv['All']['wins'])==clear['T']and len(table(DOC/'GAPS.csv'))==len(fail)
    for r in table(DOC/'OUTCOMES.csv'):
        if r['group']=='All'and r['arm']!='U':
            h=r['arm'];assert int(r['won'])==clear[h] and int(r['full'])==pack[h]
    for row in table(DOC/'PANEL.csv'):
        z=get(f"eb/{row['arm']}_{row['reference']}.json")
        assert str(z['rankable'])==row['rankable']
        assert z['coverage']['candidate']['groups']['All']['full']==int(row['complete'])
    return dict(denominators=groups,unique=len(used),issued=assigned,complete=pack,wins=clear,failed=fail,
        additional_g3=cold,additional_totals=stats,readback=independently['totals'],observed=independently['arms'],coverage_routes=natives,
        equal=sum(byarm[c]/groups[c]for c in groups)/8)
def natural():
    f=locked();runs=table(DOC/'NATURAL.csv');seq=registry('natural')
    records={(int(r['i']),r['arm']):r for r in runs}
    assert len(records)==len(runs)==2*128+f['natural_event_count']
    allstats=defaultdict(Counter)
    for i in range(f['natural']):
        p=OUT/f'checkpoints/natural/{i:04}.json';memo=read(p)if p.is_file()else None
        for a in tickets(f,i):
            z=records[i,a];file=OUT/ticket(a,i)
            assert z['donor']==sha(seq[i]['master'].encode())[:16]
            assert z['receipt']==(digest(file)if file.exists()else'')
            s=allstats[a];s['assigned']+=1
            if memo:
                r=memo['records'][a]
                assert r.get('sha','')==z['receipt']
                if int(z['completed']):
                    assert r['state']=='verified'and r['fights']==int(z['n'])and r['steps']==int(z['steps'])
                    s['checked']+=1;s['g3']+=r.get('g3',0)
            for k in ('completed','n','clear1','entered2','battles2','reach2','clear2','death'):
                s[k]+=int(z[k])
    for r in table(DOC/'MISSIONS.csv'):
        s=allstats[r['arm']]
        if int(r['assigned'])==s['assigned']:assert all(r.get(k) is None or int(r[k])==v for k,v in s.items())
    return dict(allstats)
def main():
    check_light();verify()
    x=roles();y=fixed();z=natural()
    controls=get('review/checks.json')
    w=get('review/worlds.json')
    assert w['pin']==digest(OUT/'freeze.json')
    for a in 'PTK':
        assert z[a]['completed']==w['data'][a]['worlds']==128
        assert z[a]['n']==w['data'][a]['fights']and z[a]['clear2']==w['data'][a]['clear']
    assert controls['primary']['complete']==36 and controls['targeted']['blocks']==get('post/stop.json')['durable_blocks']
    assert controls['invalid_rejected']==8
    plans={k:get(f'review/{k}.json')for k in ['primary','targeted']if (OUT/f'review/{k}.json').is_file()}
    info(x,y,z)
    info('crosscheck',save('review/conclusion.json',dict(at=now(),freeze=digest(OUT/'freeze.json'),groups=x,fixed=y,natural=z,
        trajectory_review=w,conditions=controls,optional_extra_replay=plans)))
if __name__=='__main__':main()
