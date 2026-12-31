"""Shadow all common roots. Diagnostic paths never supplied to the live selection."""
from host_f6 import *
original=policy.menu
def legacy(z):
    x=z['result'];g=compare.group(z)
    def roots():
        for l in x['world']['search_log']:
            j=l['step'];extra=g.get(j,{})
            candidates=[l['f5']['commit']]
            a=extra.get('additional',{})
            if a:
                candidates.extend([i] for i,v in zip(a['actions'],a['values']) if v!=None)
            if 'c_receipts'in extra:
                c=extra['c_receipts']
                candidates.extend(v['path'][:1]for v in c['candidates']if str(v['id'])in c['estimates'])
            if 'b_receipts'in extra:candidates.append([l['actor']])
            # B is gated as a channel. If closed, scored endpoints alone do not commit.
            if l['count']>=2 and (l['has_reference']or extra.get('b_receipts',{}).get('applied')):
                candidates.extend(l['options'][k]['actions']for k in
                    sorted(range(l['count']),key=lambda i:-l['scores'][i]))
            yield j,[list(a)for a in dict.fromkeys(map(tuple,candidates))]
    return dict(roots())

def spec(id):
    base=ROOT/('paired'if (ROOT/'paired/c'/(id+'.gz')).exists()else'bench1')
    a,b=[get(base/k/(id+'.gz'))for k in ('c','p')]
    assert a['case']==b['case']
    labels=legacy(a);side={}
    if id in ('w0642Elite','w1721Boss'):
        j=2 if id=='w0642Elite'else 0
        q=next(l for l in b['result']['world']['search_log']if l['step']==j)
        assert a['result']['world']['tape'][:j]==b['result']['world']['tape'][:j]
        side[j]=[q['f5']['commit']]
        if j==2:
            x=next(w for w in q['f5']['witnesses']if w['path']==side[j][0][:-1])
            side[j].extend(x['path']+[i]for i in x['spend'])
        else:side[j].extend([[6,9],[4,9]])
    return labels,side
def union(q,cfg):
    r=original(q,cfg)
    at=q['step'];o=pool[at]
    assert o[0]==q['old']
    joint=[list(a)for a in dict.fromkeys(map(tuple,o[:4]+r['words']+side.get(at,[])))]
    for p in joint:
        for ev in q['prefixes']:
            if 'event'in ev:
                bound=ev['prefix']+[ev['reveal_action']]
                assert p[:len(bound)]!=bound or len(p)<=len(bound)
    r['offline']=dict(joint=joint,old=o,extra=side.get(at,[]),
        keys=[A+at*3067+k*121211 for A,count in [(2851000001,8),(8055000009,16)]for k in range(count)])
    return r
def diagnostic(tag,name,group,ids):
    global pool,side
    cases=[(r,b,spec(r['id']))for r,b in load_cases(group)if not ids or r['id']in ids]
    policy.menu=union
    with closing(Engine(tag))as e:
        for r,b,(pool,side)in cases:
            folder=W/name/'J'/(r['id']+'.gz')
            res=do(e,r,b,'J',dict(mode=2,fixed=True,audit=True),folder)
            print(r['id'],res,flush=True)
        record(HOST/(name+'.json'),e.identity())
if __name__=='__main__':diagnostic(*sys.argv[1:4],sys.argv[4:])
