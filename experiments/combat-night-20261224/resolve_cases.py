"""Cold diagnostic. Cases chosen after development effects are never used as filters for the final panel."""
from nbase import *
from ncp import csvtext
ARMS=['P','W','N192m10','N192m17']
IDS=[1000,855,675,380,161,347,765,359]
def run(tag,build):
    import rootpanel as r
    path=T/'explain'/tag
    assert not path.exists()
    src=T/'roots/learn1'
    roster=read(src/'roster.gz')
    assert fh(src/'done.gz')==read(src/'main/second.gz')['proof']
    r.prepare(path,build,'discrepancy cold replay of paid prefix; zero continuation')
    r.boot(path);md=[];sample={}
    for i in IDS:
        d=read(r.stream(src,i))
        b,tape=r.restore(roster[i])
        assert d['force']==tape and d['ticket']==sig(roster[i])
        data={}
        for name in ARMS:
            a=r.cut(b,dict(r.policy(name),npoints=True,ndetail=True,nticks=True,nlink=10000+i,tx_force=tape))
            g=r.compact(a);z=r.head(a);u=d['data'][name]
            assert r.essentials(g)==r.essentials(u) and z['stats']==u['stats']
            assert g['bill']['crows']==u['bill']['crows'] and g['bill']['licenses']==u['bill']['licenses']
            h=r.save(path/'raw',f'{i}-{name}',a)
            md.append([i,name,h])
            data[name]=z
    put(path/'cold.json',dict(source=fh(src/'done.gz'),rows=md,reader=fh(Path(__file__))))
def card(u):
    j=u[2]%16
    if j==15:return u[12]
    if j>=10:return u[12]
    if not u[12].startswith('PlayCard'):return u[12]
    slot=int(u[12].split('hand_idx: ')[1].split(',')[0]);return u[11][slot][0]+'@'+str(u[13][int(u[12].split('Some(')[1].split(')')[0])]) if 'Some('in u[12] else u[11][slot][0]
def audit(tag):
    path=T/'explain'/tag;desc=read(path/'cold.json')
    src=T/'roots/learn1';manifest=read(src/'done.gz');out=[];ways=[];effects=read(T/'chance/side1/records.gz')
    assert desc['source']==fh(src/'done.gz')
    import mirror,statistics as st
    for i in IDS:
        f=src/'items'/f'{i//128:04d}'/f'{i}.gz'
        assert fh(f)==manifest['files'][str(i)][0]
        meta=read(f);cases={}
        for j,name,h in desc['rows']:
            if i!=j:continue
            url=path/'raw'/f'{i}-{name}.gz'
            assert fh(url)==h
            a=read(url);z=a['world']['search_log'][0];cases[name]=z
            y=meta['data'][name];val=dict(y,witness=z['witness'])
            # The diagnostic uses another clock. Preserve that clock for the check.
            val['bill']=dict(y['bill'],proposal=z['proposer'][0],cycles=z['proposer'][1],strategy=a['policy_ns'])
            mirror.check_record(a,val,meta)
            assert len(z['witness'])==len(y['outcomes'])
        assert set(cases)==set(ARMS)
        for name,q in cases.items():
            edges={tuple(x[1]):x for x in q['nplan']['edges']}
            assert len(edges)==q['stats']['steps']
            opts={tuple(t['actions']):j for j,t in enumerate(q.get('options',[]))}
            for owner,other in cases.items():
                origin=other['submission']['committed']
                if not origin:continue
                key=tuple(origin)
                ow=next(j for j,t in enumerate(other['options']) if tuple(t['actions'])==key)
                marker=other['witness'][ow]
                eq=None if marker is None else marker in q['witness']
                ix=opts.get(key)
                if ix is not None and marker is not None:assert q['witness'][ix]==marker
                reached=max([v for v in range(1,len(key)+1)if key[:v]in edges]or [0])
                ways.append(dict(root=i,source=owner,under=name,tape=list(key),length=len(key),visited=reached,
                         exact=ix is not None,match_C=eq,index=ix,visit=edges[key][0]if reached==len(key)else None,
                         quoted=q['scores'][ix]if ix is not None and 'scores'in q else None,
                         executed=q['submission']['committed']==origin,price=q['stats']['steps']))
            key=q['submission']['committed']or [q['submission']['lead']]
            j=opts.get(tuple(key))
            packed=effects.get('learn1/'+str(i)+'/'+name,[])
            steps=[edges[tuple(key[:h])]for h in range(1,len(key)+1)]
            out.append(dict(root=i,enc=meta['enc'],arm=name,chosen=key,
                      action=[card(t)for t in steps],native=[t[12]for t in steps],
                      when=[t[0]for t in steps],offer=j,end=q['options'][j]['end']['hp']if j is not None else None,
                      self_score=q['scores'][j]if j is not None and 'scores'in q else None,quoted=q['count'],
                      conditions=len(packed),wins=sum(t['win']for t in packed),drink=st.mean(t['resource']for t in packed)if packed else None,
                      final=st.mean(t['finish']for t in packed)if packed else None))
    put(path/'paths.csv',csvtext(out));put(path/'matches.csv',csvtext(ways));print(len(out),len(ways))
if __name__=='__main__':audit(*sys.argv[1:])
