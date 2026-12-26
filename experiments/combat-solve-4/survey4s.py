from ctx4s import *
from runset3s import locked as parent_lock,root as prior,combo,setup
from play3s import U3,actual,Host,check,Extended,math5,wide1,record,show,signature_ss,domain,case,Probe,audit_vars
from scan3s import baseline,openings
from origin3s import pinned
from functools import lru_cache
@lru_cache(None)
def auth4():
    baseline()
    assert hashfile(Z3s/'closed.json')==read(H3s/'manifest.json')['files']['seal']['sha256']
    return parent_lock()
def extra(f):
    return sorted(t['kind']for t in f['deck']if t['kind']not in wide1.old.ORDINARY)
def scan():
    print(gate())
    assert git('rev-parse','HEAD')==BASE4s and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--name-only')and not git('diff','--cached','--name-only')
    parent=auth4()
    used={r['donor']for r in parent+read(Zss/'set-ABC.gz')}
    import zipfile
    path=Path.home()/'Downloads/COMBAT-SOLVE-4.zip'
    assert hashfile(path)=='fbeee0c54e042950d6eb022a0c60b0342e2e18eaa04eb7269ba64051b87612ab'
    with zipfile.ZipFile(path)as z:
        for s in z.namelist():assert z.read(s)==(KIT4s/Path(s).name).read_bytes()
    rows=prior();ir=setup('prod')
    with (D3s/'BATTLES.csv').open()as f:old=list(csv.DictReader(f))
    with (KIT4s/'REGRESSION.csv').open()as f:
        for q in csv.DictReader(f):
            assert all(old[int(q['case'][1:])-1][k]==v for k,v in q.items())
    pinned(True)
    totals=Counter();a=[];h=Counter()
    for (part,j,x),r,d in zip(openings(),rows,read(Z3s/'ledger.gz'),strict=True):
        f=x['f'];z,c,t=combo(f,ir)
        assert (z,c,t)==(d['gaps'],d['bind'],d['used'])
        assert sha(raw(f))==r['public']and x['r']['entry_key']==r['entry']and part==r['part']
        s=r['room'];ex=extra(f)
        assert ('joint.effects'in z)==(len(ex)>3)
        if not z:totals[s]+=1
        if s=='Normal':
            for k in ['joint.effects','joint.roster-effects']:
                totals[k]+=int(k in z);totals[k+'.single']+=int(z==[k])
        r.update(used=r['donor']in used,gaps=z,extra=ex,foe=math5.FOES.get(math5.ids(f['board'])),unlock=t)
        a.append(r)
        if len(z)==1:h[s,z[0]]+=1
    print(totals,h.most_common(9))
    assert list(map(totals.get,['Normal','Weak','joint.effects','joint.effects.single','joint.roster-effects','joint.roster-effects.single']))==[237,1722,1764,36,1882,109]
    put4s('survey.gz',a)
    put4s('pre.json',dict(base=BASE4s,start=now(),inputs=hashfile(path),source=hashfile(Z3s/'sources.gz'),survey=hashfile(Z4s/'survey.gz'),counts=totals))
if __name__=='__main__':scan()
