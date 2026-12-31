"""Offline roll-up. One primary and one reversed order run. No resampling or HP test."""
from contrast_f5 import *
def idx(z):
    x=z['result']
    w=x['world'];log=w['search_log'];p=w['por'];b=z['b']
    return dict(roots=len(log),moves=w['steps'],hp=w['settled'][0]['hp'],win=int(w['status']!='Death'),
        potion=w['settled'][0]['potions'],attempts=sum(l['stats']['steps']for l in log),
        invalid=sum(l['stats']['invalid']for l in log),candidates=sum(l['count']for l in log),
        B=len(x['result']['b_receipts']),C=len(x['result']['c_receipts']),
        free=sum('option'not in v for v in p['additional']),contest=sum('option'in v for v in p['additional']),
        hf=sum(bool(l.get('co',{}).get('local',[0,0,None])[2])for l in log),
        H=sum(len((l.get('co',{}).get('local',[0,0,None])[2]or {}).get('H',[]))for l in log),
        rerank=sum(v[0]!=v[1]for l in log if (v:=l.get('co',{}).get('local'))),
        queued=sum(r[3]for r in p['roots']))
def cost(z,rep,mode):
    x=z['result'];p=x['world'];r=x['result']
    t=p['profile1'];u=p['por']['roots'];h=r['host'];N=len(u)
    ms=lambda v:round(v*1e-6,5)
    w=lambda i:ms(sum(v[1][i]for v in u))
    return dict(id=z['case']['id'],rep=rep,mode=mode,roots=N,moves=p['steps'],ms=round(x['wall']*1e3,5),
        rootMean=round(x['wall']*1e3/N,5),native=ms(t['physics_ns']),generation=ms(sum(l['generation_ns']for l in p['search_log'])),
        init=w(0),clone=w(1),step=w(2),dup=w(4),schedule=w(7),free=w(3),contest=w(6),conditional=ms(t['sample_ns']),
        pricing=ms(sum(sum(c.get(k,0)for k in ('c_forward_ns','c_encode_pack_other_ns'))for c in h['C_score'].values())),
        wire=ms(sum(h.get(k,0)for k in ('decode_ns','reply_ns','episode_read_decode_ns','expand_cards_ns'))),
        query=ms(sum(l.get('f5',{}).get('query_ns',0)for l in p['search_log'])),
        proof=ms(z.get('offline',0)),size=h['episode_bytes'])
def summary():
    matched=[];perf=[];index=[];base=get(D/'FROZEN.json')
    assert all(digest(R.parent/p)==h for p,h in base['files'].items())
    for name in ['paired','rebuilt']:
        ctrl=get(HOST/(name+'c.json'))
        original=get(HOST/(name+'r.json'))
        assert base['plan']['dispatch']==ctrl['weights']==original['weights']
        assert ctrl['threads']==original['threads']
        # The historical loader imports poextra on first use. Check both final
        # module paths and the prelocked digest, including that lazy dependency.
        deps=get(HOST/'deps.json')
        for key in set(ctrl['routes'])|set(original['routes']):
            file=Path(ctrl['modules'][key])
            assert file==Path(original['modules'][key])
            signed=deps['code'][file.relative_to(R).as_posix()]
            assert digest(file)==signed==ctrl['routes'][key]
            if key in original['routes']:assert signed==original['routes'][key]
        assert not ctrl['denied'] and ctrl['control']==base['plan']['traps']
        assert all(rr[2]==65535 for rr in ctrl['processes']+original['processes'])
        assert all(Path(rr[1])!=BIN for rr in ctrl['processes'])
        assert any(Path(rr[1])==BIN for rr in original['processes'])
    for n,r in enumerate(base['plan']['ids']):
        id=r['id'];cell=r['cell']
        pull=lambda name,k:get(W/name/k/(id+'.gz'))
        a=pull('paired','r')
        assert r==a['case']
        for name in ['paired','rebuilt']:
            for m in 'rcps':
                q=pull(name,m)
                g=a if m!='p'else pull('paired','p')
                diff=first(g,q)
                assert diff is None,(id,name,m,diff)
                if m in 'cp':
                    sec=pull('review'if name=='paired'else'review_cold',m)
                    ref=pull('review',m)
                    assert sec['frames']==ref['frames']
                    assert sec['native']['proof']['binding']['status']=='verified'
                    assert sec['native']['tape']==q['result']['world']['tape']
                perf.append(cost(q,name,m))
        rr,cc=[pull('review',k)for k in 'rc']
        assert rr['frames']==cc['frames'] and rr['ledger']==cc['ledger']
        stats=idx(a)
        assert not stats['invalid']
        w=a['result']['world']
        head=w['por']['cHead']
        lane=('B40'if cell.startswith('1')else'26121803-W40-TD')if cell[1:]in ('Boss','Elite')else'JB'
        assert all(k.startswith(lane+'/')for k in head)
        info=cc['ledger']
        matched.append(dict(id=id,cell=cell,slot=n,enc=a['b']['enc'],offset=len(a['b']['prefix']),lane=lane,
            calls=head.get(lane+'/calls',0),batch=head.get(lane+'/batch',0),**stats,
            quoted=info.get('quoted',0),term=info.get('terminal',0),condC=info.get('first_c',0),
            condTerm=info.get('terminal_sample',0),unavailable=info.get('unsupported',0),
            cold_ms=round(cc['cold']/1e6,3),verify_ms=round(cc['total']/1e6,3),tape=sig(w['tape']),frames=sig(cc['frames'])))
        for l,x in zip(w['search_log'],decisions(a),strict=True):
            route,to=x['commit'];i=x['step'];frame=cc['frames'][i]
            index.append(dict(id=id,j=i,turn=l['turn'],menu=l['legal'],options=l['count'],bound=l['stats']['steps'],quote=int('scores'in l),
                reference=l['stats']['reference_stop'],source='+'.join(x['conditional'])or 'open',move='.'.join(map(str,route)),next=to,
                first=frame['detail'][route[0]],paid=sum(cc['native']['fees'][i:to]),public=sig(frame),match=sig(x)))
    table('TIMING',perf);table('MATCH',matched);table('DECISIONS',index)
    print(len(index),len(perf),len(matched))
if __name__=='__main__':summary()
