"""Repeat fit without diagnostic inference. Original detailed run duplicates the state head."""
from hostactive import *
def lane(i,total):
    cfg=get('questions.json')
    pn.old.time=pn.Stems()
    with options('fit',False,cfg['cut']),closing(Wide(cfg['tag']))as host:
        for j,k in enumerate(cfg['keys']):
            if j%int(total)!=int(i):continue
            dest=f'pure/{k}.gz'
            if (OUT/dest).exists():continue
            d=get(f'medium/{k}.gz');r=d['r']
            assert project(d['runs']['fit']['s'])==project(d['runs']['state']['s'])
            z=runq(host,message(r),r)
            compare(dict(same=d['runs']['same'],restore=d['runs']['restore'],fit=z))
            save(dest,orjson.dumps(z))
            info(k,z['s']['j'],d['runs']['fit']['s']['j'])
if __name__=='__main__':
    if sys.argv[1]=='run':lanes(3,'lane')
    else:lane(*sys.argv[2:])
