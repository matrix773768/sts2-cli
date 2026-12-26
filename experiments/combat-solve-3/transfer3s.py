from gate3s import *
FIXED=['parse3s.py','emit3s.py','origin3s.py','play3s.py','exercise3s.py','gate3s.py','ctx3s.py','transfer3s.py']
def fixed():
    return {p:hashfile(H3s/p)for p in FIXED}
def freeze():
    baseline()
    dev=make(LEARN)
    assert dev==read(Z3s/'ir/dev.json')
    assert build(dev).encode()==(Z3s/'build/dev/code.rs').read_bytes()
    assert len(read(Z3s/'tests/learn1.gz'))==24
    pilots=[read(Z3s/f'pilot/{n}.gz')for n in PILOT]
    assert all(p['full']for p in pilots)
    plan=dict(at=now(),start=hashfile(Z3s/'start.json'),extractor=fixed(),cards=LEARN[5:],first=TRANSFER,
        pilot=PILOT,peak=263180288,max_quote_ns=max(q['ns']for p in pilots for q in p['quotes']),
        tier='L+',width=4,picks=3,target=48,probe=14,
        reason='6 pilot FULL, adequate resources. Seven non-calibration recipes, blind transfer, three existing handlers with specific guards; one legacy regression. No result replacement.',
        note='Admission can be restricted after native checks. No change to locked extractor.')
    put3s('plan.json',plan)
def first():
    baseline()
    plan=read(Z3s/'plan.json');assert fixed()==plan['extractor']
    passed=[];results={}
    for name in plan['first']:
        try:
            m=make([name])[name];passed.append(name);results[name]=m
        except Unsupported as e:results[name]=dict(refused=str(e))
        print(name,results[name].get('ops',results[name].get('refused')))
    put3s('first.json',dict(at=now(),result=results,plan=hashfile(Z3s/'plan.json')))
    produce('prod',plan['cards']+passed)
if __name__=='__main__':(freeze if sys.argv[1]=='freeze'else first)()
