from env2 import *
import fit as f, numpy as np, torch
def train(src,dest,steps,mask=True):
    guard()
    d=OUT/dest
    d.mkdir()
    ds=f.Samples(OUT/src)
    assert ds.payment and pin(OUT/src/'sim.npz')==read(OUT/src/'stats.json')['sha']
    torch.set_num_threads(2)
    dev='cuda' if torch.cuda.is_available() else 'cpu'
    print('device',dev,torch.__version__,[len(x) for x in ds.groups])
    scale=f.scale
    # Mask only channels which are constant in all training inputs. Respect
    # parameter sharing across live enemies and keep presence bits binary.
    def masked(X):
        norm=scale(X)
        keep=np.ptp(X,0)>0
        live=X[:,136:336].reshape(-1,40)[X[:,336:341].reshape(-1)>0]
        keep[136:336]=np.tile(np.ptp(live,0)>0,5)
        keep[336:341]=True
        save(d/'constant.json',np.where(~keep)[0].tolist())
        if mask:norm[1,~keep]=np.inf
        return norm
    f.scale=masked
    f.fit(ds,d,'C',steps,263971,dev)
    buf=(d/'C.bin').read_bytes()
    assert buf[:5]==b'NN01C'
    extra=read(OUT/src/'stats.json').get('version')=='extra'
    digest=save(d/'PC.bin',(b'NN2PC' if extra else b'NN1PC')+buf[5:])
    save(d/'model.json',dict(target='expected future nonnegative payment after fragment, pending chance included, infinite HP, no settlement',
        continuation='SOLVE-10 cheap10 style 2 / cap 180, boundary',domain='Act1 Normal/Weak A10 training prefixes, support gate 8, x[121]=0',
        features=('NNUE-2' if extra else 'NNUE-1')+' C 357 full, static at entry',data=src,stats=pin(OUT/src/'stats.json'),steps=steps,mask=mask,sha=digest,
        torch=str(torch.__version__),device=dev))
if __name__=='__main__':train(*sys.argv[1:3],int(sys.argv[3]),'raw' not in sys.argv)
