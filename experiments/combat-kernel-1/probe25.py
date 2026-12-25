"""Only existing development tapes. Semantic checks match the original reference for each root."""
from common25 import *
from bench25 import arm
def run(tag,build):
    assert (K/'held/review.json').is_file()
    f=K/tag;rows=read(K/'pilot.gz');pool,_=xp.roster('b2',128)
    chosen=list(range(8));receipts=[]
    for i,r in enumerate(rows):
        z=next(q for q in read(K/'replay/parts'/(r['world_key']+'.gz'))['rows'] if q['i']==i)
        receipts.append(z['reference'])
    for category in ('Power','known'):
        def relevant(i):
            z=head(receipts[i])
            return any(c['card_type']=='Power' for c in z['submission']['public']['board']['hand'])if category=='Power'else z['stats']['known_draws']>0
        if not any(relevant(i) for i in chosen):
            chosen.extend([i for i in range(8,64)if relevant(i)and i not in chosen][:2])
    if not f.exists():prep(f,read(K/'build'/build/'meta.json')['binary'],dict(indices=chosen,script=fh(Path(__file__)),purpose='timing decomposition only'))
    boot(f)
    for idx in range(2):
        for k in ['N','RC']:arm(k,loadfight(rows[0],pool[rows[0]['world_key']]),'cut')
    result={}
    for i in chosen:
        ensure();r=rows[i];b=loadfight(r,pool[r['world_key']])
        a=arm('RC',b,'cut',extra=24,micro=2)
        assert pair_eq(a,receipts[i])
        y=head(a)['nplan']['micro'];assert y['checks']==head(receipts[i])['stats']['steps']
        result[str(i)]=emit(f/f'{i}.gz',a)
    emit(f/'complete.json',result)
    print('detail',chosen)
if __name__=='__main__':run(*sys.argv[1:])
