"""Preserve a research checkpoint, explicitly without opening L/R/H or FULL."""
from seal4 import inventory,parents,export
from inventory4 import cost_rows
from series4 import *
import ast
def rows4(name):
    with (DOC/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def verify():
    cfg=design()
    assert not any((OUT/i).exists() for i in ('L','R','H','native','lock.json'))
    for x in HOME.glob('*.py'):ast.parse(x.read_text('utf8'))
    weights={r['name']:r['sha256'] for r in rows4('WEIGHTS')}
    assert len(weights)==11 and all(verify_weight(k)==h for k,h in weights.items())
    for r in rows4('PARITY'):assert float(r['max_abs'])<.002 and int(r['menus'])==656
    assert len(rows4('PARITY'))==13
    for r in rows4('QUALITY'):
        if r['model'] in ['G1','B8a','Focusa','Samea']:
            q=[float(s['regret']) for s in rows4('TUNE_CASES') if s['model']==r['model']]
            assert len(q)==656 and abs(mean(q)-float(r['regret']))<1e-9
    ledger=get('review/realize.gz')
    assert len(ledger)==1312
    for r in rows4('HANDOFF'):
        delta=[q['prices'][r['tail']][r['base']]-q['prices'][r['tail']][r['test']] for q in ledger if not q['cuts']]
        assert len(delta)==int(r['blocks']) and abs(mean(delta)-float(r['saved']))<1e-10
    for r in rows4('COSTS'):
        sub=[a for a in rows4('COLLECTION') if a['label'].startswith(r['policy']+'-')]
        assert abs(float(r['cpu'])-float(r['base_cpu'])-sum(float(q['cpu']) for q in sub))<1e-10
    return dict(weights=weights,binary=cfg['binary'],status='partial, no transfer',tables=len(rows4('HANDOFF')))
def main(mode):
    if mode=='prepare':
        totals=cost_rows()
        print(totals)
        save('review/labels.json',totals)
        save('partial-lock.json',verify())
        return
    assert mode in ('seal','verify','export')
    lock=verify()
    assert get('partial-lock.json')==lock
    spec=dict(inputs=parents(),code=inventory(HOME,''),docs=inventory(DOC,'RECEIPT.json'),private=inventory(OUT,'closed.json'))
    buf=(json.dumps(spec,sort_keys=True,indent=2)+'\n').encode()
    receipt=dict(task='COMBAT-NNUE-4',status=lock['status'],base=BASE,models=lock['weights'],audit=get('review/labels.json'),
        local=OUT.relative_to(ROOT.parent).as_posix(),manifest=sha(buf),design=pin(OUT/'design.json'),
        plan=pin(OUT/'partial-lock.json'),files={k:len(v) for k,v in spec.items()},bytes=sum(v[0] for v in spec['private'].values()))
    print(receipt['manifest'],receipt['files'],receipt['bytes'])
    if mode=='seal':
        env1.write(DOC/'RECEIPT.json',receipt)
        save('closed.json',buf)
    else:
        assert read(DOC/'RECEIPT.json')==receipt and (OUT/'closed.json').read_bytes()==buf
        if mode=='export':export(spec,receipt)
if __name__=='__main__':main(sys.argv[1])
