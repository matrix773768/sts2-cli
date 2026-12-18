"""Freeze conditional weights once, only after all calibration receipts have been independently replayed."""
from assign import *
def main():
    safe();lock=read(Z/'lock.json')
    assert all(sha(D1/k)==h for k,h in lock['programs'].items())
    assert not (Z/'two/issued').exists()
    p=Z/'one/verified.json';verified=read(p);y=[]
    for ref in verified['parts']:
        block=load(ref)
        for q,rec in zip(block['refs'],block['rows'],strict=True):
            x=load(q);t=x['assignment']
            if t['arm']!='E':continue
            assert rec['id']==t['unit']
            win=None
            if rec['full']:
                assert sig(x['trace'])==rec['trace']
                win=int(x['answer']['world']['settled'][0]['win'])
            y.append(dict(id=t['unit'],boss=t['enc'],side=envs()[t['env']]['side'],win=win))
    assert len(y)==3*lock['n']
    all_env=[e for e in envs().values() if e['room']=='Boss']
    cells,fine,formal=calibrate(y,all_env)
    original=probabilities(cells,[c['population'] for c in cells])
    recipes=load(lock['two']);allocations=[];tasks=[];same=0
    for recipe in recipes:
        a=assign(recipe,cells);i=a['i'];allocations.append(a)
        same+=a['R']['env']==a['T']['env']
        for uid in sorted({a['R']['env'],a['T']['env']}):
            for k in (0,1):
                t=task('two',i,uid,'E',recipe['g'],trial=k)
                assert recipe['search']==t['search'] and recipe['future'][k]==t['battle']
                tasks.append(t)
    assert len(tasks)==4*len(recipes)-2*same and len({t['unit'] for t in tasks})==len(tasks)
    result=dict(cells=cells,raw=fine,original=original,formal=formal,calibration=pin(p),lock=pin(Z/'lock.json'),
        inputs=stable(Z/'E-calibration.json.gz',y),assignments=stable(Z/'assignments.json.gz',allocations),
        tasks=stable(Z/'two-list.json.gz',interleave(tasks)),same=same,n=len(recipes),count=len(tasks),time=now().isoformat())
    ref=put(Z/'two.json',result);emit('weights.json',dict(frozen=ref,**result))
    emit('assignments.json.gz',allocations)
    print(cells,original,same,len(tasks),flush=True)
if __name__=='__main__':main()
