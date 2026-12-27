"""Portable read-only sanity checks on the light delivery. Requires Python 3.10+.
Run from the extracted tree, or pass the result ZIP. No external asset reads."""
from pathlib import Path
from fractions import Fraction as Q
from collections import Counter
import json,hashlib,zipfile,csv,io,sys
BASE=Path(__file__).resolve().parents[2]
DOCS='docs/combat-solve-8/'
EXP='experiments/combat-solve-8/'
def digest(b):return hashlib.sha256(b).hexdigest()
def inspect(get,seal):
    assert __debug__
    if seal:
        sums=get(DOCS+'SHA256SUMS.txt').decode().splitlines()
        seen=set()
        for line in sums:
            h,rel=line.split('  ',1)
            assert rel not in seen and not Path(rel).is_absolute()and '..'not in Path(rel).parts
            assert rel.startswith(('docs/','experiments/','engine/'))and '\\'not in rel and ':'not in rel
            seen.add(rel)
            assert digest(get(rel))==h,rel
        assert EXP+'manifest.json'in seen and EXP+'auditlight8.py'in seen
    def doc(name):return json.loads(get(DOCS+name+'.json'))
    def tab(name):return list(csv.DictReader(io.StringIO(get(DOCS+name+'.csv').decode('utf-8'))))
    bill=json.loads(get('experiments/storage-7/receipt.json'))
    assert bill['gross']-bill['new_bytes']==bill['net']==50_000_000_000-bill['gap'] and not bill['met']
    lock=doc('LOCK');contract=doc('DOMAIN');proof=doc('CHECK')
    assert lock['seal']==contract['lock']==proof['seal']
    for key,rel in [('data',DOCS+'SCOPE.csv'),('api',EXP+'release8.py'),('addendum',EXP+'admission8.py')]:
        assert digest(get(rel))==contract[key]
    panel=tab('SCOPE');chosen=tab('ELIGIBILITY');main=tab('PAIRED');supp=tab('EXTRA')
    assert len(panel)==len(chosen)==len({x['rank']for x in panel})==8192
    assert len(main)==256 and len(supp)==6318 and {x['source']for x in main}=={'transfer'}
    assert {x['source']for x in supp}=={'balance'}
    trials={x['rank']:x for x in main+supp}
    assert len(trials)==len(main)+len(supp)
    bad={r['rank']:r for r in contract['withdrawals']};live=[];pairs=[];incomplete=[]
    for x,y in zip(panel,chosen,strict=True):
        assert all(x[k]==y[k]for k in ['rank','source','j'])
        assert x['s7']==y['old']
        r=x['rank']
        if x['static']=='0':
            assert y['decision']=='refuse'and x['issues']==y['reason']and r not in trials
            continue
        z=trials.pop(r)
        assert all(x[k]==z[k]for k in ['source','j','area','room','donor','quoted','done','fast'])
        assert z['retest']=='0'
        if z['done']=='1':
            cost,base=int(z['math_wall']),int(z['P_wall'])
            assert 0<cost<=20*base and float(z['ratio'])==cost/base and z['fast']=='1'
            pairs.append(z)
        else:incomplete.append(r)
        if r in bad:
            assert y['decision']=='withdraw' and y['reason']=='|'.join(bad[r]['issues'])
            assert x['state']==bad[r]['pre']and x['s7']=='0'
        else:
            assert y['decision']=='keep'and x['done']==x['fast']==x['quoted']=='1'
            live.append(z)
    assert not trials and set(incomplete)=={r['rank'] for r in tab('RETEST')}
    assert len(pairs)==proof['timing']['n'] and len(incomplete)==proof['timing']['missing']
    assert proof['timing']['pass_all']==(not incomplete)
    maximum=max(pairs,key=lambda r:Q(int(r['math_wall']),int(r['P_wall'])))
    assert proof['timing']['peak']==[maximum['rank'],int(maximum['math_wall']),int(maximum['P_wall'])]
    for group in ('Normal','Weak','All'):
        unit=[x for x in main if group in (x['room'],'All')]
        assert all(x['W_state']==x['P_state']==x['math_state']=='ok'for x in unit)
        values=[sum(int(x[b+'_loss'])for x in unit)for b in ['P','W','math']]
        published=[x for x in live if group in (x['room'],'All')]
        stats=contract['final'][group]
        assert len(published)==stats['practical']==stats['menu']==stats['complete']==stats['quoted']
        assert len({x['donor']for x in published})==stats['donors']
        assert sum(x['old']=='True'for x in published)==stats['s7']
        line,=[t for t in tab('FINAL-STRATA')if t['room']==group and t['group']in ('total','room')]
        assert int(line['final'])==len(published) and int(line['panel'])==stats['panel']
        for b,h in [('math','r'),('P','P')]:
            for col,pub in [('loss','loss'),('dead','dead'),('drink','drinks'),('discard','discards')]:
                assert sum(int(x[b+'_'+col])for x in published)==int(line[h+'_'+pub])
        print(group,len(published),'primary',len(unit),'loss',values,'gain',[(a-values[2])/len(unit)for a in values[:2]])
    cert=tab('FINAL-CERT');assert len(cert)==len(main)
    for trial,c in zip(main,cert,strict=True):
        assert all(c[k]==trial[k]for k in ['j','rank','donor','room','old'])
        if c['actual']:
            gap=Q(c['actual'])-Q(c['lower'])
            assert gap==Q(c['gap_max'])>=Q(c['gap_min'])>=0
            assert (gap<=2)==(c['status']in ('within','equal'))
            assert (gap==0)==(c['status']=='equal')
        else:assert not c['gap_max']
        assert int(c['finite_certificate'])==int(c['termination']=='bounded' and Q(c['gap_max'])<=2)
    print('bounded certificates',Counter(x['room']for x in cert if x['finite_certificate']=='1'))
    print('peak ratio',maximum['rank'],maximum['ratio'],'incomplete',incomplete,'storage',bill['net'])
if __name__=='__main__':
    if sys.argv[1:]==['draft']:inspect(lambda n:(BASE/n).read_bytes(),False)
    elif sys.argv[1:]:
        with zipfile.ZipFile(sys.argv[1])as z:
            assert len(z.namelist())==len(set(z.namelist()))and z.testzip()is None
            inspect(z.read,True)
    else:inspect(lambda n:(BASE/n).read_bytes(),True)
