from base import *
def start():
    assert __debug__
    m=read(KIT/'LOCK-TEMPLATE.json')
    assert m['parent']==git('rev-parse','HEAD') and not git('diff','--cached','--name-only')
    assert git('branch','--show-current')=='research/m1-rep-9d2a'
    for line in (KIT/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,f=line.split();assert hashfile(KIT/f)==h
    s=read(ONE/'open.json')
    for p in ['REPORT.md','RULES.md','VERIFY.md','REPRODUCE.md','CASES.md','LOCK.json','ROOTS.csv','DEPTH.csv']:(PAR/p).read_text('utf8')
    for p in read(X.parent/'combat-optimal-3/manifest.json')['files'].values():assert hashfile(A/p['path'])==p['sha256']
    o=dict(start=now(),commit=m['parent'],branch=git('branch','--show-current'),status=git('status','--porcelain','--untracked-files=all'),kit=source(KIT),space=guard(20e9),**{k:s[k]for k in ['engine','rules','k2','weights']})
    m['survey_lock']=dict(version='v1',at=now(),sources=['K2 h2','POR2 core/content','V0_113_0','fixed combat panel public manifests','OPTIMAL3 controls'],pools='all distinct Normal registered and selected in Act1 Overgrowth and Underdocks, variants separately',design='mechanics, feasibility, pressure and area. compare panel coverage. P D0 and H 4 fixed common masters apiece by encounter as controlled screen. state cost via native shallow or kernel. O0 and three distinct choices. no selection from uplift',exclusions='weak elite boss event unreachable; no protected donor, death filtering or future draws',seed_domain='screen 1101..1104, mechanics and engineering <100000. Confirmation hashed fresh masters [100000,2097152) excluding prior designs',resources='16 logical CPUs, 32GiB RAM, floor 70GB, initial reserve 20GB, at most four P workers')
    put(K/'open.json',o);put(K/'survey-lock.json',m)
    (D/'SURVEY-LOCK.json').open('xb').write(raw(m))
    print(now(),o['space'],hashfile(K/'survey-lock.json'),flush=True)
    for k,v in o['weights'].items():assert hashfile(A/k)==v
    assert source(K2/'build/h2/source')==o['engine']
    for k,v in o['rules'].items():assert source(CORE/k/'src')==v
    print(now(),'identity OK')
if __name__=='__main__':start()
