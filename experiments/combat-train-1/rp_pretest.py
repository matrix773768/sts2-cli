"""Exercise the second FULL reader against archived pilot bundles, including alias versions."""
from rp_prove import *
if __name__=='__main__':
    path,=(R/'pilot').glob('native*/full.json')
    q=read(path);entries=read(open_pin(q['plan']))['entries']
    a=obj(open_pin(q['raw'][0]))['answers']
    models={k:v['tensor'] for k,v in a.items()}
    with ProcessPoolExecutor(2) as pool:
        out=list(pool.map(partial(verify_one,models=models),zip(entries,q['raw'],strict=True)))
    print('checked',len(out),sum(map(len,out)),flush=True)
