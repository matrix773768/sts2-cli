"""Second immutable lock after cold evaluation. Only allocation metadata are read here."""
from arena import *
FINAL=R/'frozen.json.gz'
def main():
    guard(4500000000)
    plan=read(LOCK);verify_code(plan['code'])
    ct=read(R/'cold.json');assert ct['trained']==pin(R/'trained.json')
    models={n:c['ckpt'] for n,c in ct['selection'].items()}
    assert set(models)==set(NAMES)
    parents=R/'eligible.json.gz';index=obj(parents)
    assert index['source']==pin(R/'confirmation/parents.json.gz') and index['reader']==sha(T/'rp_eligibility.py')
    assert [t[0] for t in index['parents']]==obj(open_pin(plan['registry']))['roles']['confirmation'][:plan['level']['donors']]
    items=allocate(index,models,plan['level']['per'])
    assert len(set(unique(t) for t in items))==len(items)
    rec=dict(plan=pin(LOCK),cold=pin(R/'cold.json'),models=models,entries=items,parents=pin(parents),
             run=sha(Path(__file__)),workers=8)
    freeze=stable(FINAL,rec)
    print(freeze,Counter(t['room'] for t in items),flush=True)
    out=run(R/'confirmation',items,models,rec['workers'])
    print(put(R/'played.json',dict(frozen=freeze,**out,at=stamp())),flush=True)
if __name__=='__main__':main()
