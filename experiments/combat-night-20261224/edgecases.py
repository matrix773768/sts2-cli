"""Inspect discontinuities only in real development traces. Never turn these examples into deployment tables."""
from nbase import *
from ncp import csvtext
def raw(tag,i,arm):
    p=T/'roots'/tag;f=p/'full'/f'{i}-{arm}.gz'
    k=read(p/'N192m4-projection.gz')
    if arm=='N192m4':assert fh(f)==dict((q[0],q[1])for q in k['rows'])[i]
    z=read(f)['world']['search_log'][0]
    r=read(p/'items'/f'{i//128:04d}/{i}.gz')
    assert z['submission']['public']==r['pub']
    return z
def trace():
    p=T/'roots/pre7'
    out=[]
    for i in (0,5,68,116,165,181,203,229):
        z=raw('pre7',i,'N192m4');z0=raw('pre7',i,'P')
        assert z['nplan']['scope']=='mechanism'
        assert z['options']==z0['options']and z['prefixes']==z0['prefixes']and z['submission']==z0['submission']
        b=z['submission']['public']['board']
        for j,t in enumerate(z['options']):
            e=t['end'];last=b['enemies'][-1]
            end=e['enemies'][-1]if e.get('enemies')else None
            out.append(dict(i=i,j=j,enemy=last['kind'],initial=last['hp'],intent=last['intent'],powers=last['powers'],
                hero=b['hp'],energy=b['energy'],arm='N192m4',fallback=z['nplan']['scope'],actions=t['actions'],
                after=e['hp'],enemy_hp=end['hp']if end else 0,after_intent=end['intent']if end else 'terminal',
                after_powers=end['powers']if end else None,selected=z['submission']['committed']==t['actions']))
    assert {z['after']for z in out if z['i']==0 and z['after_intent']=='terminal'}=={63,65}
    assert any(z['i']==68 and z['initial']==78 and z['enemy_hp']==75 and z['after_intent']=='Stun'for z in out)
    assert sum(z['i']==203 for z in out)>0
    put(T/'mechanisms/guard.csv',csvtext(out))
def slopes(tag='f2'):
    from compactread import lazy
    f=T/'fixed'/tag
    assert fh(f/'matrix.gz')==read(f/'verified.json')['results']
    records=read(f/'matrix.gz')
    cases=[v for v in records if v['enc'] in ('TERROR_EEL_ELITE','SLUMBERING_BEETLE_NORMAL')and v['arm']=='W'and v['full']]
    lines=[];counts=Counter()
    import itertools
    for (sid,m),rows in itertools.groupby(sorted(cases,key=lambda x:(x['origin_run'],x['master'])),key=lambda x:(x['origin_run'],x['master'])):
        rows=list(rows)
        path=T/'fixed'/sid/'receipts'/m[:2]/(m+'.gz')
        assert fh(path)==rows[0]['file']
        targets={v['key']:v for v in rows}
        for packet in lazy(path)['items']:
            key=packet['info']['key']
            if key not in targets:continue
            v=targets[key];a=packet['ticket'];w=a['world']
            assert a['verified']and sig(w['tape'])==v['tape']and sig(a['proof']['trace'])==v['trace']
            counts['checks']+=1
            for z in w['search_log']:
                kinds={}
                for j,t in enumerate(z.get('options',[])):
                    for e in t['end'].get('enemies',[]):
                        if 'Beetle'not in e['kind']and 'TerrorEel'not in e['kind']or e['hp']<=0:continue
                        boundary=75 if 'Eel'in e['kind']else e['max_hp']
                        group=(e['kind'],e['intent'],e['hp']>boundary)
                        d=abs(boundary-e['hp'])
                        row=dict(rank=v['rank'],run=sid,enc=v['enc'],enemy=e['kind'],step=z['step'],turn=z['turn'],j=j,
                            path=t['actions'],hero=t['end']['hp'],foe=e['hp'],intent=e['intent'],powers=e['powers'],distance=d,hash=v['file'])
                        if d<kinds.get(group,dict(distance=1e9))['distance']:kinds[group]=row
                for foe in {k[0]for k in kinds}:
                    these=[v0 for k,v0 in kinds.items()if k[0]==foe]
                    if len({v0['intent']for v0 in these})>1:
                        counts[foe]+=1;lines+=these
    assert counts['checks']==len(cases)
    p=T/'mechanisms'
    put(p/f'{tag}-counts.json',dict(n=counts,manifest=fh(f/'matrix.gz'),reader=fh(Path(__file__))))
    if lines:put(p/f'{tag}-both.csv',csvtext(lines))
    print(counts,[(x['rank'],x['step'],x['foe'],x['intent'])for x in lines[:10]])
if __name__=='__main__':
    if len(sys.argv)==1:trace()
    slopes(*(sys.argv[1:]))
