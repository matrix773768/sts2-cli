"""Independent cold replay of physical trajectories. No evaluator or policy invocation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from env11 import *
from resume10 import source
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import coldread8 as cold
h=inputs()
FREEZE='7905afdde94d9b143f219328a3bb6a882ff26951fa9abef1476bb4ec2d75e079'
def history():
    f=ten.DOC/'FIGHTS.csv'
    assert digest(f)==ten.get('closed.json')['files']['docs/combat-tree-10/FIGHTS.csv']['sha256']
    data={(v['group'],v['slot']):v for v in table(f)}
    assert len(data)==4352 and sum(int(v['anchor'])for v in data.values())==316
    return data
def anchor(x,group,row):
    # On the named 316 compare to the original G record directly. TREE-10's
    # second historical mathematical cohort is an additional regression.
    a='G' if row['anchor']=='1' else 'T'
    k=row['slot']
    file=HIST/f'a4/fixed/G/{k}.gz'if a=='G'else ten.OUT/f'result/{group}/T/{k}.gz'
    assert digest(file)==row[a+'_receipt']
    y=read(file)['result']
    same=all(x[k]==y[k]for k in ('tape','fees','paid','won','settled','projection'))
    m,n=x['math'],y['math']
    same &= all(m[k]==n[k]for k in ('codes','tape','law','paid','settled','death','off'))
    quotes=m['quotes'];old=n['quotes']
    identical=len(quotes)==len(old) and all(
        all(i[k]==j[k]for k in ('j','quote','word','state','path','fee','m'))and
        all(i['report'][k]==j['report'][k]for k in ('F','L','M'))for i,j in zip(quotes,old))
    return dict(same=int(same),quotes=int(identical),delta=x['settled']-y['settled'])
def verify_one(probe,bun,group,it,row):
    f=OUT/f"physical/{group}/{it['slot']}.gz"
    data=read(f)
    assert data['lock']==FREEZE and it['entry_sha256']==data['identity']
    assert all(row[k]==it[k]for k in ('cell','donor','slot'))
    assert row['P_won']==str(int(int(row['P_hp'])>0)) and row['full']=='1'
    res=dict(slot=it['slot'],cell=it['cell'],group=group,donor=it['donor'],enc=row['enc'],status=data['status'],
             old=int(row['backend']=='v30'),anchor=int(row['anchor']),hash=digest(f),
             reason='|'.join(data['bars'])or data.get('failed',''),tags='|'.join(data['tags']),
             P_hp=int(row['P_hp']),P_won=int(row['P_won']),P_paid=int(row['P_paid']))
    if data['status']=='unsupported':
        assert data['bars']and 'result' not in data and 'math' not in data
        return res
    r=source(it,probe,bun)
    req=h.hdr(r['prefix'])
    assert sha(raw([req['seed'],req['prefix']]))==data['identity']
    assert r['public']==data['public']and r['prefix']['entry']==int(row['entry'])and r['prefix']['enc']==row['enc']
    assert list(h.math8.rules.math5.ids(r['frame']['board']))==data['foe']
    if data['status']=='gap':
        assert data['failed']and 'result'not in data
        part=data['math']['tape']
        frames=probe(**req,init=True,actions=part)
        assert len(frames)==1+len(part) and frames[0]==r['frame']
        assert all(frames[i]['detail'][a]==data['math']['moves'][i]for i,a in enumerate(part))
        return dict(res,step=len(part))
    assert data['status']=='complete'and not res['reason']
    z=data['result']
    assert z['arm']=='M' and z['backend']=='g1-expanded' and 'log'not in z
    assert cold.settlement(z)==len(req['prefix'])
    assert z['proof']['trace']['world']==req['seed']
    assert cold.physical_replay(probe,req,z)==r['frame']
    m=z['math'];c=Counter();cold.branches(z,c)
    assert m['moves']==z['proof']['binding']['actions'] and m['settled']==z['settled'] and m['death']!=z['won']
    assert len(m['law'])==len(m['tape'])==len(m['codes'])==len(m['turns'])
    assert m['quotes']and [a for v in m['quotes']for a in v['path']]==m['codes']
    for q in m['quotes']:
        assert q['path']==list(q['word'].to_bytes(q['length'],'little'))
    if res['old']:res.update(anchor(z,group,row))
    return dict(res,T_hp=z['settled'],T_won=int(z['won']),T_paid=z['paid'],steps=len(m['tape']),
        roots=len(m['quotes']),candidates=c['math_candidates'],random_edges=c['law_reveals'],
        rollbacks=sum(q['failed']>0 for q in m['quotes']),drinks=z['drink'],discard=z['discard'])
def lane(i,n):
    verify()
    assert digest(OUT/'freeze.json')==FREEZE
    ref=history()
    jobs=[(g,it)for g,items in ten.get('assignment.json').items() for it in items][i::n]
    bun=h.p.bundle()if any(it['source']=='eb'for _,it in jobs)else None
    reviewed=[]
    with closing(h.pv.g.Probe('g3'))as probe:
        for j,(g,it)in enumerate(jobs):
            if not j%40:guard()
            reviewed.append(verify_one(probe,bun,g,it,ref[g,it['slot']]))
    return reviewed
def run(n):
    verify()
    assert 1<=n<=6
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn')) as pool:
        jobs=[pool.submit(lane,i,n)for i in range(n)]
        rows=[r for t in jobs for r in t.result()]
    rows.sort(key=lambda r:(r['group'],r['cell'],r['slot']))
    assert len(rows)==len(set((r['group'],r['slot'])for r in rows))==4352
    info(Counter(r['status']for r in rows),save('review.gz',orjson.dumps(dict(reviewer=digest(__file__),rows=rows,lock=FREEZE))))
if __name__=='__main__':run(int(sys.argv[1]))
