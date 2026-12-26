"""Verify the full static positives on observed frames only. No new battles."""
from freeze_ss import *
def static_check():
    rows=locked()
    base=read(Zss/'map-ABC.gz')
    for k in ('A','AB'):assert base==read(Zss/f'map-{k}.gz')
    flags=[]
    u=Dual('final');unknown=[]
    try:
        for (part,j,x),r in zip(openings(),base,strict=True):
            f=x['f']
            assert sha(raw(f))==r['public'] and part==r['part']and j==r['shard']
            now_gap=classify(f)
            assert now_gap==(r['remaining'],r['checked'],r['added'])
            if not r['remaining']:
                g=Extended(f)
                menu=check.menu(g,f);v=u.menu(g,g.init)
                if sorted(menu)!=v:unknown.append((r['rank'],sorted(menu),v))
                flags.append([r['rank'],len(f['detail']),len(v),sha(raw([g.code,list(map(str,g.init)),v]))])
        putss('menu.gz',dict(issues=unknown,positive=flags))
        print(len(flags),sum(row[1]for row in flags),sum(row[2]for row in flags),len(unknown),unknown[:2])
        assert not unknown
    finally:u.close()
if __name__=='__main__':static_check()
