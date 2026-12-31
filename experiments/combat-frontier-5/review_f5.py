"""Read-only regression verifier. Only Python stdlib, no production imports."""
from pathlib import Path
import csv,gzip,hashlib,json,statistics,sys
X=Path(__file__).resolve().parent
R=X.parents[1];D=R/'docs'/X.name
W=R.parent/X.name;H=R.parent/'sts2-assets/experiment-logs'/X.name/'run01'
def get(f):
    data=f.read_bytes()
    return json.loads(gzip.decompress(data)if f.suffix=='.gz'else data)
def table(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def stable(v):
    if isinstance(v,list):return [stable(x)for x in v]
    if isinstance(v,dict):return {k:stable(x)for k,x in v.items()if k not in
        ('native_profile','verified','proof','proposer','generation_ns','price_sec','f5','submission')}
    return v
def resolve(item):
    x=item['result'];w=x['world'];p=w['por']
    assert w['status']in ('BattleVictory','Death','Boss1Clear','Boss2Clear')
    assert len(w['tape'])==w['steps']and p['counts'][0]==0
    assert w['settled'][0]['win']==(w['status']!='Death')
    seq=[]
    for l,root in zip(w['search_log'],p['roots'],strict=True):
        assert l['step']==len(seq)==root[0][0]
        chosen=l.get('chance_override',l.get('chosen'))
        if chosen is None:
            assert not root[3]
            path=[l.get('por_decision',l.get('first_override',l['actor']))]
        else:
            assert root[3]
            path=l['options'][chosen]['actions']
        if 'f5'in l:assert path==l['f5']['commit']
        assert not l['stats']['invalid']and 0<l['stats']['steps']<=192
        seq.extend(path)
    assert seq==w['tape']
    for e in p['additional']:
        scores=e['values'];i=0
        if scores[0]is not None:
            for k,v in enumerate(scores):
                if v is not None and v>scores[i]:i=k
            if scores[i]-scores[0]<=1:i=0
        assert e['actions'][i]==e['chosen']==seq[e['step']]
    return stable([w['audit_root_public'],w['search_log'],seq,w['settled'],w['status'],w['ov_end'],p['additional'],
        p['cHead'],x['result']['b_receipts'],x['result']['c_receipts']])
def main():
    assert __debug__
    locked=get(D/'FROZEN.json')['plan']['ids']
    assert [r['id']for r in locked]==[q['id']for q in table('MATCH')]
    assert len(set(x['id']for x in locked))==32
    assert not {r['donor']for r in locked}&{r['donor']for r,_ in get(H/'dev.gz')+get(H/'history.gz')}
    assert len(set(x['donor']for x in locked))==22
    cuts={(x['id'],int(x['step'])):x for x in table('CUTS')}
    n=0
    for r in locked:
        name=r['id']+'.gz'
        base=get(W/'paired/r'/name)
        assert base['case']==r and base['result']['verified']and base['result']['verification']=='FULL'
        expected=resolve(base)
        probe=resolve(get(W/'paired/p'/name))
        for job in ['paired','rebuilt']:
            for tag in 'rcps':
                x=get(W/job/tag/name)
                assert x['b']==base['b']and resolve(x)==(probe if tag=='p'else expected)
        for mode in ['c','p']:
            a,b=[get(W/k/mode/name)for k in ('review','review_cold')]
            assert a['frames']==b['frames']and a['ledger']==b['ledger']
            assert a['native']['proof']['binding']['status']=='verified'
            if mode=='c':assert a['frames']==get(W/'review/r'/name)['frames']
        logs=get(W/'cuts'/name)
        for u,v in zip(logs['r'],logs['c'],strict=True):
            assert stable(u['log'])==stable(v['log'])
            s=u['log']['submission'];assert s==v['log']['submission']
            path=s['committed']or [s['lead']]
            assert path==v['log']['f5']['commit']
            key=(r['id'],u['log']['step'])
            assert cuts.pop(key)['commitment']=='.'.join(map(str,path))
            n+=1
    assert n==290 and not cuts
    assert len(table('NEGATIVE'))==4 and len(table('SWAP'))==4
    assert all(r['observed']=='1'and r['real']!=r['swapped']for r in table('SWAP'))
    assert len(table('PROPOSALS'))==190
    assert len([r for r in table('PROPOSALS')if r['executed']=='1'])==2
    assert len(list((W/'counter').glob('w*.gz')))==63
    assert get(W/'counter/gambit.gz')[-1]['paid']==[[95,82],[82,0]]
    for t in ['paired','rebuilt']:
        ev=get(H/(t+'c.json'))
        assert not ev['denied']and sum(ev['control'].values())==5
        assert all(Path(s[1]).name!='kernel.exe'for s in ev['processes'])
        assert get(H/(t+'r.json'))['weights']==ev['weights']
    assert get(H/'build/run2/input.json')['inputs']==get(H/'clean/cold1/input.json')['inputs']
    print('32 cases / 2 builds / 8 executions per case /',n,'direct submission matches / 4 mutations and 4 hidden changes')
if __name__=='__main__':main()
