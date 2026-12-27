"""DEV-only intervention. Reuse SOLVE-9's timing, entry gates and physical verification."""
from methods10 import *
def group_ids(group):
    if group=='trial':return roots('plan')['open'][:6]+['21585','27905']
    removed=owners()
    used={roots(t)['meta']['donor']for row in roots('plan').values()for t in row}
    assert used.issubset(removed)
    first=bucket('refine10-A',1,1,removed)
    if group in ('match','matched'):return first
    assert group=='curve'
    assert first==[v['rank']for v in load('matched/lock.json')['sample'][1:]]
    return bucket('refine10-B',2,1,removed)
def manifest():
    names=['guard10.py','build.rs','build10.py','Cargo.toml','Cargo.lock','native10.py','base10.py','methods10.py']
    return {i:hashfile(HERE/i)for i in names+[p.relative_to(HERE).as_posix()for p in sorted((HERE/'src').glob('*.rs'))]}
def pin(label,group,arms):
    assert label.isalnum()and len(set(arms))==len(arms)
    ids=group_ids(label)
    assert len(set(ids))==len(ids)and '12009' not in ids
    rows=get(['12009',*ids])
    assert group==('pilot' if label=='trial'else 'transfer')
    sample=info(rows)
    if group=='transfer':
        assert len(set(v['donor']for v in sample))==len(sample)
        assert not owners().intersection(v['donor']for v in sample[1:])
    cfg={a:METHODS[a]for a in arms if a not in 'Pr'}
    if label=='matched':
        prior=load('match/lock.json')
        assert prior['sample']==sample and prior['configs']==cfg and prior['arms']==arms and prior['protocol']==hashfile(DOC/'DESIGN.md')
    lock=dict(group=group,label=label,arms=arms,configs=cfg,sample=sample,
              code=manifest(),binary=hashfile(EXE),weights=hashfile(DOC/'WEIGHTS.txt'),
              upstream=hashfile(S9/'battle9.py'),protocol=hashfile(DOC/'DESIGN.md')if group=='transfer'else '',
              frozen=read(D/'DOMAIN.json')['binary'],rules='DEV only. First row warmup. No replacements. First pass losses. Both passes max ratio. Paired donor bootstrap 10000 seed 9677.')
    print(label,arms,Counter(x['room']for x in sample[1:]),store(label+'/lock.json',lock))
    return rows
def method(host):
    host.stdin.write('weights '+(DOC/'WEIGHTS.txt').read_text().strip()+'\n');host.stdin.flush()
    assert host.stdout.readline().strip()=='end'
    def choose(g,s,u,arm,index):
        if arm=='r':return b.quote(g,s,u,arm,index)
        return query(host,g,s,METHODS[arm]),[]
    return choose
if __name__=='__main__':
    label,arms=sys.argv[1:]
    b.method,b.pin=method,pin
    b.paired(label,'pilot'if label=='trial'else 'transfer',arms)
