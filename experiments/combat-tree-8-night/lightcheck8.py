"""Standard-library audit of the public tables and code. A ZIP can be checked without extracting it."""
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

NAME = 'combat-tree-8-night'
DOC = 'docs/' + NAME + '/'
SRC = 'experiments/' + NAME + '/'
if not __debug__:
    raise SystemExit('Use normal Python with assertions enabled.')


def signature(data):
    return hashlib.sha256(data).hexdigest()


def verify_zip(z):
    names = z.namelist()
    assert len(names) == len(set(names)) and z.testzip() is None
    pairs = [s.split('  ',1) for s in z.read('SHA256SUMS').decode('utf8').splitlines()]
    assert len(names) == len(pairs)+1
    assert {k for h,k in pairs} | {'SHA256SUMS'} == set(names)
    for h,k in pairs:
        assert k.startswith((DOC,SRC)) and '..' not in k.split('/') and '\\' not in k
        assert signature(z.read(k)) == h, k


def sensitivity(common,a,b,metric):
    # Alternate weighting, not the preregistered percentile interval.
    by = defaultdict(list)
    for r in common:
        by[r['donor']].append(int(r[a+metric])-int(r[b+metric]))
    groups = list(by.values())
    total = sum(map(sum,groups))
    size = len(common)
    donor = list(map(mean,groups))
    v = mean(donor)
    h = 1.96*stdev(donor)/sqrt(len(donor))
    leave = [(total-sum(group))/(size-len(group)) for group in groups]
    return tuple(round(x,6) for x in (v,v-h,v+h,min(leave),max(leave)))


def check(read, sealed):
    def rows(name):
        r = csv.DictReader(io.StringIO(read(DOC+name+'.csv').decode('utf8')))
        assert r.fieldnames and len(set(r.fieldnames)) == len(r.fieldnames)
        data = list(r)
        assert all(None not in v and None not in v.values() for v in data)
        return data

    plan = json.loads(read(DOC+'BINDINGS.json'))
    if sealed:
        seal = json.loads(read(DOC+'SEAL.json'))
        assert (seal['pin'],seal['allocation'],seal['review']) == (
            plan['policy'],plan['allocation'],plan['independent_readback'])
        assert seal['policy'] == plan['freeze']['sha'] and seal['base'] == plan['freeze']['base']
    for k,v in plan['freeze']['files'].items():
        assert k not in ('','.','..') and '/' not in k and '\\' not in k
        assert signature(read(SRC+k)) == v, k
    fixed = rows('FIXED')
    assert len(fixed) == len({r['slot'] for r in fixed}) == 2304
    assert Counter(r['cell'] for r in fixed) == plan['assigned']
    donors = {r['donor'] for r in fixed}
    assert len(donors) == 813
    missing = set()
    for r in fixed:
        for a in 'PTUKR':
            if not r[a+'_won']:
                missing.add((r['slot'],a,r[a+'_state']))
                continue
            assert int(r[a+'_won']) == int(int(r[a+'_settled']) > 0)
            assert int(r[a+'_paid']) >= 0 and float(r[a+'_whole_ms']) > 0
        if r['cell'] not in ('1Weak','1Normal'):
            assert all(r['U_'+k] == r['T_'+k] for k in ('won','paid','settled','whole_ms','state','steps'))
    assert missing == {(r['slot'],r['arm'],r['status']) for r in rows('GAPS')} == {
        ('2Weak-244','K','blindfold-projection')}
    for line in rows('COVERAGE'):
        group = line['group']
        batch = [x for x in fixed if group=='All' or group==x['cell'] or group==x['cell'][0]]
        count = int(line['assigned'])
        assert count == len(batch) == int(line['full']) == int(line['loaded']) == int(line['first'])
        assert count + int(line['unmeasured']) == int(line['entries'])
        assert sum(int(r['T_won']) for r in batch) == int(line['wins'])
        assert Counter(r['T_state'] for r in batch) == Counter(E58=int(line['math']),native=int(line['native']))
    pairs = [r for r in rows('PAIRS') if r['group']=='All']
    assert len(pairs) == 5
    for p in pairs:
        a,b = p['test']+'_',p['baseline']+'_'
        common = [x for x in fixed if x[a+'won'] and x[b+'won']]
        assert len(common) == int(p['n'])
        for k,field in [('win','won'),('hp','settled'),('drink_all','drink'),('ms','whole_ms'),
                        ('paid_surv','paid'),('drink_surv','drink')]:
            vals = [float(x[a+field])-float(x[b+field]) for x in common
                    if not k.endswith('_surv') or x[a+'won']==x[b+'won']=='1']
            assert len(vals)==int(p[k+'_n'])
            assert abs(mean(vals)-float(p[k])) < (0.0011 if k=='ms' else 0.0000051)
            if k=='win':
                assert (vals.count(1),vals.count(-1)) == (int(p['rescued']),int(p['lost']))
        print('fixed',a[0],b[0],p['n'],'wins +/-',p['rescued'],p['lost'],'HP',p['hp'])
        if a[0]+b[0] in ('TP','KU','KR'):
            for field in ('won','settled'):
                print('  equal donor mean/normal interval, leave-one range',field,sensitivity(common,a,b,field))
    rev = {x['slot']:x['result'] for x in rows('REVERSALS')}
    assert len(rev) == 124
    assert rev == {r['slot']:('rescue' if r['T_won']=='1' else 'loss') for r in fixed if r['T_won']!=r['P_won']}
    trajectories = rows('NATURAL')
    runs = {(r['arm'],int(r['i'])):r for r in trajectories}
    assert len(trajectories) == len(runs) == 384
    assert not rows('NATURAL_GAPS') and len(rows('LIVE_SPLITS')) == 384
    fresh = {r['donor'] for r in trajectories}
    assert len(fresh)==128 and not (fresh & donors)
    for i in range(128):
        assert len({runs[a,i]['donor'] for a in 'PTK'}) == 1
    for r in rows('MISSIONS'):
        arm,n = r['arm'],int(r['assigned'])
        batch = [runs[arm,i] for i in range(n)]
        for k in ('n','clear1','entered2','battles2','reach2','clear2','death','completed'):
            assert sum(int(v[k]) for v in batch) == int(r[k])
        assert int(r['death'])+int(r['clear2'])==int(r['completed'])==n
        if n==128:
            print('natural',arm,n,'cleared',r['clear2'],'fights',r['n'])
    for p in rows('TRAJECTORY_PAIRS'):
        d = [int(runs[p['test'],i]['clear2'])-int(runs[p['control'],i]['clear2']) for i in range(128)]
        assert (d.count(1),d.count(-1)) == (int(p['rescued']),int(p['lost']))
        assert abs(mean(d)-float(p['clear2'])) < 0.0000051
    assert all(r['rankable']=='True' and int(r['paired'])==768 and int(r['P_disputes'])==0 for r in rows('PANEL'))
    second = rows('TARGETED_STATUS')
    assert sum(int(v['received']) for v in second)==1152 and sum(int(v['planned']) for v in second)==2176
    assert Counter(v['state'] for v in second) == Counter(FULL=34,partial=4,unresolved=30)
    print('light checks OK, sealed',sealed)


if __name__=='__main__':
    if len(sys.argv)==1:
        base = Path(__file__).resolve().parents[2]
        check(lambda k:(base/k).read_bytes(),(base/DOC/'SEAL.json').exists())
    elif len(sys.argv)==2:
        with zipfile.ZipFile(sys.argv[1]) as archive:
            verify_zip(archive)
            check(archive.read,True)
    else:
        raise SystemExit('python lightcheck8.py [path/to/COMBAT-TREE-8-NIGHT-HANDOFF.zip]')
