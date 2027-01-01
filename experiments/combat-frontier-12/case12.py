"""Postconfirmation diagnostics only. No controller or training changes."""
from lab12 import *
from measures12 import code
def primary(u,m):
    path=next(W.glob('fw[01]/'+m+'/'+u+'.gz'))
    z=read(path);return z['result']['world']
def divergence(u):
    x=primary(u,'Plan');y=primary(u,'B12')
    for a,b in zip(x['search_log'],y['search_log']):
        j=a['step'];assert b['step']==j and x['tape'][:j]==y['tape'][:j]
        ac=a.get('f6');bc=b.get('f6')
        if not ac:
            assert not bc
            continue
        if 'offer' not in ac:
            assert ac['outcome']==bc['outcome']=='single' and ac['commit']==bc['commit']
            assert 'offer' not in bc and x['tape'][j]==y['tape'][j]
            continue
        assert ac['offer']['words']==bc['offer']['words']
        va,vb=ac['commit'],bc['commit']
        if va==vb:continue
        assert x['tape'][j:j+len(va)]==va and y['tape'][j:j+len(vb)]==vb
        return dict(id=u,tag='first_'+u,prefix=x['tape'][:j],words=[va,vb],
            result=[x['settled'][0]['hp'],y['settled'][0]['hp']],picks=[ac['pick'],bc['pick']],
            scores=[ac.get('result7'),bc.get('result7')])
    assert x['tape']==y['tape']
def select():
    from settle12 import Panel
    conf=read(W/'confirmed.json');z=read(W/'stat/hard.gz')['by']
    delta=lambda u:z['B12'][u]['hp']-z['Plan'][u]['hp']
    ks=sorted(conf['hard'],key=lambda u:(delta(u),u));summary=[]
    for u in ks:
        t=divergence(u)
        if t:summary.append(t)
    assert len(summary)>0
    selected=[summary[0],summary[-1]]
    for label in ('1Elite','1Boss','2Elite','2Boss'):
        options=[t for t in summary if conf['hard'][t['id']][1]==label]
        if not options:continue
        item=max(options,key=lambda t:abs(delta(t['id'])))
        if item not in selected:selected.append(item)
    save(W/'audit_only/divergent.gz',summary)
    save(W/'audit_only/first.json',selected)
    print('actual divergent decisions',len(summary),[(x['id'],x['result'])for x in selected])
def replay():
    import isolate12
    from runtime12 import connect,play
    from native12 import Probe,battle
    from source11 import h
    from swap_f6 import paired
    entries=read(W/'audit_only/first.json')
    roster=[battle(x['id'])for x in entries]
    h.setup()
    with closing(connect())as host:
        for i,(x,b)in enumerate(zip(entries,roster)):
            guard()
            k=x['id'];s=x['prefix'];dest=W/f'audit_only/case_raw/{k}.gz'
            if dest.exists():continue
            values=[]
            for u in range(16):
                key=1210800000000000+i*100003+u
                for j,a in enumerate(x['words']):
                    raw=play(host,b,'Plan',dict(audit_force=s+a,resalt_at=len(s),resalt_key=key))
                    tape=raw['world']['tape'];assert tape[:len(s+a)]==s+a
                    values.append([key,j,tape,raw['world']['settled'][0]['hp']])
            save(dest,values)
        assert not host.identity()['denied']
def verify():
    from native12 import Probe,battle
    from source11 import h
    from swap_f6 import paired
    entries=read(W/'audit_only/first.json')
    roster=[battle(x['id'])for x in entries]
    h.setup()
    with closing(Probe())as pr,closing(h.port.Paired())as obs:
        for i,(x,b)in enumerate(zip(entries,roster)):
            guard()
            k=x['id'];s=x['prefix'];dest=W/f'audit_only/first/{k}.gz'
            if dest.exists():continue
            board=pr(k,s)['nodes'][0]
            truth=read(W/f'audit_only/case_raw/{k}.gz')
            proofs=[]
            for u in range(16):
                key=1210800000000000+i*100003+u
                for j,a in enumerate(x['words']):
                    key0,j0,tape,answer=truth[2*u+j]
                    assert (j0,key0)==(j,key) and tape[:len(s+a)]==s+a
                    f=paired(obs,b,tape,len(s),key)
                    v=pr(k,tape,fork=[len(s),key],trace=True)
                    assert f[len(s)]['board']==board['b'] and f[-1]['settled']==v['end']==answer
                    assert [y['index']for y in f[1:]]==tape
                    frames=v['trail'][len(s):len(s)+len(a)]
                    actions=[y['m'][y['a']]for y in frames]
                    assert actions==[f[len(s)+j0]['detail'][v0]for j0,v0 in enumerate(a)]
                    hps=[cut[0]['hp']for y in v['trail'][len(s):]for cut in y['cuts']]
                    proofs.append(dict(u=u,ticket=key,side=j,tape=tape,hp=v['end'],cuts=hps,action=actions,full=sig(f[-1])))
            save(dest,dict(choice=x,public=board,proofs=proofs))
            print(k,[st.fmean(p['hp']for p in proofs if p['side']==side)for side in (0,1)],flush=True)
if __name__=='__main__':
    for f in sys.argv[1:]:globals()[f]()
