"""Independent cold reader. Never instantiate a controller in this process."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from env12 import *
from resume10 import source
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import audit11 as previous
import coldread8 as cold
from cross12 import packed,wide
h=inputs()
def review(probe,bun,group,it,ref,freeze):
    k=it['slot'];path=OUT/'physical'/group/(k+'.gz')
    x=read(path)
    assert x['lock']==freeze and x['identity']==it['entry_sha256']
    assert all(it[key]==ref[key]for key in ('cell','slot','donor'))
    r=source(it,probe,bun);req=h.hdr(r['prefix'])
    assert sha(raw([req['seed'],req['prefix']]))==x['identity']
    assert r['public']==x['public']and ref['enc']==r['prefix']['enc']and int(ref['entry'])==r['prefix']['entry']
    assert list(h.math8.rules.math5.ids(r['frame']['board']))==x['foe']
    assert ref['full']=='1'and ref['P_won']==str(int(int(ref['P_hp'])>0))
    a=dict(group=group,slot=k,cell=it['cell'],donor=it['donor'],enc=ref['enc'],hash=digest(path),
        anchor=int(ref['anchor']),old=int(ref['backend']=='v30'),status=x['status'],codec='H'if x['bars']else'M',
        constraints='|'.join(x['bars']),reason=x.get('failed',''),P_hp=int(ref['P_hp']),P_won=int(ref['P_won']),
        T_won=0,T_hp=0)
    if x['status']=='gap':
        assert a['reason']and 'result'not in x
        if 'math'in x:
            m=x['math']
            frames=probe(**req,init=True,actions=m['tape'])
            assert len(frames)==len(m['tape'])+1 and frames[0]==r['frame']
            assert all(frames[i]['detail'][act]==m['moves'][i]for i,act in enumerate(m['tape']))
        return a
    assert x['status']=='complete'
    z=x['result']
    assert z['arm']==a['codec']and 'log'not in z
    assert z['proof']['trace']['world']==req['seed']
    assert cold.settlement(z)==len(req['prefix'])
    assert cold.physical_replay(probe,req,z)==r['frame']
    a.update(T_won=int(z['won']),T_hp=z['settled'],paid=z['paid'],actions=len(z['tape']),potions=z['drink'])
    c=Counter()
    if a['codec']=='M':
        assert z['backend']=='packed'and 'rows'not in z
        cold.branches(z,c)
        m=z['math']
        assert m['moves']==z['proof']['binding']['actions']and m['settled']==z['settled']and m['death']!=z['won']
        assert len(m['tape'])==len(m['turns'])==len(m['codes'])
        assert m['quotes']and [v for q in m['quotes']for v in q['path']]==m['codes']
        for q in m['quotes']:
            assert q['path']==list(q['word'].to_bytes(q['length'],'little'))
            packed(q,c)
        assert c['math_candidates']==c['candidates']
        if a['old']:a.update(previous.anchor(z,group,ref))
        a['wall']=x['tree_ns']
    else:
        assert z['backend']=='extended'and 'math'not in z and not a['old']
        assert z['tape']==[v['a']for v in z['rows']]and z['hp']==z['settled']
        wide(z,c)
        assert c['commits']<=c['exact']+c['approx'] and c['menus']>=1
        a['wall']=z['wall']
    a.update({k:c[k]for k in 'menus candidates commits recursive trials columns switch cut steps transitions borrowed exact approx atoms deferred law_reveals'.split()})
    return a
def lane(i,n,freeze):
    verify()
    assert digest(OUT/'freeze.json')==freeze
    ref=previous.history()
    tasks=[(group,it)for group,lst in ten.get('assignment.json').items()for it in lst][i::n]
    bun=h.p.bundle()if any(it['source']=='eb'for _,it in tasks)else None
    ledger=[]
    with closing(h.pv.g.Probe('g3'))as probe:
        for step,(group,it)in enumerate(tasks):
            if step%40==0:guard()
            try:ledger.append(review(probe,bun,group,it,ref[group,it['slot']],freeze))
            except Exception:
                info('failed cold read',group,it['slot'])
                raise
    return ledger
def run(n):
    verify()
    assert 1<=n<=6
    st=digest(OUT/'freeze.json')
    lock=get('freeze.json')
    assert all(digest(HOME/name)==v for name,v in lock['binds']['code'].items())
    jobs=[]
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'))as pool:
        fs=[pool.submit(lane,i,n,st)for i in range(n)]
        rows=[r for t in fs for r in t.result()]
    rows.sort(key=lambda a:(a['group'],a['cell'],a['slot']))
    assert len(rows)==len(set((r['group'],r['slot'])for r in rows))==4352
    assert sum(a['anchor']for a in rows)==316
    info(Counter((r['status'],r['codec'])for r in rows),save('review.gz',
        orjson.dumps(dict(reviewer=digest(__file__),cross=digest(HOME/'cross12.py'),rows=rows,lock=st))))
if __name__=='__main__':run(int(sys.argv[1]))
