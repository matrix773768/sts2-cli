from common25 import *
from bench25 import note
def main(tag,build):
    p=K/tag
    exe=eng.binary('n12')if build=='n12' else read(K/'build'/build/'meta.json')['binary']
    if not p.exists():prep(p,exe,dict(kind='parity',exe=exe))
    boot(p)
    pool,_=xp.roster('b2',128);count=0
    for i,r in enumerate(read(K/'pilot.gz')[:8]):
        b=loadfight(r,pool[r['world_key']])
        for key in ('P','N'):
            cfg=dict(policy('P' if key=='P'else 'N2816m28'),nticks=True)
            if build!='n12' and key=='N':cfg.update(kernel=3,micro=1)
            a=cut(b,cfg)
            name=f'{i}-{key}.gz'
            if (p/name).exists():assert pair_eq(read(p/name),a)
            else:emit(p/name,a)
            if build!='n12':assert pair_eq(read(K/'legacy'/name),a),name
            count+=1
    print('qualification',count)
    emit(p/'pass.json',dict(inputs=fh(p/'start.json'),count=count,outputs={f.name:fh(f) for f in p.glob('*.gz')}))
if __name__=='__main__':main(*sys.argv[1:])
