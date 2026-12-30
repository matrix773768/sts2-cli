"""Verify the single open physical prefix and account for its already closed battle."""
from corerun import *
def main():
    import host10 as h
    import coldread8
    verify()
    h.pv.ac.OUT=h.pv.h.OUT=OUT;h.p.guard=guard
    record=get('paired/T/0467.gz')['result'];w=record['world']
    seed=w['world'];seq=w['tape']
    assert record['status']=='ResearchGap' and len(seq)==w['steps']==33
    receipt=get('audit/paired/0467.json')['arms']['T']
    assert receipt['counts']['open_prefix']==1 and receipt['counts']['verified_battles']==1
    f,=w['settled']
    assert record['fights'][-1]['used']==0 and w['ov_fights'][-1]['step']==33
    with closing(h.pv.Verify())as v:
        a,=v.lab.act_proof.check([dict(seed=seed,native_tape=seq)])
        assert a['world']==seed and a['hash']==w['hash']
        assert a['actions']==[u[:2]for u in f['actions']]
        assert a['settlements']==[[f['actions'][-1][0],f['hp']]]
        x=record['fights'][0]['result']
        assert coldread8.settlement(x)==f['entry_step']
        coldread8.physical_replay(v.probe,dict(seed=seed,prefix=seq[:f['entry_step']]),x)
        live,=v.probe(seed=seed,prefix=seq,init=True)
        assert live['enc'][0]==w['ov_fights'][-1]['enc']
    gap=get('gap.gz')
    assert gap['record']==receipt['sha']
    assert gap['moves']==record['fights'][-1]['detail']['moves']
    assert all(not z['ok']and "('pick Bash', 0,"in z['detail']for z in gap['tests'][1:]) and len(gap['tests'])==3
    assert gap['boards'][0]['hand'][0]['cost']==2 and gap['boards'][-1]['hand'][0]['cost']==0
    summary=get('totals.json')
    for arm in 'TPL':
        assert summary['checks'][arm+'_moves']+(len(f['actions'])if arm=='T'else 0)==summary['arms'][arm]['moves']
    item=dict(steps=len(seq),closed_moves=len(f['actions']),hash=w['hash'],proof=sha(raw(a)),
              gap=digest(OUT/'gap.gz'),at=now())
    info(item,save('partial.json',item))
if __name__=='__main__':main()
