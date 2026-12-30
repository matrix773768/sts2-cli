"""Cold replay from the played two-act index stream. No policy calls in this check."""
from playrun import *
def native_count(reader,r,config,loc,offset):
    markers=[j for j,row in enumerate(r['log'])if row[-1].get('skip')=='projection']
    if not markers:return reader.tree(r,config)
    # The frozen Rust return is None with no grid. Re-execution, physical replay
    # and all other logged choices are required. No generic unknown-tag exemption.
    from projection import CASE,SOURCE
    assert loc==CASE and offset==6 and markers==[6]and digest(OUT/loc)==SOURCE
    probe=get('projection.json')
    assert probe['controller']==FROZEN and probe['input']==SOURCE
    assert probe['capture']==sha(raw([r[k]for k in ('tape','log','projection','fees')]))
    j,t,n,m,receipt=r['log'][6]
    assert [j,t,n,m,receipt]==probe['receipt']==[6,2,99,46,{'skip':'projection','steps':0}]
    assert n<=config['cap'] and r['log'][5][0]==5 and r['log'][5][-1]['skip']=='forced'
    assert r['log'][7][0]==9 and r['tape'][6:9]==[a[1]for a in probe['accepted']]
    assert r['proof']['binding']['actions'][6:9]==[a[2]for a in probe['accepted']]
    total=reader.tree(dict(r,log=r['log'][:6]),config)
    total.update(reader.tree(dict(r,log=r['log'][7:]),config))
    total.update(roots=1,attempts=n,proposals=m,projection_skip=1)
    return total
def receipt(v,tape,case,x,extra=False):
    if x['valid']:
        assert x['proof']['actual']and x['proof']['outside']
        return tape.retrace(v,case,{k:x[k]for k in ('valid','world','proof')},extra)
    assert x['status'] in ('ActionLimit','Truncated','ResearchGap')
    y=x['world'];seq=y['tape']
    assert case['seed']==y['world']and y['steps']==len(seq)
    b,=v.lab.boundary_proof.check([dict(seed=case['seed'],act2_replay=seq)])
    assert b['steps']==len(seq)and not b['death']and b['end']==y['ov_end']
    assert b['milestones']==y['act2_milestones']and not b['milestones']['boss2']
    return Counter(open_prefix=1,steps=len(seq),fights=len(y['settled']))
def replay(suite,n,m):
    verify()
    import host10 as live,retape8 as tape,coldread8 as cold,recount10
    live.pv.ac.OUT=live.pv.h.OUT=OUT
    live.p.guard=guard
    token=locked()if suite=='paired'else digest(OUT/'start.json')
    third=digest(OUT/'separate/lock.json')if suite=='paired'else None
    roles=get('registry.json')['worlds']['paired'if suite=='paired'else'trial']
    config=ten.get('freeze.json')['cfg']
    with closing(live.pv.Verify())as v:
        for i in range(n,len(roles),m):
            key=f'audit/{suite}/{i:04}.json'
            if (OUT/key).exists():continue
            if suite!='paired' and any(not (OUT/slot(suite,a,i)).is_file()for a in 'PT'):continue
            guard()
            case=roles[i];outs={};heads=[]
            for arm in ('P','T'):
                loc=slot(suite,arm,i)
                w=get(loc);x=w['result'];y=x['world']
                assert get(f'issued/{suite}/{arm}/{i:04}.json')['token']==token==w['token']
                assert w['i']==i and w['arm']==arm and w['donor']==sha(case['master'].encode())[:16]
                assert x['status']==y['status']and y['world']==case['seed']
                audit=receipt(v,tape,case,x)
                if x['valid']:assert len(x['fights'])==len(y['settled'])
                entry=y['ov_fights'][0];heads.append([y['tape'][:entry['step']],entry])
                for battle,(u,s)in enumerate(zip(x['fights'][:len(y['settled'])],y['settled'],strict=True)):
                    r=u['result'];a=u['offset']
                    assert a==s['entry_step']==cold.settlement(r)
                    assert r['arm']==arm and r['whole']>0 and r['proof_time']>0
                    assert r['proof']['trace']['world']==case['seed']
                    assert r['tape']==y['tape'][a:a+len(r['tape'])]and r['settled']==s['hp']
                    assert r['won']==s['win']and s['potions']==r['drink']
                    assert r['projection'][0]==u['public'] and u['used']==len(u['keys'])==len(r['tape'])
                    frame=cold.physical_replay(v.probe,dict(seed=case['seed'],prefix=y['tape'][:a]),r)
                    assert frame['enc'][:2]==[s['enc'],s['room']] and frame['board']['hp']==s['entry']==u['entry']
                    audit['verified_battles']+=1
                    if arm=='P':continue
                    audit[r['backend']]+=1
                    if r['backend']=='native':
                        assert r['bars']
                        audit.update(native_count(recount10,r,config,loc,battle))
                    else:
                        z=r['math']
                        assert s['room']in ('Weak','Normal') and r['backend']=='v30'
                        assert not z['off']and z['death']!=r['won']and z['tape']==r['tape']and z['paid']==r['fees']
                        assert len(z['law'])==len(z['tape'])and all(0<a<=b for a,b in z['law'])
                        for q in z['quotes']:
                            assert not q['sampled'] and q['quote']==q['report']['F'][q['j']][-1]
                            audit['math_roots']+=1;audit['math_menus']+=q['m']
                outs[arm]=dict(sha=digest(OUT/loc),status=x['status'],counts=audit,end=sha(raw(y['ov_end'])))
            if third:
                loc=slot('separate','L',i)
                w=get(loc);x=w['result'];y=x['world']
                assert w['token']==get(f'issued/separate/L/{i:04}.json')['token']==third
                assert w['i']==i and w['arm']=='L'and w['donor']==sha(case['master'].encode())[:16]
                assert y['world']==case['seed']
                assert x['status']==y['status']or (not x['valid']and x['status']=='ActionLimit')
                counts=receipt(v,tape,case,x,extra=True)
                entry=y['ov_fights'][0];heads.append([y['tape'][:entry['step']],entry])
                outs['L']=dict(sha=digest(OUT/loc),status=x['status'],counts=counts,end=sha(raw(y['ov_end'])))
            assert all(h==heads[0]for h in heads)
            save(key,dict(i=i,token=token,arms=outs,seed=case['seed'],at=now()))
            if i//m%32==0:info('verified',i)
def dispatch(suite,n):
    lanes=[subprocess.Popen([sys.executable,'-B','-X','utf8','-u',__file__,'part',suite,str(j),str(n)])for j in range(n)]
    assert all(code==0 for code in [p.wait()for p in lanes])
if __name__=='__main__':
    if sys.argv[1]=='part':replay(sys.argv[2],*map(int,sys.argv[3:]))
    else:dispatch(sys.argv[1],int(sys.argv[2]))
