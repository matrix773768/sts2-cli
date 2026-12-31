"""Post-hoc diagnostic, never part of acceptance. Replay matched external continuations."""
from host_f6 import *
from swap_f6 import paired,routecheck
def jobs():
    for group,id in [('test',x)for x in ('w1592Boss','w1151Elite','w1711Boss','w0962Boss','w0952Elite','w1632Normal')]+[('history',x)for x in ('w0571Elite','w0732Elite')]:
        n,c=[get(W/g/(id+'.gz'))for g in (['test/N','test/C']if group=='test'else['realized/N','before/C'])]
        a,b=[v['result']['world']for v in (c,n)]
        l=next(v for v in b['search_log']if v['f6'].get('pick'))
        j=l['step'];words=[l[d]['commit']for d in ('f5','f6')]
        assert a['tape'][:j]==b['tape'][:j]
        assert words[0]==next(v for v in a['search_log']if v['step']==j)['f5']['commit']
        yield id,j,a['tape'][:j],words,n['case'],n['b']
def play(name):
    cases=list(jobs())
    record(HOST/(name+'-plan.json'),dict(when=now(),rule='6 HP improvements and two negative history. First changed commitment. 16 new shared tickets per pair, F5 from handoff, all results.',
        cases=[[id,j,words]for id,j,head,words,r,b in cases]))
    with closing(Engine('beta'))as e:
        for t,(id,j,head,words,r,b)in enumerate(cases):
            for k in range(16):
                key=8911727161+t*1102919+k*17911
                for word,arm in zip(words,'CN'):
                    file=W/name/id/(arm+str(k)+'.gz')
                    do(e,r,b,arm,{},file,dict(audit_force=head+word,resalt_at=j,resalt_key=key))
            print(id,flush=True)
        record(HOST/(name+'.json'),e.identity())
def check(name):
    guard(True);setup()
    rows=[]
    with closing(port.Paired())as obs:
        for id,j,head,words,r,b in jobs():
            for k in range(16):
                row=dict(id=id,j=j,k=k)
                for i,m in enumerate('CN'):
                    z=get(W/name/id/(m+str(k)+'.gz'))
                    key=z['offline']['resalt_key'];w=z['result']['world']
                    assert z['offline']['audit_force']==head+words[i]
                    seq=paired(obs,b,w['tape'],j,key)
                    routecheck(z,seq)
                    assert w['settled'][0]['hp']==seq[-1]['settled']
                    if i:assert row['key']==key
                    row['key']=key
                    row[m]=seq[-1]['settled']
                    row[m+'drink']=port.evidence(seq[j:],w['tape'][j:])['drink']
                    row[m+'wall']=z['result']['wall']
                rows.append(row)
            d=[r['N']-r['C']for r in rows[-16:]]
            print(id,st.mean(d),min(d),max(d),flush=True)
    table('TRANSFER',rows)
if __name__=='__main__':(play if sys.argv[1]=='play'else check)(sys.argv[2])
