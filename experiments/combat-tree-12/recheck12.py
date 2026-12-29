"""Cold reader for the complete, declared PhrogParasite rebind cohort."""
from rebind12 import *
import audit12
import report12
api=inputs()
def review():
    _,lock=locked()
    p=get('rebind/plan.json')
    assert p['base']==lock and p['parent']==digest(OUT/'review.gz')
    old={(q['group'],q['slot']):q for q in get('review.gz')['rows']}
    search=jobs()
    expected={(g,k)for (g,k),r in old.items()if r['enc']=='PHROG_PARASITE_ELITE'}
    assert {(g,t['slot'])for g,t in search}==expected
    assert all((q['enc']=='PHROG_PARASITE_ELITE')==(api.math8.rules.math5.FOES.get(('PhrogParasite',))==128 and q['enc'].startswith('PHROG_PARASITE')) for q in old.values())
    read_one=types.FunctionType(audit12.review.__code__,dict(vars(audit12),OUT=OUT/'rebind'))
    ref=audit12.previous.history()
    data=[]
    bun=api.p.bundle() if any(t['source']=='eb'for g,t in search)else None
    with closing(api.pv.g.Probe('g3'))as probe:
        for group,t in search:
            guard()
            k=t['slot']
            path=f'physical/{group}/{k}.gz'
            a=get(path);b=get('rebind/'+path)
            assert a['foe']==b['foe']==['PhrogParasite']
            assert b['amendment']==digest(OUT/'rebind/plan.json')and a['bars']==b['bars']
            q=read_one(probe,bun,group,t,ref[group,k],lock)
            before=old[group,k]
            same=''
            if before['status']==q['status']=='complete':
                same=int(all(a['result'][f]==b['result'][f]for f in ['tape','paid','projection','settled','won','fees']))
            data.append(dict(group=group,slot=k,codec=q['codec'],old=before['status'],new=q['status'],
                prior_gap=before['reason'],current_gap=q['reason'],same=same,
                T_hp=q['T_hp'],P_hp=q['P_hp'],win=q['T_won'],pwin=q['P_won'],hash=q['hash']))
    report12.export('REBIND.csv',data)
    info(Counter((q['old'],q['new'],q['same'])for q in data),save('rebind/review.gz',orjson.dumps(dict(
        parent=p['parent'],plan=digest(OUT/'rebind/plan.json'),reader=digest(__file__),rows=data))))
if __name__=='__main__':review()
