"""Reconstruction of transient pilot receipts in a fresh workspace.
Never rewrite or replace a sealed receipt."""
from lab8 import *
def create():
    import lock8
    from windows8 import ask
    assert not (W/'checks/cal1.json').exists()
    verify('BASE')
    v=rows(R/'docs/combat-frontier-7/HAND.csv')
    window=[[8+x for x in ask([lock8.f4(v[i],top)for top in [1,0]])]for i in [268,274]]
    out=subprocess.check_output([A/'duo2.exe','flow','8','3','39.47','24','13','0','D21']).decode().strip()
    rep=[]
    for f in sorted((W/'cal1').glob('*/*.gz')):
        obj=get(f);u=obj['doc']['result']['world']
        rep.append([f.parent.name,f.stem,len(u['search_log']),len(u['tape']),obj['sha']])
    log(W/'checks/cal1.json',dict(old=out,window=window,rep=rep))
if __name__=='__main__':create()
