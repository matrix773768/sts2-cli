"""Final gate with a disjoint kit implementation and synthetic negative controls."""
from cost9 import *
import importlib.util
def checker():
    p=OUT/'kit/check_coverage.py'
    assert digest(p)=='07744d991f419fdf21cbb2e2f38cbc2e2f03063d394c16ca012279d7577ffaa9'
    spec=importlib.util.spec_from_file_location("coverage_kit",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod
def checks(tag):
    folder=OUT/'review'/tag
    a=read(folder/'readback.json');b=read(folder/'counts.json');c=read(folder/'trees.json')
    assert a['n']==2304 and a['code']==digest(HERE/'review9.py')
    assert b['script']==digest(HERE/'cost9.py')
    assert len(c['negative'])>=3 and c['counts']['D2'] and c['counts']['generic']
    for slot,v in c['summary'].items():assert digest(folder/f'trees/{slot}.gz')==v['sha']
    ids={s:read(review_path(tag,s))['cell']for s in c['summary']}
    assert set(ids.values())==set(CELLS)
    return a,b,c
def labels(tag):
    a,b,c=checks(tag);summary=Counter();checksums={}
    for it,r in collection(tag):
        slot=it['slot'];p=review_path(tag,slot)
        assert a['pins'][slot]==digest(p)
        e=r['arms']['E']
        receipt=dict(cold=a['pins'][slot],physical=e['receipt'],freeze=FREEZE)
        if e['status']!='FULL':r.update(class9='X',reason=e['status'],counts={})
        else:
            file=observed(tag,slot)
            extra=read(file);w=extra['counts']
            assert extra['slot']==slot and extra['code']==b['script'] and extra['receipt']==e['receipt']
            assert w['m']+w['g']==w['verified']==e['work']['m']+e['work']['g']
            receipt.update(verification=digest(file))
            assert e['audit'] in ('recursive','exact','forced')
            if e['audit']!='recursive':assert slot in c['summary']
            if e['audit']=='recursive' and (not w['m'] or e['work']['free']==0):
                r.update(class9='X',reason='missing-math-or-reselection')
                e.update(status='missing-math-or-reselection')
            else:r.update(class9='H' if w['g']else'M',reason='')
            summary.update(w);r.update(counts=w)
        r['checksum']=sha(raw(receipt));checksums[slot]=receipt
        yield it,r
    assert dict(summary)==b['counts']
    exclusive(OUT/f'review/{tag}/proofs.json',checksums)
def falsify(kit,plan,data,report):
    rows=kit.load_table(data,kit.ROWS,'observations')
    pp=kit.load_table(plan,kit.PLAN,'plan')
    k=next(s for s,v in rows.items() if v['result']!='gap')
    log={};initial=report['overall']['X']
    def reject(kind,bad):
        try:bad()
        except (AssertionError,ValueError)as e:log[kind]=str(e)[:96]
        else:raise AssertionError(kind)
    reject('duplicate',lambda:kit.run(plan,data+data.splitlines(True)[1],PLAN,FREEZE))
    reject('wrong_freeze',lambda:kit.run(plan,data,PLAN,'0'*64))
    reject('wrong_entry',lambda:kit.count(pp,{**rows,k:dict(rows[k],entry_sha256='0'*64)},FREEZE))
    reject('changed_plan',lambda:kit.run(plan+b' ',data,PLAN,FREEZE))
    f=get('a4/freeze.json')
    def verified(y):
        if y['model']!=digest(network()):raise ValueError('weight pin mismatch')
    verified(f)
    reject('wrong_weights',lambda:verified(dict(f,model='0'*64)))
    for key,values in [('controller',{'controller':'other'}),('proxy',{'foreign_decisions':'1'}),('missing',None),
                   ('unverified_bridge',{'generic_edges':'1','bridge_ok':'0'}),('shallow',{'audit':'shallow'})]:
        altered=rows.copy()
        if values is None:del altered[k]
        else:altered[k]=dict(rows[k],**values)
        result=kit.count(pp,altered,FREEZE)
        assert result['overall']['X']==initial+1
        if key=='missing':assert not result['count_check_passed']
        log[key]=result['reasons']
    return log
def run(tag):
    kit=checker();rows=[];seen=defaultdict(Counter);plan=(OUT/tag/'plan.csv').read_bytes()
    for it,x in labels(tag):
        s=it['slot'];e=x['arms']['E'];w=x['counts'];why=x['reason']
        seen[it['cell']][x['class9']]+=1
        values=[s,it['entry_sha256'],FREEZE]
        if x['class9']=='X':values+=['gap']+['']*12+[why]
        else:
            values+=['win'if e['won']else'death','E58',e['audit'],1,1,1,1,1,0,w['m'],w['g'],1,x['checksum'],'']
        rows.append(dict(zip(kit.ROWS,values,strict=True)))
    data=csvbytes(rows);report=kit.run(plan,data,PLAN,FREEZE,True)
    for c in CELLS:assert all(seen[c][k]==report['cells'][c][k]for k in 'MHX')
    log=falsify(kit,plan,data,report)
    exclusive(OUT/f'review/{tag}/negative.json',log)
    exclusive(OUT/f'review/{tag}/coverage.json',report)
    info('independent gate',seen,report['overall'],report['count_check_passed'])
    assert report['count_check_passed']
    for k,v in [('PLAN.csv',plan),('RECEIPTS.csv',data)]:exclusive(DOC/k,v)
    exclusive(DOC/'COVERAGE.json',report)
if __name__=='__main__':run(sys.argv[1])
